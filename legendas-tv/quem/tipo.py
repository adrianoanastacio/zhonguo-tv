"""Que tipo de texto aparece na tela: fala, comentario, musica ou duvidoso. Usa só o que já está guardado (título, texto da tela, o que foi ouvido)."""
import re
from difflib import SequenceMatcher as S
lim = lambda t: re.sub(r"[^\w]|_", "", t).lower()
FORTE = re.compile(r"演唱会|音乐会|翻唱|歌词|歌曲|音乐分享|音乐推荐|戴上耳机|原唱|live版|音乐现场|唱歌|弹唱|这首歌|好听的歌|听歌|单曲|remix|cover\b|周杰伦|林俊杰|张惠妹|陈粒|薛之谦|邓紫棋|陈奕迅|五月天|李荣浩|毛不易|周深", re.I)
CREDITO = re.compile(r"^\W*(作?[词詞]|作?曲|编曲|演唱|原唱|歌手|制作人?)\s*[:：]|前奏|间奏|尾奏")


def ouvido(lidas, zh, folga=2):
    """Quanto do texto da tela também foi ouvido na mesma hora (0 a 1)."""
    tot = ok = 0
    for a, b, t in lidas:
        t = lim(t); o = lim("".join(f[2] for f in zh if f[1] > a - folga and f[0] < b + folga))
        if t: m = sum(k.size for k in S(None, t, o, False).get_matching_blocks() if k.size >= 2 or len(t) <= 2); tot += len(t); ok += min(m, len(t))
    return ok / max(tot, 1)


def repetidos(lidas):
    """Parte das linhas de 5 letras ou mais que aparece mais de uma vez (refrão)."""
    l = [lim(x[2]) for x in lidas if len(lim(x[2])) >= 5]
    return sum(l.count(x) > 1 for x in l) / max(len(l), 1)


def tipo(titulo, lidas, zh):
    o, r = ouvido(lidas, zh), repetidos(lidas); cred = sum(bool(CREDITO.search(x[2])) for x in lidas); pista = bool(FORTE.search(titulo)); dur = max([x[1] for x in lidas + zh] or [1])
    pq = f"ouvido {o * 100:.0f}%, refrão {r * 100:.0f}%" + (", título de música" if pista else "") + (", créditos de música" if cred else "")
    if cred or pista and (o < .6 or r >= .15) or len(lidas) >= 12 and r >= .3 and o < .75: return "musica", pq
    if o >= .6: return "fala", pq
    if o < .3: return "comentario", pq
    return "duvidoso", pq
