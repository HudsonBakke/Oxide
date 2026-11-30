"""Build/publish and relocate real C#/Python games, then launch from unrelated folders."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import traceback
import zlib

ROOT=Path(__file__).resolve().parents[1]

def run(args,**kwargs):
    result=subprocess.run([str(a) for a in args],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,**kwargs)
    print(result.stdout,end='')
    if result.returncode:raise RuntimeError(f'command failed ({result.returncode}): {args}\n{result.stdout[-2400:]}')
    return result.stdout


def assets_at(root):
    root.mkdir(parents=True)
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2,2,8,6,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+b'\xff\0\0\xff'*2)*2))+chunk(b'IEND',b'')
    (root/'pixel.png').write_bytes(png)
    (root/'bin').mkdir()
    (root/'bin/mesh.bin').write_bytes(struct.pack('<9f',-1,-1,0,1,-1,0,0,1,0))
    doc={'asset':{'version':'2.0'},'buffers':[{'uri':'bin/mesh.bin','byteLength':36}],
         'bufferViews':[{'buffer':0,'byteLength':36}], 'accessors':[{'bufferView':0,'componentType':5126,'count':3,'type':'VEC3','min':[-1,-1,0],'max':[1,1,0]}],
         'meshes':[{'primitives':[{'attributes':{'POSITION':0},'material':0}]}],
         'nodes':[{'mesh':0}], 'scenes':[{'nodes':[0]}], 'scene':0,
         'images':[{'uri':'pixel.png'}], 'textures':[{'name':'Surface','source':0}],
         'materials':[{'name':'Paint','pbrMetallicRoughness':{'baseColorTexture':{'index':0}}}]}
    (root/'mesh.gltf').write_text(json.dumps(doc))
    # A GLB may also reference an external buffer; preserve the same layout.
    encoded=json.dumps(doc).encode();encoded+=b' '*((-len(encoded))%4)
    (root/'mesh.glb').write_bytes(struct.pack('<III',0x46546c67,2,20+len(encoded))+struct.pack('<II',len(encoded),0x4e4f534a)+encoded)
    return root


def checks(configuration="Debug"):
    profile = configuration.lower()
    native = ROOT / "target" / profile / "oxide.dll"
    with tempfile.TemporaryDirectory(prefix='oxide-deploy-') as scratch:
        scratch=Path(scratch);source=scratch/'project 世界 with spaces';source.mkdir()
        assets=assets_at(source/'assets');foreign=scratch/'foreign';foreign.mkdir()
        env=os.environ.copy();env.pop('OXIDE_LIBRARY',None);env.pop('PYTHONPATH',None)
        env['LOCALAPPDATA']=str(scratch/'user-data')
        # C#: standard publish hooks stage every asset/sidecar and the native runtime.
        publish=scratch/'csharp build'
        args=['dotnet','publish',ROOT/'tests/deployment/csharp/DeploymentProbe.csproj','--configuration',configuration,'--output',publish,f'-p:OxideAssetsDirectory={assets}',f'-p:OxideNativeLibrary={native}']
        run(args,cwd=ROOT)
        (assets/'removed.txt').write_text('stale deployment content')
        run(args+['--no-build'],cwd=ROOT)
        assert (publish/'assets/removed.txt').exists()
        (assets/'removed.txt').unlink()
        run(args+['--no-build'],cwd=ROOT)
        assert not (publish/'assets/removed.txt').exists(), 'stale published file survived'
        assert hashlib.sha256((publish/'oxide.dll').read_bytes()).digest()==hashlib.sha256(native.read_bytes()).digest()
        relocated=scratch/'relocated-csharp';publish.rename(relocated)
        run(['dotnet',relocated/'DeploymentProbe.dll'],cwd=foreign,env=env)
        assert not (relocated/'target').exists()
        # Python: no editable install, PYTHONPATH, DLL copies, or package installation
        # in the launched game. oxide-deploy bundles the bindings and native library.
        entry=source/'main.py'
        entry.write_text('''from pathlib import Path
import oxide
from oxide import ContentManager, Texture, Mesh, Material
content=ContentManager()
root=Path(__file__).resolve().parent
assert Path(content.root_directory)==root
assert Path(oxide.__file__).resolve().is_relative_to(root)
assert not Path(content.cache_directory).is_relative_to(root)
assert content.load(Texture,'assets/pixel.png').width==2
assert content.load(Mesh,'assets/mesh.gltf').vertex_count==3
assert content.load(Mesh,'assets/mesh.glb').vertex_count==3
assert content.load(Material,'assets/mesh.gltf').base_texture.width==2
assert content.load(Texture,'assets/mesh.glb').width==2
print('Python relocated deployment passed')
''')
        tool=ROOT/'target'/profile/'oxide-deploy.exe';bundle=source/'dist/Game'
        run([tool,'--app',source,'--assets',assets,'--output',bundle,'--python'],cwd=foreign)
        (assets/'stale.txt').write_text('stale')
        run([tool,'--app',source,'--assets',assets,'--output',bundle,'--python'],cwd=foreign)
        (assets/'stale.txt').unlink()
        run([tool,'--app',source,'--assets',assets,'--output',bundle,'--python'],cwd=foreign)
        assert not (bundle/'assets/stale.txt').exists()
        assert hashlib.sha256((bundle/'oxide/oxide.dll').read_bytes()).digest()==hashlib.sha256(native.read_bytes()).digest()
        python_game=scratch/'relocated-python';bundle.rename(python_game)
        # Make every runtime file read-only; the game must not mutate its install.
        for path in python_game.rglob('*'):
            if path.is_file():path.chmod(0o444)
        try:
            run([sys.executable,python_game/'main.py'],cwd=foreign,env=env)
            assert not (python_game/'target').exists()
            assert not (python_game/'assets'/'oxide-content').exists()
        finally:
            for path in python_game.rglob('*'):
                if path.is_file():path.chmod(0o666)
        library=python_game/'oxide/oxide.dll'
        library.rename(library.with_suffix('.missing'))
        missing=subprocess.run([sys.executable,str(python_game/'main.py')],cwd=foreign,env=env,capture_output=True,text=True)
        assert missing.returncode!=0 and 'native runtime is missing' in missing.stderr
        library.with_suffix('.missing').rename(library)
        unsafe=scratch/'unrelated-output';unsafe.mkdir();(unsafe/'keep.txt').write_text('keep')
        result=subprocess.run([str(tool),'--app',str(source),'--assets',str(assets),'--output',str(unsafe),'--python'],capture_output=True)
        assert result.returncode!=0 and (unsafe/'keep.txt').read_text()=='keep'
        assert not list(source.glob('dist/.oxide-stage-*'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configuration',choices=['Debug','Release'],default='Debug')
    options=parser.parse_args()
    try:checks(options.configuration)
    except Exception as error:
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as output:
                output.write('detail='+str(error).replace('\n',' | ')[-2500:]+'\n')
        traceback.print_exc();sys.exit(1)
    print('Deployment relocation checks passed')
