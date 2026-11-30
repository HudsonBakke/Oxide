"""Compile/link C and C++ consumers using the selected MSVC/native build."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configuration', choices=['Debug', 'Release'], default='Debug')
    options = parser.parse_args()
    output = ROOT / 'target' / options.configuration.lower()
    vswhere = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft Visual Studio/Installer/vswhere.exe'
    installation = subprocess.check_output([
        str(vswhere), '-latest', '-products', '*', '-requires',
        'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '-property', 'installationPath',
    ], text=True).strip()
    if not installation:
        raise SystemExit('Install Visual Studio C++ build tools with the Windows SDK')
    commands = [f'call "{installation}\\VC\\Auxiliary\\Build\\vcvars64.bat"',
                'if errorlevel 1 exit /b %errorlevel%']
    for source, name, language in [
        ('examples/c/hello_window.c', 'hello_window_c', '/std:c11'),
        ('tests/abi.c', 'abi_c', '/std:c11'),
        ('tests/consumer.cpp', 'consumer_cpp', '/std:c++17 /EHsc'),
    ]:
        commands += [
            f'cl /nologo {language} /W4 /WX /Fe:"{output / (name + ".exe")}" '
            f'/Fo:"{output / (name + ".obj")}" "{ROOT / source}" '
            f'/link /LIBPATH:"{output}" oxide.dll.lib',
            'if errorlevel 1 exit /b %errorlevel%',
        ]
    for name in ['abi_c', 'consumer_cpp']:
        commands += [f'"{output / (name + ".exe")}"', 'if errorlevel 1 exit /b %errorlevel%']
    with tempfile.TemporaryDirectory(prefix='oxide-native-check-') as scratch:
        script = Path(scratch) / 'check.cmd'
        script.write_text('@echo off\n' + '\n'.join(commands) + '\n', encoding='utf-8')
        subprocess.run(['cmd', '/d', '/c', str(script)], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
