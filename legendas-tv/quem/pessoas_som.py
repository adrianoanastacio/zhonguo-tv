"""Junta o que se vê (modelo de vídeo) com o que se ouve (marca da voz em cada frase)."""
import numpy as np, som
VOZ = "3dspeaker_speech_eres2netv2_sv_zh-cn_16k-common.onnx"


def marca(x, a, b):
    y = x[int(a * 16000):int(b * 16000)]
    if len(y) < 4800 or np.sqrt((y ** 2).mean()) < .002: return None
    e = som.sessao(VOZ).run(None, {"x": som.fbank(y, True)[None]})[0].ravel(); return e / np.linalg.norm(e)


def conferir(E, dur, quem, margem=.3, minimo=6, voltas=5):
    """Passa a frase para outra pessoa quando a voz parece bem mais com a dela. Só compara com quem tem 6 s ou mais de fala."""
    K = [i for i, e in enumerate(E) if e is not None]
    if len(K) < 8: return list(quem)
    mu = np.mean([E[i] for i in K], 0); X = {i: (E[i] - mu) / np.linalg.norm(E[i] - mu) for i in K}; a = list(quem)
    for _ in range(voltas):
        n = list(a)
        for i in K:
            c = {}
            for p in set(a) - {""}:
                o = [k for k in K if a[k] == p and k != i]
                if sum(dur[k] for k in o) >= minimo: v = sum(X[k] * dur[k] for k in o); c[p] = float(X[i] @ v / np.linalg.norm(v))
            if c: b = max(c, key=c.get); n[i] = b if not quem[i] or quem[i] in c and c[b] - c[quem[i]] > margem else quem[i]
        if n == a: break
        a = n
    return a
