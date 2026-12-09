"""Build a portable plugin ZIP with the manifest at the archive root."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parents[1]
plugin=root/'plugins/actionguard'
with ZipFile(root/'dist/downloads/actionguard-codex.zip','w',ZIP_DEFLATED) as archive:
    for path in sorted(plugin.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.pyc':
            archive.write(path,path.relative_to(plugin))
print('Packaged ActionGuard for Codex v0.1.0')
