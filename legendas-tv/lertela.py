"""Lê a legenda chinesa escrita na imagem do vídeo e grava [[inicio, fim, texto], ...] em JSON.

Uso: ocr-venv/bin/python lertela.py video.mp4 saida.json
1. Olha algumas imagens espalhadas para descobrir em que altura a legenda fica.
2. Lê só essa faixa, do começo ao fim. Sem legenda, grava uma lista vazia.
"""
import difflib, json, logging, re, statistics, subprocess, sys
import numpy as np
from rapidocr import RapidOCR

logging.disable(logging.WARNING)
FPS = 2
CHINES = re.compile(r"[一-鿿]")
ler = RapidOCR(params={"EngineConfig.onnxruntime.intra_op_num_threads": 3, "EngineConfig.onnxruntime.inter_op_num_threads": 1,
                       "Det.limit_type": "max", "Det.limit_side_len": 960, "Global.use_cls": False})


def parecido(a, b): return difflib.SequenceMatcher(None, a, b).ratio()


def dados(video):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", video], capture_output=True, check=True).stdout)
    s = j["streams"][0]; w, h = s["width"], s["height"]
    if any(abs(int(x.get("rotation", 0))) % 180 == 90 for x in s.get("side_data_list", [])): w, h = h, w
    e = (1280 if w > h else 720) / w
    return round(w * e / 2) * 2, round(h * e / 2) * 2, float(j["format"]["duration"])


def quadro(video, t, w, h):
    b = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(h, w, 3) if len(b) == w * h * 3 else None


def textos(im):
    r = ler(im)
    if not r.txts: return []
    return [(x, float(c), q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()) for q, x, c in zip(r.boxes, r.txts, r.scores) if c > 0.75]


def igual(a, b):
    """Mesmo texto na tela? Compara os pixels da caixa; as letras pesam mais que o fundo em movimento."""
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
    return d > 0 and (a * b).sum() / d > 0.88


def achar_faixa(video, w, h, dur):
    """A legenda é o texto chinês que muda sempre, centralizado, na mesma altura."""
    n = int(min(16, max(8, dur / 2))); vistos = []; topo = int(h * 0.35)
    for i in range(n):
        im = quadro(video, dur * (i + 0.5) / n, w, h)
        if im is None: continue
        for x, c, x0, y0, x1, y1 in textos(im[topo:]):
            y0 += topo; y1 += topo
            if CHINES.search(x) and abs((x0 + x1) / 2 - w / 2) < w * 0.08 and x1 - x0 > (y1 - y0) * 1.5:
                vistos.append((i, x, (y0 + y1) / 2, y1 - y0))
    melhor = None
    for _, _, y, a in vistos:
        g = [v for v in vistos if abs(v[2] - y) < a * 0.6 and 0.65 < v[3] / a < 1.5]
        dif = []
        for v in g:
            if not any(parecido(v[1], d) > 0.7 for d in dif): dif.append(v[1])
        if melhor is None or len(dif) > melhor[0]: melhor = (len(dif), statistics.median(v[2] for v in g), statistics.median(v[3] for v in g))
    if not melhor or melhor[0] < max(2, n * 0.15): return None
    return melhor[1], melhor[2]


def ler_faixa(video, w, h, cy, alt):
    y0 = max(0, int(cy - alt * 2.2)); y1 = min(h, int(cy + alt * 2.2)); fh = y1 - y0
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-threads", "2", "-i", video, "-vf", f"fps={FPS},scale={w}:{h},crop={w}:{fh}:0:{y0}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n, lidos, antes = 0, [], None            # antes: (caixa, pixels, texto, segurança) da última leitura
    while len(b := p.stdout.read(w * fh * 3)) == w * fh * 3:
        im = np.frombuffer(b, np.uint8).reshape(fh, w, 3)
        if antes:
            xa, ya, xb, yb = antes[0]
            if igual(antes[1], im[ya:yb, xa:xb].max(2).astype(np.float32)):
                lidos.append((n / FPS, antes[2])); n += 1; continue
        linhas = [(a, x, c, x0, x1, b_) for x, c, x0, a, x1, b_ in textos(im)
                  if CHINES.search(x) and abs((x0 + x1) / 2 - w / 2) < w * 0.08 and 0.6 < (b_ - a) / alt < 1.6]
        linhas.sort(); antes = None
        if linhas:
            txt = [(l[1], l[2], (l[3] + l[4]) / 2, (l[0] + l[5]) / 2) for l in linhas]
            cx = [max(0, int(v)) for v in (min(l[3] for l in linhas), min(l[0] for l in linhas), max(l[4] for l in linhas), max(l[5] for l in linhas))]
            antes = (cx, im[cx[1]:cx[3], cx[0]:cx[2]].max(2).astype(np.float32), txt)
            lidos.append((n / FPS, txt))
        n += 1
    p.wait(); return [(t, "，".join(x[0] for x in l), min(x[1] for x in l)) for t, l in so_legenda(lidos, w, alt) if l], n


def so_legenda(lidos, w, alt):
    """Tira texto curto do cenário (a palavra na jaqueta): a legenda fica sempre no mesmo ponto da tela, e ele não.
    Só vale quando quase todas as legendas mais longas estão mesmo no mesmo ponto."""
    longos = {x[0]: x for _, l in lidos if len(l) == 1 for x in l if len(x[0]) >= 5}
    if len(longos) < 8: return lidos
    mx, my = (statistics.median(x[k] for x in longos.values()) for k in (2, 3)); fora = lambda x: abs(x[2] - mx) > w * .06 or abs(x[3] - my) > alt * .2
    if sum(map(fora, longos.values())) > .1 * len(longos): return lidos
    return [(t, [x for x in l if len(x[0]) > 4 or not fora(x)]) for t, l in lidos]


def outra(a, b):
    """Duas legendas parecidas mas diferentes: mesmas letras, menos uma ou poucas trocadas (o 40 virou 20), cada uma lida igual e com
    segurança em pelo menos duas imagens seguidas. Erro de leitura costuma vir inseguro ou numa imagem só."""
    return a != b and len(a) == len(b)


def juntar(lidos, n):
    """A mesma legenda aparece em várias imagens: vira uma fala só, com a leitura mais segura."""
    falas = []; firme = set()
    for k in range(len(lidos) - 1):
        (t, x, c), (t2, x2, c2) = lidos[k], lidos[k + 1]
        if x == x2 and min(c, c2) > .95 and t2 - t <= 1.0 / FPS + .01: firme |= {(t, x), (t2, x2)}
    for t, x, c in lidos:
        troca = falas and (t, x) in firme and falas[-1]["firme"] and outra(falas[-1]["firme"], x)
        if falas and not troca and t - falas[-1]["f"] <= 1.0 / FPS + 0.01 and parecido(falas[-1]["x"], x) > 0.7:
            falas[-1]["f"] = t; falas[-1]["n"] += 1
            if (t, x) in firme: falas[-1]["firme"] = x
            if c > falas[-1]["c"]: falas[-1].update(x=x, c=c)
        else: falas.append({"i": t, "f": t, "x": x, "c": c, "n": 1, "firme": x if (t, x) in firme else ""})
    # texto que fica parado quase o vídeo todo é marca ou título, não legenda
    falas = [f for f in falas if not (f["n"] > 24 and f["n"] > n * 0.4)]
    meio = 0.5 / FPS                              # entrou entre esta imagem e a anterior
    return [[round(max(0, f["i"] - meio), 2), round(f["f"] + meio, 2), f["x"]] for f in falas]


if __name__ == "__main__":
    video, saida = sys.argv[1:3]
    w, h, dur = dados(video); faixa = achar_faixa(video, w, h, dur); falas = []
    if faixa: falas = juntar(*ler_faixa(video, w, h, *faixa))
    with open(saida, "w") as f: json.dump(falas, f, ensure_ascii=False)
