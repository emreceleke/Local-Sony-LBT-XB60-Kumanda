from pathlib import Path
import hashlib,io,urllib.request,zipfile

runtime = [('https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip', '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'), ('https://files.pythonhosted.org/packages/1b/a8/070f6d8ae0e7cbe59b05df7a2326ce592503c30ac913b3d27d9868f438f3/zeroconf-0.154.1-cp314-cp314-win_amd64.whl', 'd3af6b50fb4e9878b4f88f367ba06013904734262763ce4b6183b8defa067a8d'), ('https://files.pythonhosted.org/packages/9c/1f/19ebc343cc71a7ffa78f17018535adc5cbdd87afb31d7c34874680148b32/ifaddr-0.2.0-py3-none-any.whl', '085e0305cfe6f16ab12d72e2024030f5d52674afad6911bb1eee207177b8a748'), ('https://files.pythonhosted.org/packages/cb/3b/1d8a6af6db744ba52478a23957c081691a16276bd81543abf99635b64ad1/qrcode-8.3.1-py3-none-any.whl', '2676ce398e63997f1b56398940dd7371188de4953c6443f42f4d039f17a0f905')]
root = Path(__file__).resolve().parent
with zipfile.ZipFile(root/'Sony-Lenovo.zip','w',compression=zipfile.ZIP_DEFLATED) as out:
    for url,digest in runtime:
        data=urllib.request.urlopen(url,timeout=90).read()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError('SHA-256 mismatch')
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            for item in package.infolist():
                if not item.is_dir():
                    out.writestr('app/'+item.filename,package.read(item))
    for name in ['app/update.py','app/VERSION','GPU-Ac.cmd','GPU-Kapat.cmd','app/kumanda.html','app/sony.py','app/oynatici.py','app/start.py','KUR.cmd','KURULUM.txt','Baglanti.cmd','Otomatik-Baslatmayi-Kapat.cmd']:
        out.write(root/name,name)
