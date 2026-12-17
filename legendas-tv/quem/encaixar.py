"""Frase da tela que o alinhamento não achou: usa o tempo da tela, ajustado ao trecho de voz mais próximo, sem entrar nas vizinhas."""
import numpy as np


def encaixar(lid, aj, fala, dt, antes=.3, depois=.5, minimo=.5):
    r = [list(a[:2]) if a else None for a in aj]; novo = [a is None for a in aj]
    for i, l in enumerate(lid):
        if r[i]: continue
        ant = max((x[1] for x in r[:i] if x), default=0); seg = next((x[0] for x in r[i + 1:] if x), 1e9)
        a, b = max(l[0] - antes, ant), min(l[1] + depois, seg)
        if b - a < .25: a, b = l[0], l[1]                                  # sem espaço livre: fica o tempo da tela
        v = np.where(fala[int(a / dt):int(b / dt) + 1] > .5)[0]; s, f = (a + v[0] * dt, a + (v[-1] + 1) * dt) if len(v) * dt >= .15 else (max(a, l[0]), min(b, l[1]))
        if f - s < minimo: f = max(f, min(s + minimo, max(b, f)))
        r[i] = [round(float(s), 2), round(float(f), 2)]
    return r, novo
