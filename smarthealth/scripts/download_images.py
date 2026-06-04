"""
Simple helper to download three images (hero, doctor, patient) into static/img/
Usage:
  python scripts/download_images.py <hero_url> <doctor_url> <patient_url>

Requires: requests
  pip install requests

This script saves files as:
  smarthealth/static/img/hero.jpg
  smarthealth/static/img/doctor.jpg
  smarthealth/static/img/patient.jpg

You can paste direct image URLs from Pexels (right-click -> Open image in new tab) or use the Pexels download links.
"""
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    print("Please install requests: pip install requests")
    sys.exit(1)

OUT_DIR = Path(__file__).resolve().parents[1] / 'static' / 'img'
OUT_DIR.mkdir(parents=True, exist_ok=True)

FILES = ['hero.jpg', 'doctor.jpg', 'patient.jpg']


def download(url, dest: Path):
    print(f'Downloading {url} -> {dest.name}')
    r = requests.get(url, stream=True, timeout=30)
    r.raise_for_status()
    with open(dest, 'wb') as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)


def main():
    if len(sys.argv) != 4:
        print('Usage: python scripts/download_images.py <hero_url> <doctor_url> <patient_url>')
        sys.exit(1)
    urls = sys.argv[1:4]
    for url, name in zip(urls, FILES):
        try:
            download(url, OUT_DIR / name)
        except Exception as e:
            print(f'Failed to download {url}: {e}')

    print('Done. Files saved to:', OUT_DIR)
    print('If required by the image license, add attribution in smarthealth/README.md or smarthealth/static/img/ATTRIBUTION.md')


if __name__ == '__main__':
    main()
