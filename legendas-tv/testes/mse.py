"""Roda mse.js no Chrome com vídeos de verdade. Uso: python3 mse.py PASTA (com a.mp4 b.mp4 1-3 MB, c d 3-6 MB, e grande)"""
import sys,os,re,json,threading,subprocess,tempfile,time
from http.server import *
V=sys.argv[1]; T=os.path.dirname(os.path.abspath(__file__)); A=T+'/../app-tv'; ped={}; fim=threading.Event()
class H(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def manda(s,b,t,c=200,h={}):
        s.send_response(c); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); [s.send_header(*x) for x in h.items()]; s.end_headers()
        try: s.wfile.write(b)
        except OSError: pass
    def do_GET(s):
        if s.path=='/': return s.manda(open(T+'/mse.html','rb').read(),'text/html; charset=utf-8')
        if s.path=='/pedidos': return s.manda(json.dumps(ped).encode(),'application/json')
        m=re.fullmatch(r'/v/(\w)\.mp4',s.path)
        if m:
            b=open(f'{V}/{m[1]}.mp4','rb').read(); a,z=map(int,re.findall(r'\d+',s.headers['Range'])); z=min(z,len(b)-1); p=ped.setdefault(m[1],{'n':0,'fim':False}); p['n']+=1; p['fim']|=z==len(b)-1; time.sleep(.15)
            return s.manda(b[a:z+1],'video/mp4',206,{'Content-Range':f'bytes {a}-{z}/{len(b)}'})
        if re.fullmatch(r'/js/[\w/.]+\.js',s.path): return s.manda(open(A+s.path,'rb').read(),'text/javascript; charset=utf-8')
        s.manda(b'','text/plain',404)
    def do_POST(s): print(s.rfile.read(int(s.headers['Content-Length'])).decode()); s.manda(b'','text/plain'); fim.set()
h=ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=h.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    p=subprocess.Popen(['google-chrome','--headless=new','--no-first-run','--mute-audio','--autoplay-policy=no-user-gesture-required','--user-data-dir='+d,f'http://127.0.0.1:{h.server_port}/'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if not fim.wait(200): print('não terminou')
    p.terminate(); p.wait(); time.sleep(1)
