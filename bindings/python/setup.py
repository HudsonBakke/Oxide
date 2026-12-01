"""Build platform-specific ctypes wheels; editable source installs remain supported."""
from pathlib import Path
import struct
import sys

from setuptools import Distribution, setup
from setuptools.command.bdist_wheel import bdist_wheel


class NativeDistribution(Distribution):
    def has_ext_modules(self):
        # Install the ctypes package into platlib even though no CPython extension
        # is compiled. NativeWheel supplies the interpreter-independent ABI tag.
        return True


class NativeWheel(bdist_wheel):
    def finalize_options(self):
        super().finalize_options()
        self.root_is_pure = False

    def get_tag(self):
        # ctypes has no CPython extension ABI, but the bundled DLL is Windows x64.
        return 'py3', 'none', 'win_amd64'

    def run(self):
        package = Path(__file__).resolve().parent / 'oxide'
        if sys.platform != 'win32' or struct.calcsize('P') != 8:
            raise RuntimeError('Oxide binary wheels must be built on Windows x64')
        if not (package / 'oxide.dll').is_file() or not (package / 'licenses/manifest.json').is_file():
            raise RuntimeError('Use scripts/build-packages.py to stage the native runtime and notices before building a wheel')
        super().run()


setup(distclass=NativeDistribution, cmdclass={'bdist_wheel': NativeWheel})
