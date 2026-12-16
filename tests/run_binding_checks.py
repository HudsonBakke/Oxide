"""Run binding checks and expose useful failure details in GitHub Actions."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys


def run(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace')
    print(result.stdout, end='')
    if result.returncode:
        if os.environ.get('GITHUB_OUTPUT'):
            lines = result.stdout.splitlines()
            selected = [line for line in lines if re.search(r'error |Error|Exception|FAILED|Assertion|Traceback|File "', line)]
            detail = ' | '.join((selected or lines[-12:])[-12:])[:2500]
            with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as output:
                output.write('detail=' + detail + '\n')
        raise SystemExit(result.returncode)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--dotnet', action='store_true')
parser.add_argument('--configuration', choices=['Debug', 'Release'], default='Debug')
options = parser.parse_args()
configuration = ['--configuration', options.configuration]
native = os.environ.get('OXIDE_LIBRARY')
native_property = [f'-p:OxideNativeLibrary={Path(native).resolve()}'] if native else []

if options.dotnet:
    run(['dotnet', 'build', 'bindings/csharp/Oxide.NET/Oxide.NET.csproj', *configuration, '-warnaserror:CS1591', *native_property])
    for project in sorted(Path('examples/csharp').rglob('*.csproj')):
        run(['dotnet', 'build', str(project), *configuration, *native_property])
    run(['dotnet', 'run', '--project', 'tests/csharp/Oxide.Tests.csproj', *configuration, *native_property])
    if native:
        staged = Path('tests/csharp/bin') / options.configuration / 'net10.0/oxide.dll'
        if hashlib.sha256(staged.read_bytes()).digest() != hashlib.sha256(Path(native).read_bytes()).digest():
            raise SystemExit('C# checks did not stage the selected native DLL')
else:
    run([sys.executable, '-m', 'compileall', '-q', 'bindings/python/oxide', 'examples/python', 'tests'])
    run([sys.executable, '-c', 'import oxide; import oxide.app; import oxide.collision; import oxide.content; import oxide.graphics; import oxide.input; import oxide.math'])
    for path in ['python_abi.py', 'python_raycast.py', 'python_math.py', 'python_shadows.py', 'python_audio.py', 'python_monitors.py', 'python_sprites.py', 'python_lifecycle.py', 'python_resources.py', 'python_native.py']:
        run([sys.executable, str(Path('tests') / path)])
