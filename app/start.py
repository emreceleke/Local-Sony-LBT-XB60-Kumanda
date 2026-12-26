import os,sys,threading,time,subprocess,socket,ipaddress,shutil,urllib.request,logging,winreg
from pathlib import Path
from logging.handlers import RotatingFileHandler
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import sony,oynatici as player
from zeroconf import Zeroconf,ServiceInfo,IPVersion
import qrcode
HOME=Path(os.environ['LOCALAPPDATA'])/'XB60-Kumanda'
APP=ROOT if ROOT.parent.parent==HOME and ROOT.parent.name.startswith('surum-v') else HOME/'app'
RUNTIME=HOME/'app'/'pythonw.exe'
PORT=8765
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME='SonyXB60Remote'
KEY=HOME/'phone.key'
HOST='sony.local'
URL='http://'+HOST+':8765/remote'
LOCAL='http://127.0.0.1:8765/remote'

def token():
    if not KEY.exists():
        with KEY.open('x',encoding='ascii') as f:f.write(sony.secrets.token_urlsafe(24))
    value=KEY.read_text('ascii').strip()
    if len(value)!=32:raise RuntimeError('Telefon bağlantı dosyası bozuk.')
    return value

def startup(enable):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as reg:
        if enable:
            winreg.SetValueEx(reg,NAME,0,winreg.REG_SZ,subprocess.list2cmdline([str(RUNTIME),'-B',str(APP/'start.py'),'auto']))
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

def shortcut():
    # Use the Windows desktop known folder, including OneDrive redirection.
    script = """
    $ErrorActionPreference='Stop'
    $folder=[Environment]::GetFolderPath('DesktopDirectory')
    $shell=New-Object -ComObject WScript.Shell
    $link=$shell.CreateShortcut((Join-Path $folder 'Sony LBT-XB60.lnk'))
    $link.TargetPath=$env:XB60_RUNTIME
    $link.WorkingDirectory=$env:XB60_APP
    $link.Arguments='-B start.py open'
    $link.Description='Sony LBT-XB60'
    $link.IconLocation=(Join-Path $env:LOCALAPPDATA 'XB60-Kumanda\\Pear.exe')+',0'
    $link.Save()
    """
    subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                   env=dict(os.environ,XB60_APP=str(APP), XB60_RUNTIME=str(RUNTIME)),check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)

class Redirect(sony.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.headers.get('Host','').lower().split(':')[0].rstrip('.') not in (HOST,'127.0.0.1'):
            return self.send_error(404)
        self.send_response(302)
        self.send_header('Location',LOCAL if self.client_address[0] in ('127.0.0.1',sony.lan_address) else URL)
        self.send_header('Content-Length','0')
        self.end_headers()

class ExclusiveServer(sony.ThreadingHTTPServer):
    allow_reuse_address=False
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

def server(addr,port=PORT,handler=sony.Remote):
    http=ExclusiveServer((addr,port),handler)
    threading.Thread(target=http.serve_forever,daemon=True).start()
    return http

def show():
    os.startfile(LOCAL+'#'+token())

def wait_for_panel():
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(90):
        try:
            with opener.open(LOCAL+'/health',timeout=1) as reply:
                if reply.read(32)==b'XB60-ready':return True
        except OSError:pass
        time.sleep(.5)
    return False

def open_panel():
    if not player.available(PORT):
        subprocess.Popen([str(RUNTIME),'-B',str(APP/'start.py'),'background'],cwd=HOME)
    if wait_for_panel():show()
    else:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0,'Kumanda başlatılamadı. Windows oturumunu kapatıp yeniden aç.','Sony LBT-XB60',48)

def autoplay(cancel, timeout=70):
    """Only resume during startup. Never toggle playback or change the volume."""
    deadline=time.monotonic()+timeout
    previous=None
    next_play=time.monotonic()+2
    fallback_at=time.monotonic()+16
    restored=False
    while not cancel.is_set() and time.monotonic()<deadline:
        try:
            song=sony.pear('song') or {}
            if cancel.is_set():return
            vid=song.get('videoId')
            pos=float(song.get('elapsedSeconds') or 0)
            paused=song.get('isPaused')
            # Pear can report playing before restoring the previous paused position.
            # Only a progressing clock or a new remote command ends startup retries.
            now=time.monotonic()
            if (vid and previous and previous[0]==vid and not paused
                    and 0 < pos-previous[1] <= now-previous[2]+1.5):
                logging.info('Açılışta oynatma başladı')
                return
            previous=(vid,pos,now)
            if not vid and not restored and now>=fallback_at:
                rows=sony.queue()
                item=sony.active(rows) or next(iter(rows),None)
                saved=player.saved_video()
                if cancel.is_set():return
                if item:
                    sony.pear('queue',{'index':item['index']},'PATCH')
                    restored=True
                elif saved:
                    sony.pear('queue',{'videoId':saved,'insertPosition':'INSERT_AT_END'})
                    restored=True
                    for _ in range(12):
                        if cancel.wait(.4):return
                        queued=next((r for r in sony.queue() if r['id']==saved),None)
                        if queued and not cancel.is_set():
                            sony.pear('queue',{'index':queued['index']},'PATCH')
                            break
                fallback_at=now+8
            if time.monotonic()>=next_play and not cancel.is_set():
                sony.pear('play',{})
                next_play=time.monotonic()+5
        except Exception as exc:
            logging.info('Oynatıcı bekleniyor: %s',type(exc).__name__)
        if cancel.wait(1):return
    if not cancel.is_set():logging.warning('Otomatik oynatma doğrulanamadı')

def begin_autoplay():
    sony.cancel_resume.set()
    stop=threading.Event()
    sony.cancel_resume=stop
    threading.Thread(target=autoplay,args=(stop,),daemon=True).start()


def serve(open_browser=True,updated=False):
    sock=socket.socket()
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
    try:sock.bind(('127.0.0.1',18765))
    except OSError:return
    sony.key=token()
    local=server('127.0.0.1')
    if updated:
        # Both launch paths must point to this version before confirming success.
        shortcut()
        startup(True)
        (ROOT.parent/'ready').write_text('ok',encoding='ascii')
    try:local_redirect=server('127.0.0.1',80,Redirect)
    except OSError:logging.info('Yerel 80 portu kullanımda')
    current=http=redirect=z=None
    failures=0
    while True:
        try:
            addr=lan()
            if addr!=current:
                for listener in (redirect,http):
                    if listener:listener.shutdown();listener.server_close()
                if z:z.close()
                current=http=redirect=z=None
                sony.lan_address=None
                if addr:
                    try:
                        http=server(addr)
                        current=sony.lan_address=addr
                        pairing(addr)
                        redirect=server(addr,80,Redirect)
                    except OSError:logging.exception('LAN bağlantısı veya 80 portu kullanılamıyor')
            if current and not z:
                try:z=announce(current)
                except Exception:logging.exception('mDNS')
            if open_browser and not addr:
                show()
                open_browser=False
            if addr and not player.available(26538):
                sony.cancel_resume.set()
                sony.auth=''
                if failures==0:download()
                failures+=1
                launch('tray')
            if addr and not sony.auth:
                authenticate()
                begin_autoplay()
                failures=0
        except Exception:logging.exception('Başlatma')
        if open_browser:
            try:show();open_browser=False
            except Exception:logging.exception('Tarayıcı')
        time.sleep(10 if not failures else 30)

def copy_changed(src,dst):
    if Path(src).name=='VERSION' or not Path(dst).exists() or Path(src).suffix in ('.py','.html'):
        return shutil.copy2(src,dst)
    return dst

def main(mode):
    HOME.mkdir(parents=True,exist_ok=True)
    os.chdir(HOME)
    if mode=='check':
        import update
        update.version((ROOT/'VERSION').read_text('ascii').strip())
        if 'id="play"' not in (ROOT/'kumanda.html').read_text('utf8'):
            raise RuntimeError('Kumanda HTML doğrulaması başarısız')
        return
    if mode in ('gpu-on','gpu-off'):
        flag=HOME/'gpu-on.flag'
        if mode=='gpu-on':flag.touch()
        else:flag.unlink(missing_ok=True)
        print('Ayar kaydedildi. Sonraki Windows oturumunda uygulanacak.')
        return
    if mode=='open':
        open_panel()
        return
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
        for name in ('Baglanti.cmd','GPU-Ac.cmd','GPU-Kapat.cmd','Otomatik-Baslatmayi-Kapat.cmd','KURULUM.txt'):
            if (ROOT.parent/name).is_file():shutil.copy2(ROOT.parent/name, HOME/name)
        return subprocess.check_call([str(APP/'python.exe'),'-B',str(APP/'start.py'),'install'])
    if mode in ('auto','background','updated'):
        logging.basicConfig(handlers=[RotatingFileHandler(HOME/'kumanda.log',maxBytes=120000,backupCount=1,encoding='utf8')],level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
        if mode=='auto' and not socket_in_use():
            try:
                import update
                for _ in range(4):
                    if lan():break
                    time.sleep(1)
                if update.activate(HOME,ROOT):
                    return
            except Exception:
                logging.exception('Güncelleme başarısız, mevcut sürümle devam ediliyor')
        serve(mode!='background',updated=mode=='updated')
        return
    if not lan():raise RuntimeError('Önce ev ağına bağlan.')
    if not KEY.exists() and player.available(26538):
        raise RuntimeError('Açık Pear uygulamasından tamamen çık ve kurulumu tekrar başlat.')
    download()
    launch('show')
    if not KEY.exists():
        input('YouTube Music içinde giriş yap. İlk kullanımda son parçan yoksa bir şarkı seç. Sonra burada Enter tuşuna bas. ')
    print('Pear sorarsa XB60 bağlantısını onayla.',flush=True)
    authenticate()
    token()
    startup(True)
    shortcut()
    if socket_in_use():
        print('Güncellendi. Yeni sürüm için Windows oturumunu kapatıp yeniden aç.')
    else:
        open_panel()
        os.startfile(pairing(lan()))
    print('Kuruldu. Windows oturumun açıldığında otomatik başlayacak.')

def socket_in_use():
    # The singleton guard binds without listening.
    with socket.socket() as probe:
        try:probe.bind(('127.0.0.1',18765))
        except OSError:return True
    return False

if __name__=='__main__':main(sys.argv[1])
