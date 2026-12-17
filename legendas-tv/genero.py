"""Voz de homem ou de mulher? Um reconhecedor de pessoas pela voz (CAMPPlus, tirado do Chatterbox; voz/genero.onnx) mais uma regra
simples (voz/genero.npz) aprendida com os atores do emoUERJ, com e sem música por baixo. Funciona com fala em chinês e sem placa de vídeo.
O tom sozinho não bastava: com música de fundo, homem animado mede como mulher."""
import os
import numpy as np

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voz")
_m = None


def _filtros():
    mel = lambda f: 1127 * np.log(1 + f / 700)
    p = np.linspace(mel(20), mel(8000), 82); m = mel(np.arange(257) * 16000 / 512)
    return np.maximum(0, np.minimum((m - p[:-2, None]) / (p[1:-1] - p[:-2])[:, None], (p[2:, None] - m) / (p[2:] - p[1:-1])[:, None])) * (np.arange(257) < 256)


def fbank(x):
    """O mesmo cálculo do Kaldi: 80 faixas, janelas de 25 ms a cada 10 ms."""
    n = 1 + (len(x) - 400) // 160
    q = x[np.arange(400)[None] + 160 * np.arange(n)[:, None]].astype(np.float64)
    q -= q.mean(1, keepdims=True)
    q = np.concatenate([q[:, :1] * .03, q[:, 1:] - .97 * q[:, :-1]], 1) * (.5 - .5 * np.cos(2 * np.pi * np.arange(400) / 399)) ** .85
    f = np.log(np.maximum((np.abs(np.fft.rfft(q, 512)) ** 2) @ _filtros().T, np.finfo(np.float32).eps))
    return (f - f.mean(0)).astype(np.float32)


def modelo():
    global _m
    if _m is None:
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = 4
        _m = ort.InferenceSession(os.path.join(PASTA, "genero.onnx"), o, providers=["CPUExecutionProvider"]), np.load(os.path.join(PASTA, "genero.npz"))
    return _m


def marcas(x, falas):
    """A "impressão digital" da voz em cada fala [ini, fim, ...]; None se for curta demais. x: áudio mono de 16 kHz."""
    s, out = modelo()[0], []
    for f in falas:
        y = x[int(f[0] * 16000):int(min(f[1], f[0] + 6) * 16000)]
        if len(y) < 6400 or np.sqrt((y ** 2).mean()) < .003: out.append(None); continue
        e = s.run(None, {"x": fbank(y)[None]})[0].ravel(); out.append(e / np.linalg.norm(e))
    return out


def mulher(x, falas):
    """Para cada fala, a chance (0 a 1) de ser voz feminina; None se for curta demais."""
    r = modelo()[1]
    return [None if e is None else float(1 / (1 + np.exp(-((e - r["mu"]) * 10 @ r["w"] + r["b"])))) for e in marcas(x, falas)]


def acertar(x, falas, quem, margem=.1):
    """Confere uma lista de quem fala comparando as vozes: a fala que soa bem mais como outra pessoa passa para ela."""
    E = marcas(x, falas); K = [n for n, e in enumerate(E) if e is not None]
    if len(K) < 8 or len(set(quem)) < 2: return quem
    mu = np.mean([E[n] for n in K], 0); X = {n: (E[n] - mu) / np.linalg.norm(E[n] - mu) for n in K}
    dur = [f[1] - f[0] for f in falas]; atual = list(quem)
    for _ in range(3):
        novo = list(atual)
        for n in K:
            c = {}
            for p in set(atual) - {""}:
                outras = [k for k in K if atual[k] == p and k != n]
                if sum(dur[k] for k in outras) >= 6: v = sum(X[k] * dur[k] for k in outras); c[p] = float(X[n] @ v / np.linalg.norm(v))
            if c:
                b = max(c, key=c.get); novo[n] = b if not quem[n] or quem[n] in c and c[b] - c[quem[n]] > margem else quem[n]
        atual = novo
    return atual
