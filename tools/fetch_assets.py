"""Download pinned, vendored frontend dependencies (no Node required)."""
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / 'static' / 'vendor'
ASSETS = {
    'bootstrap.min.css': 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css',
    'bootstrap.bundle.min.js': 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/js/bootstrap.bundle.min.js',
    'bootstrap.LICENSE': 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/LICENSE',
    'html5-qrcode.min.js': 'https://cdn.jsdelivr.net/npm/html5-qrcode@2.3.8/html5-qrcode.min.js',
    'html5-qrcode.LICENSE': 'https://cdn.jsdelivr.net/npm/html5-qrcode@2.3.8/LICENSE',
}

if __name__ == '__main__':
    ROOT.mkdir(parents=True, exist_ok=True)
    for name, url in ASSETS.items():
        with urlopen(url, timeout=30) as response:
            data = response.read()
        (ROOT / name).write_bytes(data)
        print(f'{name}: {len(data)} bytes')
