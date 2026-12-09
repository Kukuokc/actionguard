#!/usr/bin/env python3
"""Install the ActionGuard skill locally without connecting an account or changing Codex settings."""
import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import shutil
import sys


def fingerprint(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination', type=Path, default=Path.home()/'.agents/skills/actionguard')
    parser.add_argument('--replace', action='store_true', help='Back up an existing different skill before replacement')
    args = parser.parse_args()
    source = Path(__file__).resolve().parent/'skills/actionguard'
    destination = args.destination.expanduser().absolute()
    if not (source/'SKILL.md').is_file():
        parser.error('The adjacent skills/actionguard folder is missing. Extract the whole package.')
    if destination == source or source in destination.parents or destination in source.parents:
        parser.error('The installation path must be separate from the package source.')
    if destination.is_symlink():
        parser.error('Destination is a symlink. Choose a new directory instead of replacing it.')
    if destination.exists():
        if not destination.is_dir():
            parser.error('Destination exists and is not a directory.')
        if fingerprint(source) == fingerprint(destination):
            print('ActionGuard is already installed at ' + str(destination))
            return 0
        if not args.replace:
            parser.error('A different skill exists. Use --replace to create a backup and install this version.')
        backup = destination.with_name(destination.name+'.backup-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        destination.rename(backup)
        print('Previous version backed up at ' + str(backup))
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    print('Installed ActionGuard at ' + str(destination))
    print('In a new Codex chat, invoke $actionguard. Restart Codex if it is not discovered.')
    print('No accounts, API keys, model settings, hooks, or Codex connections were changed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
