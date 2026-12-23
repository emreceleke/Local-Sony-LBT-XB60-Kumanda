import os,sys,threading,time,subprocess,socket,ipaddress,shutil,urllib.request,logging,winreg,html
from pathlib import Path
from logging.handlers import RotatingFileHandler
import sony,oynatici as player
from zeroconf import Zeroconf,ServiceInfo,IPVersion
import qrcode
ROOT=Path(__file__).resolve().parent
HOME=Path(os.environ['LOCALAPPDATA'])/'XB60-Kumanda'
APP=HOME/'app'
PORT=8765
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME='SonyXB60Remote'
KEY=HOME/'phone.key'
HOST='sony.local'
URL='http://'+HOST+':8765/remote'

def token():
    if not KEY.exists():
        with KEY.open('x',encoding='ascii') as f:f.write(sony.secrets.token_urlsafe(24))
    value=KEY.read_text('ascii').strip()
    if len(value)!=32:raise RuntimeError('Telefon bağlantı dosyası bozuk.')
    return value

def startup(enable):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as reg:
        if enable:
            winreg.SetValueEx(reg,NAME,0,winreg.REG_SZ,subprocess.list2cmdline([str(APP/'pythonw.exe'),'-B',str(APP/'start.py'),'auto']))
        else:
            try:winreg.DeleteValue(reg,NAME)
            except FileNotFoundError:pass

def lan():
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',9))
            addr=s.getsockname()[0]
        if any(ipaddress.ip_address(addr) in ipaddress.ip_network(net) for net in ['192.168.0.0/16','10.0.0.0/8','172.16.0.0/12']):return addr
    except OSError:pass

def qr(url):
    code=qrcode.QRCode(border=4)
    code.add_data(url)
    matrix=code.get_matrix()
    n=len(matrix)
    path=''.join(f'M{x} {y}h1v1h-1z' for y,row in enumerate(matrix) for x,v in enumerate(row) if v)
    return f'<svg width="275" height="275" style="background:white" viewBox="0 0 {n} {n}" shape-rendering="crispEdges"><path d="{path}"/></svg>'

def pairing(addr):
    key=token()
    page='<meta charset="utf-8"><title>XB60 • Telefon</title><style>body{background:#161719;color:#eee;font:18px Segoe UI;text-align:center;padding:25px}h1{color:#ffad54}section{display:inline-block;margin:10px 22px;vertical-align:top}p{color:#cfdbdc}code{font-size:14px}</style><h1>SONY • LBT-XB60</h1><p>Telefonu aynı Wi-Fi ağına bağla. Soldaki kodu bir kez okut ve açılan sayfayı yer imlerine ekle.</p>'
    for title,url in [('Sabit adres',URL),('Ad çözülmezse',f'http://{addr}:8765/remote')]:
        link=url+'#'+key
        page+=f'<section><h3>{title}</h3>{qr(link)}<p>{url}</p><code>{link}</code></section>'
    page+='<p>Kodları paylaşma. Bu pencereyi kapatabilirsin.</p>'
    path=HOME/'Telefon.html'
    path.write_text(page,'utf8')
    return path

def download():
    if not player.EXE.exists():
        print('Pear Desktop indiriliyor (238 MB). Lütfen bekle.',flush=True)
        tmp=player.EXE.with_suffix('.download')
        with urllib.request.urlopen(player.URL,timeout=90) as res,tmp.open('wb') as dest:
            shutil.copyfileobj(res,dest,1024*1024)
        player.verify(tmp)
        tmp.replace(player.EXE)
    player.verify(player.EXE)

def launch(mode):
    if player.available(26538):return
    player.configure(mode)
    subprocess.Popen([str(player.EXE),'--user-data-dir='+str(player.PROFILE)],cwd=HOME)
    for i in range(120):
        if player.available(26538):return
        time.sleep(1)
    raise RuntimeError('Pear açılamadı. YouTube Music uygulamasını kontrol et.')

def authenticate():
    sony.auth=sony.pear('/auth/XB60',{})['accessToken']

def announce(addr):
    z=Zeroconf(interfaces=[addr],ip_version=IPVersion.V4Only)
    info=ServiceInfo('_http._tcp.local.','XB60._http._tcp.local.',addresses=[socket.inet_aton(addr)],port=PORT,server=HOST+'.',properties={'path':'/remote'})
    try:z.register_service(info)
    except Exception:
        z.close()
        raise
    return z

def server(addr):
    http=sony.ThreadingHTTPServer((addr,PORT),sony.Remote)
    threading.Thread(target=http.serve_forever,daemon=True).start()
    return http

def serve():
    sock=socket.socket()
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
    try:sock.bind(('127.0.0.1',18765))
    except OSError:return
    sony.key=token()
    current=http=z=None
    failures=0
    while True:
        try:
            addr=lan()
            if addr!=current:
                if http:http.shutdown();http.server_close();http=None
                if z:z.close();z=None
                current=None
                if addr:
                    http=server(addr)
                    current=addr
                    pairing(addr)
            if addr and not z:
                try:z=announce(addr)
                except Exception:logging.exception('mDNS')
            if addr and not player.available(26538):
                sony.auth=''
                if failures==0:download()
                failures+=1
                launch('tray')
            if addr and not sony.auth:
                authenticate()
                failures=0
        except Exception:logging.exception('Başlatma')
        time.sleep(10 if not failures else 30)

def copy_changed(src,dst):
    if not Path(dst).exists() or Path(src).suffix in ('.py','.html'):
        return shutil.copy2(src,dst)
    return dst

def main(mode):
    HOME.mkdir(parents=True,exist_ok=True)
    os.chdir(HOME)
    if mode=='disable':
        startup(False)
        print('Sonraki oturumlar için otomatik başlatma kapatıldı.')
        return
    if mode=='link':
        if not KEY.exists():raise RuntimeError('Önce KUR.cmd dosyasını çalıştır.')
        if not lan():raise RuntimeError('Ev ağına bağlan.')
        os.startfile(pairing(lan()))
        return
    if mode=='install' and ROOT!=APP:
        shutil.copytree(ROOT,APP,dirs_exist_ok=True,copy_function=copy_changed)
        return subprocess.check_call([str(APP/'python.exe'),'-B',str(APP/'start.py'),'install'])
    if mode=='auto':
        logging.basicConfig(handlers=[RotatingFileHandler(HOME/'kumanda.log',maxBytes=120000,backupCount=1,encoding='utf8')],level=logging.WARNING)
        serve()
        return
    if not lan():raise RuntimeError('Önce ev ağına bağlan.')
    if not KEY.exists() and player.available(26538):
        raise RuntimeError('Açık Pear uygulamasından tamamen çık ve kurulumu tekrar başlat.')
    download()
    launch('show')
    if not KEY.exists():
        input('YouTube Music içinde giriş yap. Bir şarkı açıp duraklat. Sonra burada Enter tuşuna bas. ')
    print('Pear sorarsa XB60 bağlantısını onayla.',flush=True)
    authenticate()
    token()
    startup(True)
    subprocess.Popen([str(APP/'pythonw.exe'),'-B',str(APP/'start.py'),'auto'],cwd=HOME)
    for _ in range(40):
        time.sleep(.5)
        try:
            with socket.create_connection((lan(),PORT),timeout=1):break
        except OSError:continue
    else:raise RuntimeError('Kumanda başlamadı. Kumanda günlüğüne bak.')
    time.sleep(2)
    os.startfile(pairing(lan()))
    print('Kuruldu. Windows oturumun açıldığında otomatik başlayacak.')
if __name__=='__main__':main(sys.argv[1])

