"""Compare native declarations with oxide.h, including generated material accessors."""
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[1]
HEADER=re.sub(r'/\*.*?\*/','',(ROOT/'include/oxide.h').read_text(),flags=re.S)
ALIASES={alias:wire for wire,alias in re.findall(r'typedef\s+(\w+)\s+(\w+)\s*;',HEADER)}

def ctype(value):
    value=re.sub(r'\s+','',value)
    for alias,wire in ALIASES.items(): value=value.replace(alias,wire)
    return value


def rusttype(value):
    value=value.strip()
    if value.startswith('*const '):return 'const'+rusttype(value[7:])+'*'
    if value.startswith('*mut '):return rusttype(value[5:])+'*'
    value=value.split('::')[-1]
    return {'u8':'uint8_t','u32':'uint32_t','u64':'uint64_t','usize':'size_t',
            'f32':'float','f64':'double','c_char':'char','c_void':'void','bool':'bool',
            'SettingsValues':'OxideAudioSettingsValues','NativeWorldRayHit':'OxideWorldRayHit'}.get(value,value if value.startswith('Oxide') else 'Oxide'+value)


def declarations():
    declared={}
    for result,name,parameters in re.findall(r'OXIDE_API\s+([\w\s*]+?)\s+(oxide_\w+)\s*\((.*?)\)\s*;',HEADER,re.S):
        args=[]
        for parameter in parameters.split(','):
            parameter=parameter.strip()
            if parameter in ('','void'):continue
            args.append(ctype(re.sub(r'\b\w+\s*$','',parameter)))
        declared[name]=(ctype(result),args)
    # Pointer-return declaration has no space between '*' and its function name.
    declared['oxide_last_error_message']=('constchar*',[])
    return declared


def native():
    text='\n'.join(p.read_text() for p in (ROOT/'src').rglob('*.rs'))
    found={name:(rusttype(result),[rusttype(p.split(':',1)[1]) for p in parameters.split(',') if p.strip()])
           for name,parameters,result in re.findall(r'pub\s+(?:unsafe\s+)?extern\s+"C"\s+fn\s+(oxide_\w+)\s*\((.*?)\)\s*->\s*([^\{]+)\{',text,re.S)}
    for kind,getter,setter in re.findall(r'material_(color|float)_property!\(\s*(oxide_\w+)\s*,\s*(oxide_\w+)',text):
        wire='OxideColor' if kind=='color' else 'float'
        found[getter]=('OxideStatus',['OxideMaterialHandle',wire+'*'])
        found[setter]=('OxideStatus',['OxideMaterialHandle',wire])
    return found


def check():
    c,r=declarations(),native()
    errors=[]
    for name in sorted(c.keys()|r.keys()):
        if c.get(name)!=r.get(name):errors.append(f'{name}: C={c.get(name)} Rust={r.get(name)}')
    # Freeze names and full wire signatures; contract edits require explicit review
    # together with the binding ABI revision, rather than changing tests in src/.
    baseline=json.loads((ROOT/'tests/abi_exports.json').read_text())
    current={k:[v[0],v[1]] for k,v in c.items()}
    if current!=baseline:errors.append('Export contract differs from tests/abi_exports.json; review ABI revision and compatibility.')
    if errors:raise SystemExit('\n'.join(errors))
    print(f'API contract OK: {len(c)} C/Rust exports match frozen wire signatures.')


if __name__=='__main__':check()
