from pathlib import Path
import re,urllib.parse
import os,sys,json,secrets,subprocess,hashlib,time,socket,shutil,urllib.request
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
if HOME.name.startswith('surum-v') and HOME.parent.name=='XB60-Kumanda':
    HOME=HOME.parent
EXE=HOME/'Pear.exe'
PROFILE=HOME/'PearProfile'
CONF=PROFILE/'config.json'
SHA='ddc87114ff31a7441fc1536e521a342eabcc7cd347ddfb720d899f1e030aa377'
URL='https://github.com/pear-devs/pear-desktop/releases/download/v3.12.1/YouTube-Music-3.12.1.exe'

def available(port):
    with socket.socket() as c:
        c.settimeout(.3)
        return c.connect_ex(('127.0.0.1',port))==0

def saved_video():
    try:
        url=json.loads(CONF.read_text('utf-8-sig')).get('url','')
        parts=urllib.parse.urlsplit(url)
        if parts.hostname not in ('music.youtube.com','www.youtube.com','youtube.com'):return None
        vid=urllib.parse.parse_qs(parts.query).get('v',[''])[0]
        return vid if re.fullmatch('[A-Za-z0-9_-]{11}',vid) else None
    except (OSError,ValueError,TypeError,AttributeError):return None

def configure(mode):
    PROFILE.mkdir(parents=True,exist_ok=True)
    first=not CONF.exists()
    data={} if first else json.loads(CONF.read_text('utf-8-sig'))
    plugins=data.setdefault('plugins',{})
    api=plugins.setdefault('api-server',{})
    api.update(enabled=True,hostname='127.0.0.1',port=26538,authStrategy='AUTH_AT_FIRST')
    api.setdefault('authorizedClients',[])
    api.setdefault('secret',secrets.token_hex(32))
    visible=first or mode=='show' or not (HOME/'phone.key').exists()
    opts=data.setdefault('options',{})
    opts.update(tray=True,appVisible=visible,disableHardwareAcceleration=not (HOME/'gpu-on.flag').exists(),resumeOnStart=True)
    tmp=CONF.with_suffix('.new')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    tmp.replace(CONF)
    return visible

def verify(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    if h.hexdigest()!=SHA:raise RuntimeError('Pear Desktop dosyası doğrulanamadı.')

