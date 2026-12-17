"""A linha da tela foi dita? Compara pelo som (pinyin) com o que foi ouvido e separa notas coladas na legenda."""
import re
from difflib import SequenceMatcher as S
from pypinyin import lazy_pinyin, Style
import tipo
PAR = {"zh": "z", "ch": "c", "sh": "s", "n": "l", "r": "l", "h": "f", "g": "k", "b": "p", "d": "t", "j": "q"}
INI = re.compile(r"^(zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw]?)(.*)$")


def silabas(t):
    r = []
    for p in lazy_pinyin(tipo.lim(t), style=Style.NORMAL, errors=lambda x: list(x)):
        a, b = INI.match(p).groups(); r.append((PAR.get(a, a), b.replace("ng", "n")))
    return r


def par(x, y): return (x[0] == y[0]) * .45 + (1 if x[1] == y[1] else .5 if x[1][-1:] == y[1][-1:] and x[1][:1] == y[1][:1] else 0) * .55


def soa(t, ouvido):
    """0 a 1: quanto da frase aparece, em ordem, em algum ponto do que foi ouvido. Pular sílaba custa."""
    a, b = silabas(t), silabas(ouvido)
    if not a or not b: return 0
    ant = [0.0] * (len(b) + 1)
    for x in a:
        at = [ant[0] - .2]
        for j, y in enumerate(b, 1): at.append(max(ant[j - 1] + (par(x, y) if par(x, y) >= .5 else -.1), ant[j] - .2, at[-1] - .2))
        ant = at
    return max(0, max(ant)) / len(a)


def perto(zh, a, b, f=1.5): return " ".join(x[2] for x in zh if x[1] > a - f and x[0] < b + f)


def limite(t): n = len(tipo.lim(t)); return .75 if n <= 3 else .62 if n <= 6 else .5


def dita(t, zh, a, b): return soa(t, perto(zh, a, b)) >= limite(t)


def descolar(lid, n, zh):
    """Tira da linha n os pedaços parados (iguais aos da linha vizinha, enquanto o resto muda) que não foram ditos. Devolve (legenda, nota)."""
    a, b, t = lid[n]; ps = [p for p in t.split("，") if p]
    if len(ps) < 2: return t, ""
    viz = [[p for p in lid[m][2].split("，") if p] for m in (n - 1, n + 1) if 0 <= m < len(lid) and lid[m][0] - b < 1.5 and a - lid[m][1] < 1.5]
    def parado(p, v): return len(tipo.lim(p)) >= 2 and any(S(None, p, q, False).ratio() > .8 for q in v)
    for v in viz:
        fixo = [parado(p, v) for p in ps]
        if any(fixo) and not all(fixo):
            i = [k for k, f in enumerate(fixo) if f]; nota = ps[i[0]:i[-1] + 1]; resto = ps[:i[0]] + ps[i[-1] + 1:]
            if resto and not dita("".join(nota), zh, a, b): return "，".join(resto), "，".join(nota)
    return t, ""
