"""Som do vídeo: separa a voz da música, acha onde há fala e alinha cada frase com a voz. Tudo no PC, sem internet."""
import os, re, subprocess
import numpy as np, onnxruntime as ort
import byte_utils
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos"); Z = os.path.join(M, "sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03")
_s = {}


def sessao(nome):
    if nome not in _s:
        o = ort.SessionOptions(); o.intra_op_num_threads = 5; o.log_severity_level = 3
        _s[nome] = ort.InferenceSession(os.path.join(M, nome), o, providers=["CPUExecutionProvider"])
    return _s[nome]


def ouvir(mp4, sr=44100, canais=2):
    b = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", mp4, "-vn", "-ac", str(canais), "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.float32); return x.reshape(-1, canais).T if canais > 1 else x


def so_voz(x):
    """Tira música e barulho (UVR-MDX-NET Voc FT). x: 2 canais a 44,1 kHz -> mono de 16 kHz."""
    N, H, T, F = 6144, 1024, 256, 3072; jan = np.hanning(N + 1)[:-1].astype(np.float32); pad = N // 2; passo = H * (T - 1); margem = N
    util = passo - 2 * margem; n = x.shape[1]; y = np.zeros((2, n + passo), np.float32); p = np.concatenate([np.zeros((2, margem), np.float32), x, np.zeros((2, passo), np.float32)], 1); s = sessao("UVR-MDX-NET-Voc_FT.onnx")
    soma = np.zeros(passo + N, np.float32)
    for t in range(T): soma[t * H:t * H + N] += jan ** 2
    for a in range(0, n, util):
        b = np.pad(p[:, a:a + passo], ((0, 0), (pad, pad)), mode="reflect"); q = np.stack([b[:, t * H:t * H + N] for t in range(T)], 1) * jan
        S = np.fft.rfft(q, axis=2)[:, :, :F].transpose(0, 2, 1); e = np.stack([S[0].real, S[0].imag, S[1].real, S[1].imag])[None].astype(np.float32); e[:, :, :3] = 0
        r = s.run(None, {"input": e})[0][0]; S = np.zeros((2, T, N // 2 + 1), np.complex64); S[0, :, :F] = (r[0] + 1j * r[1]).T; S[1, :, :F] = (r[2] + 1j * r[3]).T
        w = np.fft.irfft(S, n=N, axis=2).astype(np.float32) * jan; o = np.zeros((2, passo + N), np.float32)
        for t in range(T): o[:, t * H:t * H + N] += w[:, t]
        o = (o / np.maximum(soma, 1e-3))[:, pad:pad + passo]; y[:, a:a + util] = o[:, margem:margem + util]
    y = y[:, :n].mean(0)
    b = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", "44100", "-ac", "1", "-i", "pipe:0", "-ar", "16000", "-f", "f32le", "pipe:1"], input=y.tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32)


def segmentar(x):
    """pyannote: a cada 17 ms, em janelas de 10 s, quais das até 3 vozes locais falam. Devolve [(início, matriz quadros x 3)] e a chance de fala por quadro."""
    s = sessao("sherpa-onnx-pyannote-segmentation-3-0/model.onnx"); J, P = 160000, 80000; dt = 270 / 16000; n = len(x); out = []; tot = np.zeros(int(n / 270) + 700); peso = np.zeros_like(tot)
    comb = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1]], np.float32)
    for a in range(0, max(1, n - P), P):
        y = np.pad(x[a:a + J], (0, max(0, J - len(x[a:a + J])))); p = np.exp(s.run(None, {"x": y[None, None].astype(np.float32)})[0][0]); q = p @ comb
        i = round(a / 270); tot[i:i + len(q)] += 1 - p[:, 0]; peso[i:i + len(q)] += 1; out.append((a / 16000 + 991 / 32000, q))
    return out, (tot / np.maximum(peso, 1))[:int(n / 270)], dt


def fbank(x, media=False):
    import kaldi_native_fbank as k
    o = k.FbankOptions(); o.frame_opts.dither = 0; o.frame_opts.samp_freq = 16000; o.mel_opts.num_bins = 80; o.frame_opts.snip_edges = media
    if not media: o.mel_opts.high_freq = -400
    f = k.OnlineFbank(o); f.accept_waveform(16000, x.tolist()); f.input_finished(); r = np.array([f.get_frame(i) for i in range(f.num_frames_ready)], np.float32)
    return r - r.mean(0) if media else r


def letras(x):
    """Log-probabilidade de cada sílaba chinesa a cada 40 ms."""
    s = sessao(os.path.basename(Z) + "/model.int8.onnx"); J, B = 24 * 16000, 2 * 16000; out = []; n = len(x)
    for a in range(0, n, J):
        i = max(0, a - B); f = fbank(x[i:a + J + B]); r = s.run(None, {"x": f[None], "x_lens": np.array([len(f)], np.int64)})[0][0]
        c = (a - i) // 640; out.append(r[c:c + (min(n, a + J) - a) // 640])
    return np.concatenate(out)


DIG = "零一二三四五六七八九"
def numero(t):
    n = int(t)
    if n >= 10000 or len(t) > 1 and t[0] == "0": return "".join(DIG[int(c)] for c in t)
    r, z = "", False
    for v, u in ((1000, "千"), (100, "百"), (10, "十"), (1, "")):
        d = n // v; n %= v
        if d: r += ("零" if z and r else "") + DIG[d] + u; z = False
        elif r: z = True
    return (r[1:] if r.startswith("一十") else r) or "零"


_sp = None
def fichas(t):
    global _sp
    if _sp is None:
        import sentencepiece; _sp = sentencepiece.SentencePieceProcessor(model_file=os.path.join(Z, "bbpe.model"))
    t = re.sub(r"\d+", lambda m: numero(m[0]), t); t = re.sub(r"[^\w]|_", " ", t).upper(); t = re.sub(r"([一-鿿])", r" \1 ", t); t = re.sub(r"\s+", " ", t).strip()
    return _sp.encode(byte_utils.byte_encode(t)) if t else []


def alinhar(L, linhas, folga=1.6, curinga=.35, pular=2.6):
    """L: saída de letras(). linhas: [[ini, fim, texto chinês]]. Viterbi com todas as linhas na ordem; entre elas vale qualquer som e uma linha
    que não é falada pode ser pulada. Devolve, para cada uma, (ini, fim, nota) ou None."""
    T = len(L); dt = .04; livre = L.max(1) - curinga; est = []                       # (ficha ou -1=curinga, -2=vazio, linha)
    F = [fichas(l[2]) for l in linhas]; ini = []
    for i, f in enumerate(F):
        ini.append(len(est)); est.append((-1, i))
        for k, t in enumerate(f):
            if k: est.append((0, i))
            est.append((t, i))
    ini.append(len(est)); est.append((-1, len(F))); S = len(est); tk = np.array([e[0] for e in est]); ln = np.array([e[1] for e in est])
    de = np.array([int((l[0] - folga) / dt) for l in linhas] + [0]); ate = np.array([int((l[1] + folga) / dt) for l in linhas] + [T]); cur = tk == -1
    ok0, ok1 = np.where(cur, -1, de[ln]), np.where(cur, T + 1, ate[ln])
    # de onde pode vir: 0 fica, 1 anterior, 2 dois antes (ficha diferente, pulando o vazio), 3 curinga anterior (linha pulada)
    p1 = np.arange(S) - 1; dois = np.zeros(S, bool)
    for i, f in enumerate(F):
        for k in range(1, len(f)): dois[ini[i] + 1 + 2 * k] = f[k] != f[k - 1]
    pc = np.full(S, -1); cp = np.zeros(S)
    for i in range(len(F)): pc[ini[i + 1]] = ini[i]; cp[ini[i + 1]] = pular * max(1, len(F[i]))
    v = np.full(S, -1e9); v[0] = 0; volta = np.zeros((T, S), np.uint8); NEG = -1e9
    # linhas puladas logo no começo
    for i in range(len(F)): v[ini[i + 1]] = v[ini[i]] - cp[ini[i + 1]]
    for t in range(T):
        e = np.where(cur, livre[t], L[t][np.maximum(tk, 0)]); a = v; b = np.concatenate([[NEG], v[:-1]]); c = np.where(dois, np.concatenate([[NEG, NEG], v[:-2]]), NEG); d = np.where(pc >= 0, v[pc] - cp, NEG)
        m = np.stack([a, b, c, d]); w = m.argmax(0); v = m[w, np.arange(S)] + e; v[(t < ok0) | (t > ok1)] = NEG; volta[t] = w
    s = S - 1 if v[S - 1] > v[S - 2] else S - 2; cam = np.zeros(T, int)
    for t in range(T - 1, -1, -1):
        cam[t] = s; w = volta[t][s]; s = s if w == 0 else s - 1 if w == 1 else s - 2 if w == 2 else pc[s]
    out = []
    for i, f in enumerate(F):
        q = np.where((cam > ini[i]) & (cam < ini[i + 1]))[0]
        if not len(f) or not len(q): out.append(None); continue
        fal = q[tk[cam[q]] > 0]; corte = np.where(np.diff(fal) > 20)[0] + 1        # sílaba perdida longe das outras (mais de 0,8 s): fica o trecho maior
        fal = max(np.split(fal, corte), key=lambda g: len(set(cam[g]))); nota = float(np.mean(np.exp([max(L[t][tk[cam[t]]] for t in fal if cam[t] == e) for e in sorted(set(cam[fal]))]))); out.append((fal[0] * dt, (fal[-1] + 1) * dt, nota) if nota >= .3 else None)
    return out


def ajustar(al, fala, dt, antes=.3, depois=.45):
    """O alinhador marca o meio de cada sílaba: estica as pontas até onde a fala começa e termina de verdade, sem invadir as vizinhas."""
    out = list(al); idx = [i for i, a in enumerate(al) if a]
    for k, i in enumerate(idx):
        a, b, n = al[i]; min_a = al[idx[k - 1]][1] if k else 0; max_b = al[idx[k + 1]][0] if k + 1 < len(idx) else len(fala) * dt
        p = int(a / dt)
        while p > 0 and p * dt > max(min_a, a - antes) and fala[min(p - 1, len(fala) - 1)] > .5: p -= 1
        q = int(b / dt)
        while q < len(fala) - 1 and q * dt < min(max_b, b + depois) and fala[q + 1] > .5: q += 1
        out[i] = (min(a, p * dt), max(b, min(q * dt, max_b)), n)
    for k in range(1, len(idx)):                                       # encostadas: divide o espaço entre as duas
        i, j = idx[k - 1], idx[k]
        if out[i][1] > out[j][0]: m = (al[i][1] + al[j][0]) / 2; out[i] = (out[i][0], m, out[i][2]); out[j] = (m, out[j][1], out[j][2])
    return out
