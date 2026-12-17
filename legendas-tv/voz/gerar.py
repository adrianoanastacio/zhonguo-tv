import sys,json,time,os,numpy as np,soundfile as sf
V=os.path.dirname(os.path.abspath(__file__)); from kokoro_onnx.tokenizer import Tokenizer
from kokoro_onnx.config import EspeakConfig
import onnxruntime as ort
o=ort.SessionOptions(); o.intra_op_num_threads=4
S=ort.InferenceSession(V+'/modelo/kokoro.onnx',o,providers=['CPUExecutionProvider']); T=Tokenizer(EspeakConfig('/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1','/usr/lib/x86_64-linux-gnu/espeak-ng-data'))   # o do sistema: o do pip falha em pasta de caminho longo
vozes={n:np.fromfile(f'{V}/modelo/{n}.bin',np.float32).reshape(-1,1,256) for n in('pf_dora','pm_alex','pm_santa')}
# o Kokoro foi treinado com um símbolo só para os sons duplos (tch, dj, ei, ou...), como faz o misaki
from phonemizer.backend import EspeakBackend
ESP=EspeakBackend('pt-br',preserve_punctuation=True,with_stress=True,tie='^',language_switch='remove-flags')
DUPLOS={'a^ɪ':'I','a^ʊ':'W','d^z':'ʣ','d^ʒ':'ʤ','e^ɪ':'A','o^ʊ':'O','ə^ʊ':'Q','t^s':'ʦ','t^ʃ':'ʧ','ɔ^ɪ':'Y'}
def fonemas(t):
    f=ESP.phonemize([t])[0].strip()
    for a,b in DUPLOS.items(): f=f.replace(a,b)
    return f.replace('^','').replace('-','')
def falar(t,voz,vel=1.0):
    f=fonemas(t); k=T.tokenize(f)[:508]
    a=S.run(None,{'input_ids':np.array([[0,*k,0]],np.int64),'style':vozes[voz][len(k)],'speed':np.array([vel],np.float32)})[0].ravel()
    b=np.where(np.abs(a)>0.01)[0]
    return (a[max(0,b[0]-480):b[-1]+1200] if len(b) else a),f
if __name__=='__main__':
    print([ (i.name,i.type,i.shape) for i in S.get_inputs()])
    x,sr=sf.read(V+'/amostra/o.wav'); F=json.load(open(V+'/../cache/7716893321448164643.v2.json'))['falas'][:25]
    def tom(s):
        r=[]
        for i in range(0,len(s)-1024,400):
            q=s[i:i+1024]*np.hanning(1024)
            if np.sqrt((q**2).mean())<0.01: continue
            c=np.correlate(q,q,'full')[1023:]; c/=c[0]+1e-9; k=40+np.argmax(c[40:230])
            if c[k]>.5: r.append(sr/k)
        return np.median(r) if r else 0
    t0=time.time(); tot=0
    for n,(a,b,t) in enumerate(F):
        y,f=falar(t,'pm_alex'); d=len(y)/24000; tot+=d; prox=F[n+1][0] if n+1<len(F) else 79
        print(f'{n:2} tom {tom(x[int(a*sr):int(b*sr)]):4.0f}Hz vaga {prox-a:4.1f}s fala {d:4.1f}s {d/(prox-a):.2f}x {t[:60]}'+(f'  [{f}]' if n in(1,8) else ''))
    print(f'{tot:.0f}s de voz em {time.time()-t0:.0f}s')
