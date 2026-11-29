"""Application-location discovery, independent of the shell's working directory."""
from pathlib import Path
import sys


def discover_root(base):
    base=Path(base).resolve()
    for directory in (base,*base.parents):
        if (directory/'oxide.game').is_file() or (directory/'assets').is_dir():
            return directory
    return base


def application_directory():
    if getattr(sys,'frozen',False):
        return Path(sys.executable).resolve().parent
    main=sys.modules.get('__main__')
    entry=getattr(main,'__file__',None)
    if entry and not entry.startswith('<'):
        return Path(entry).resolve().parent
    # Interactive hosts have no script; capture their directory when creating a loader.
    return Path.cwd()


def game_root():
    return discover_root(application_directory())
