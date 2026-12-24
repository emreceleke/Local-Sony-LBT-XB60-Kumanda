"""GitHub Releases updater. Only called on Windows sign-in."""
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.request
import zipfile

REPO = 'emreceleke/Local-Sony-LBT-XB60-Kumanda'
API = f'https://api.github.com/repos/{REPO}/releases/latest'
ASSET = 'Sony-Lenovo.zip'
MAX_BYTES = 96 * 1024 * 1024
TAG = re.compile(r'v(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})')


def version(tag):
    match = TAG.fullmatch(tag)
    if not match:
        raise ValueError('Geçersiz sürüm')
    return tuple(map(int, match.groups()))


def fetch(url, timeout):
    req = urllib.request.Request(url, headers={'User-Agent':'Sony-XB60-Update', 'Cache-Control':'no-cache'})
    return urllib.request.urlopen(req, timeout=timeout)


def latest(installed):
    with fetch(API, 5) as response:
        data = json.loads(response.read(512*1024))
    tag = data['tag_name']
    if data.get('draft') or data.get('prerelease') or version(tag) <= version(installed):
        return None
    asset = next(x for x in data['assets'] if x['name'] == ASSET)
    url = f'https://github.com/{REPO}/releases/download/{tag}/{ASSET}'
    if asset['browser_download_url'] != url or not re.fullmatch('sha256:[0-9a-f]{64}', asset['digest']):
        raise ValueError('Paket adresi veya SHA-256 geçersiz')
    if not 0 < asset['size'] <= MAX_BYTES:
        raise ValueError('Geçersiz paket boyutu')
    return tag, asset


def prepare(directory, tag, asset, runtime):
    package = directory / ASSET
    deadline = time.monotonic() + 60
    digest = hashlib.sha256()
    with fetch(asset['browser_download_url'], 12) as response, package.open('xb') as out:
        while chunk := response.read(256*1024):
            if time.monotonic() > deadline or out.tell()+len(chunk) > asset['size']:
                raise ValueError('İndirme sınırı aşıldı')
            digest.update(chunk)
            out.write(chunk)
    if package.stat().st_size != asset['size'] or 'sha256:'+digest.hexdigest() != asset['digest']:
        raise ValueError('İndirme doğrulanamadı')
    with zipfile.ZipFile(package) as archive:
        if sum(x.file_size for x in archive.infolist()) > 350*1024*1024:
            raise ValueError('Paket çok büyük')
        for entry in archive.infolist():
            if not entry.filename.startswith('app/'):
                continue
            if any(part in ('..','.') or ':' in part or '\\' in part for part in entry.filename.split('/')):
                raise ValueError('Geçersiz dosya adı')
            archive.extract(entry, directory)
    app = directory/'app'
    if (app/'VERSION').read_text('ascii').strip() != tag:
        raise ValueError('Sürüm uyuşmuyor')
    for name in ('python.exe','pythonw.exe','start.py','update.py','sony.py','oynatici.py','kumanda.html'):
        if not (app/name).is_file():
            raise ValueError('Eksik dosya: '+name)
    # Do not replace the interpreter on sign-in. A major runtime upgrade needs manual setup.
    if (app/'pythonw.exe').read_bytes() != (runtime/'pythonw.exe').read_bytes():
        raise RuntimeError('Python sürümü değişti. Sony-Kur.cmd ile güncelle.')
    subprocess.run([str(runtime/'python.exe'),'-B',str(app/'start.py'),'check'],cwd=directory,
                   timeout=20,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    return app


def activate(home, current):
    installed = (current/'VERSION').read_text('ascii').strip()
    result = latest(installed)
    if not result:
        logging.info('Sürüm güncel: %s',installed)
        return None
    tag, asset = result
    logging.info('Güncelleme: %s -> %s',installed,tag)
    with tempfile.TemporaryDirectory(prefix='indir-',dir=home) as tmp:
        staged = prepare(Path(tmp),tag,asset,home/'app')
        # A fresh directory allows rollback without touching running DLLs or user data.
        dest = Path(tempfile.mkdtemp(prefix='surum-'+tag+'-',dir=home))
        staged.rename(dest/'app')
    app=dest/'app'
    child=subprocess.Popen([str(home/'app'/'pythonw.exe'),'-B',str(app/'start.py'),'updated'],cwd=home)
    for _ in range(100):
        if (dest/'ready').exists():
            logging.info('Sürüm etkin: %s',tag)
            return tag
        if child.poll() is not None:
            raise RuntimeError('Yeni sürüm açılamadı')
        time.sleep(.2)
    if child.poll() is None:
        child.terminate()
        child.wait(timeout=5)
    raise TimeoutError('Yeni sürüm zamanında başlamadı')
