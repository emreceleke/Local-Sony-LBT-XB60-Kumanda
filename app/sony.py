"""XB60 LAN remote for Pear Desktop API v1."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import Request,urlopen
from pathlib import Path
import datetime,os,json,secrets,socket,threading,time,re,ipaddress,ssl

base='http://127.0.0.1:26538'
key=os.environ.pop('XB60_RELOAD_KEY',None) or secrets.token_urlsafe(15)
lan_address=None
auth=''
lock=threading.RLock()
cancel_resume=threading.Event()
VERSION=Path(__file__).with_name('VERSION').read_text('ascii').strip()
if not re.fullmatch(r'v[0-9]+[.][0-9]+[.][0-9]+',VERSION):
    raise ValueError('Geçersiz sürüm')

def pear(route,body=None,method=None):
    req=Request(base+('/api/v1/'+route if not route.startswith('/') else route),
                None if body is None else json.dumps(body).encode(),
                {'Authorization':'Bearer '+auth,'Content-Type':'application/json'},method=method)
    with urlopen(req,timeout=35 if route.startswith('/') else 6) as reply:
        return json.loads(reply.read() or b'{}')

def walk(obj):
    if isinstance(obj,dict):
        yield obj
        for v in obj.values():yield from walk(v)
    elif isinstance(obj,list):
        for v in obj:yield from walk(v)

def label(obj):
    if isinstance(obj,str):return obj
    return ''.join(x.get('text','') for x in obj.get('runs',[])) or obj.get('simpleText','')

def results(data):
    found={}
    for node in walk(data):
        r=node.get('musicResponsiveListItemRenderer') or node.get('musicCardShelfRenderer')
        if not r:continue
        cols=[label(x['musicResponsiveListItemFlexColumnRenderer']['text']) for x in r.get('flexColumns',[])]
        vid=r.get('playlistItemData',{}).get('videoId') or next((x['watchEndpoint'].get('videoId') for x in walk(r) if 'watchEndpoint' in x),None)
        name=cols[0] if cols else label(r.get('title',{}))
        if vid and name:
            artist=cols[1] if len(cols)>1 else label(r.get('subtitle',{}))
            found.setdefault(vid,dict(id=vid,title=name,artist=artist[:130]))
    return list(found.values())[:30]

def queue():
    rows=[]
    for i,item in enumerate(pear('queue').get('items',[])):
        r=next((v['playlistPanelVideoRenderer'] for v in walk(item) if 'playlistPanelVideoRenderer' in v),{})
        if r.get('videoId'):
            rows.append(dict(index=i,selected=bool(r.get('selected')),id=r['videoId'],title=label(r.get('title',{})),artist=label(r.get('shortBylineText',{})),time=label(r.get('lengthText',{}))))
    return rows

def select(vid):
    if not re.fullmatch('[a-zA-Z0-9_-]{11}',vid):raise ValueError()
    with lock:
        rows=queue()
        if not any(r['id']==vid for r in rows):
            pear('queue',dict(videoId=vid,insertPosition='INSERT_AFTER_CURRENT_VIDEO'))
        for _ in range(16):
            row=next((r for r in rows if r['id']==vid),None)
            if row:
                pear('queue',{'index':row['index']},'PATCH')
                time.sleep(.25)
                pear('play',{})
                for _ in range(14):
                    s=pear('song')
                    if s.get('videoId')==vid and not s.get('isPaused'):return {}
                    time.sleep(.3)
                break
            time.sleep(.25)
            rows=queue()
        raise RuntimeError('Parça başlamadı. Pear’da bir kez müzik başlatıp tekrar dene.')

def play_next(vid):
    if not re.fullmatch('[a-zA-Z0-9_-]{11}',vid):raise ValueError()
    with lock:
        rows=queue()
        current=next((x for x in rows if x['selected']),None)
        if not current:raise RuntimeError('Önce bir şarkı başlat.')
        target=current['index']+1
        upcoming=next((x for x in rows if x['index']>=target and x['id']==vid),None)
        if upcoming:
            if upcoming['index']==target:return {'already':True}
            pear('queue/'+str(upcoming['index']),{'toIndex':target},'PATCH')
        else:
            pear('queue',{'videoId':vid,'insertPosition':'INSERT_AFTER_CURRENT_VIDEO'})
        for _ in range(16):
            time.sleep(.2)
            rows=queue()
            active=next((x for x in rows if x['selected']),None)
            if active and active['id']==current['id'] and any(
                r['index']==active['index']+1 and r['id']==vid for r in rows):
                return {'already':False}
        raise RuntimeError('Sıradaki parça doğrulanamadı. Çalma sırasını kontrol et.')

generation=0

def recommendations(vid):
    version=datetime.date.today().strftime('1.%Y%m%d.01.00')
    body={'context':{'client':{'clientName':'WEB_REMIX','clientVersion':version,'hl':'tr','gl':'TR'}},
          'videoId':vid,'playlistId':'RDAMVM'+vid,'isAudioOnly':True,
          'enablePersistentPlaylistPanel':True,'tunerSettingValue':'AUTOMIX_SETTING_NORMAL'}
    req=Request('https://music.youtube.com/youtubei/v1/next?prettyPrint=false',
                json.dumps(body).encode(),{'Content-Type':'application/json','Origin':'https://music.youtube.com','User-Agent':'Mozilla/5.0'})
    with urlopen(req,timeout=6) as res:data=json.load(res)
    ids=[]
    for obj in walk(data):
        item=obj.get('playlistPanelVideoRenderer') or {}
        value=item.get('videoId','')
        if re.fullmatch('[a-zA-Z0-9_-]{11}',value) and value!=vid and value not in ids:
            ids.append(value)
    if not ids:raise RuntimeError('Radyo bulunamadı. Mevcut sıran korundu.')
    return ids[:49]

def active(rows):
    return next((r for r in rows if r['selected']),None)

def wait_queue(check,seconds=3):
    until=time.monotonic()+seconds
    while True:
        rows=queue()
        if check(rows):return rows
        if time.monotonic()>until:raise RuntimeError('YouTube Music sırayı güncelleyemedi. Lütfen tekrar dene.')
        time.sleep(.15)

def extend_radio(seed,ids,serial):
    for vid in ids:
        try:
            with lock:
                if serial!=generation:return
                rows=queue()
                if not rows or rows[0]['id']!=seed:return
                if any(x['id']==vid for x in rows):continue
                pear('queue',dict(videoId=vid,insertPosition='INSERT_AT_END'))
                wait_queue(lambda q:any(x['id']==vid for x in q),2)
        except Exception as exc:
            print('Radyo parçası eklenemedi',type(exc).__name__)
        time.sleep(.2)

def start_radio(vid):
    global generation
    if not re.fullmatch('[a-zA-Z0-9_-]{11}',vid):raise ValueError()
    try:ids=recommendations(vid)
    except Exception as exc:raise RuntimeError('YouTube Music radyosu alınamadı. Mevcut sıra korundu.') from exc
    with lock:
        generation+=1
        if pear('shuffle').get('state'):
            pear('shuffle',{})
            time.sleep(.25)
        select(vid)
        rows=wait_queue(lambda q:(active(q) or {}).get('id')==vid)
        pivot=active(rows)['index']
        if not any(r['index']==pivot+1 and r['id']==ids[0] for r in rows):
            pear('queue',dict(videoId=ids[0],insertPosition='INSERT_AFTER_CURRENT_VIDEO'))
        rows=wait_queue(lambda q:(active(q) or {}).get('id')==vid and any(
            r['index']==active(q)['index']+1 and r['id']==ids[0] for r in q))
        pivot=active(rows)['index']
        # Keep playback uninterrupted and retain the first recommendation during the swap.
        for row in reversed(rows):
            if row['index'] not in (pivot,pivot+1):
                pear('queue/'+str(row['index']),method='DELETE')
        wait_queue(lambda q:len(q)>=2 and q[0]['selected'] and q[0]['id']==vid and q[1]['id']==ids[0])
        threading.Thread(target=extend_radio,args=(vid,ids[1:],generation),daemon=True).start()
        return {'radio':True}


def run(d):
    a=d['action']
    if a in ('select','queue-select','toggle-play','previous','next','seek-to'):cancel_resume.set()
    if a=='search':return results(pear('search',{'query':str(d['q'])[:160]}))
    if a=='queue':return queue()
    if a=='play-next':return play_next(d['id'])
    if a=='select':return start_radio(d['id'])
    if a=='queue-select':return select(d['id'])
    if a=='status':
        s=pear('song')
        return dict(song=dict(id=s.get('videoId'),title=s.get('title'),artist=s.get('artist'),paused=s.get('isPaused'),pos=int(s.get('elapsedSeconds') or 0),len=int(s.get('songDuration') or 0)),vol=pear('volume'))
    if a in ('toggle-play','previous','next','toggle-mute','shuffle'):return pear(a,{})
    if a=='volume':return pear(a,{'volume':max(0,min(100,int(d['volume'])))})
    if a=='seek-to':return pear(a,{'seconds':max(0,int(d['seconds']))})
    raise ValueError()

class Remote(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def log_error(self,*args):pass
    def reply(self,data,status=200,mime='application/json'):
        raw=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        if self.path=='/remote/health' and self.client_address[0]=='127.0.0.1':
            return self.reply(b'XB60-ready',200,'text/plain')
        if self.path=='/phone-address' and self.client_address[0]=='127.0.0.1':
            return self.reply({'ip':lan_address})
        if self.path not in ('/','/remote'):return self.send_error(404)
        if self.client_address[0]==lan_address and self.headers.get('Host','').lower().split(':')[0]=='sony.local':
            self.send_response(302)
            self.send_header('Location','http://127.0.0.1:8765/remote')
            self.end_headers()
            return
        self.reply(Path(__file__).with_name('kumanda.html').read_bytes().replace(b'__XB60_VERSION__',VERSION.encode('ascii')),200,'text/html; charset=utf-8')
    def do_POST(self):
        if self.path!='/api' or not secrets.compare_digest(self.headers.get('X-Remote','').encode(),key.encode()):
            return self.reply({},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=4096:raise ValueError()
            result=run(json.loads(self.rfile.read(n)))
        except RuntimeError as e:return self.reply({'error':str(e)},502)
        except Exception as e:
            print(type(e).__name__,str(e)[:100])
            return self.reply({'error':'Pear bağlantısını ve API Server ayarlarını kontrol et.'},502)
        self.reply(result)

