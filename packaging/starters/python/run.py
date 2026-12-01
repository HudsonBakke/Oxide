"""Generated startup boilerplate: prepare the SDK environment once, then run the game."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install-only', action='store_true', help='Prepare the environment without opening the game')
    options, arguments = parser.parse_known_args()
    if sys.platform != 'win32' or sys.version_info < (3, 11) or struct.calcsize('P') != 8:
        raise RuntimeError('Use Windows with 64-bit Python 3.11 or newer')
    project = Path(__file__).resolve().parent
    environment = os.environ.copy()
    for name in ['OXIDE_LIBRARY', 'PYTHONPATH', 'PYTHONHOME']:
        environment.pop(name, None)
    if (project / 'oxide.game').is_file() and (project / 'oxide/oxide.dll').is_file():
        if options.install_only:
            return 0
        return subprocess.call([sys.executable, str(project / 'main.py'), *arguments], cwd=project, env=environment)
    wheels = list((project.parents[1] / 'packages').glob('*.whl'))
    if len(wheels) != 1:
        raise RuntimeError('This starter must remain inside its matching Oxide SDK until deployment')
    wheel = wheels[0]
    python = project / '.venv/Scripts/python.exe'
    if not python.is_file():
        subprocess.run([sys.executable, '-m', 'venv', str(project / '.venv')], check=True, env=environment)
    stamp = project / '.venv/.oxide-wheel'
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    runtime = python.parent.parent / 'Lib/site-packages/oxide/oxide.dll'
    if not stamp.is_file() or stamp.read_text() != digest or not runtime.is_file():
        subprocess.run([str(python), '-m', 'pip', 'install', '--no-index', '--no-deps',
                        '--force-reinstall', str(wheel)], check=True, env=environment)
        stamp.write_text(digest)
    if not options.install_only:
        return subprocess.call([str(python), str(project / 'main.py'), *arguments], cwd=project, env=environment)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
