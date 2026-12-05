"""Create a source ZIP from tracked files; excludes secrets, DBs and .venv."""
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]

if __name__ == '__main__':
    tracked = subprocess.check_output(['git',
                                       '-c',
                                       f'safe.directory={ROOT.as_posix()}',
                                       'ls-files',
                                       '-z'],
                                      cwd=ROOT).decode().split('\0')
    archive = ROOT / 'dist' / 'qr-attendance-system.zip'
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, 'w', ZIP_DEFLATED) as output:
        for name in sorted(filter(None, tracked)):
            path = ROOT / name
            if path.is_file():
                output.write(path, 'qr-attendance-system/' + name)
    print(f'Source archive: {archive} ({archive.stat().st_size:,} bytes)')
