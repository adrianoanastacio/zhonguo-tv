"""Ouve o vídeo e diz, para cada linha da legenda: quando foi dita, se foi mesmo ouvida, a marca da voz e a altura dela.
Uso: venv/bin/python linhas.py video.mp4 entrada.json saida.json   (entrada: {"linhas": [[ini, fim, chinês]], "zh": [[ini, fim, ouvido]]})"""
import json, os, sys
import numpy as np
sys.dont_write_bytecode = True; os.chdir(os.path.dirname(os.path.abspath(__file__)))
import som, encaixar as en, som_igual as si, pessoas_som as ps


def tom(y):
    q = []
    for i in range(0, min(len(y), 16000 * 6) - 1024, 640):
        z = y[i:i + 1024] - y[i:i + 1024].mean()
        if np.sqrt((z ** 2).mean()) < .01: continue
        c = np.correlate(z, z, "full")[1023:]; k = 32 + int(np.argmax(c[32:229]))                  # 70 a 500 Hz
        if c[k] > .5 * c[0]: q.append(16000 / k)
    return round(float(np.median(q))) if len(q) > 2 else 0


def ouvir_linhas(mp4, L, zh):
    x = som.ouvir(mp4, 16000, 1); P = som.letras(x); _, fala, dt = som.segmentar(x); notas = [""] * len(L); lid = [list(l) for l in L]
    for n in range(len(L)):
        t, nota = si.descolar(L, n, zh)
        if nota: lid[n][2], notas[n] = t, nota                        # uma nota parada colada na legenda sai
    achou = som.ajustar(som.alinhar(P, lid), fala, dt); certo, novo = en.encaixar(lid, achou, fala, dt); out = []
    for n, l in enumerate(lid):
        a, b = certo[n]; e = ps.marca(x, a, b)
        out.append({"ini": round(float(a), 2), "fim": round(float(b), 2), "zh": l[2], "achou": not novo[n], "nota": notas[n], "dita": not novo[n] or bool(si.dita(l[2], zh, l[0], l[1])), "marca": None if e is None else [round(float(v), 4) for v in e], "tom": tom(x[int(a * 16000):int(b * 16000)])})
    return out


if __name__ == "__main__":
    e = json.load(open(sys.argv[2])); r = ouvir_linhas(sys.argv[1], e["linhas"], e["zh"])
    with open(sys.argv[3] + ".tmp", "w") as f: json.dump(r, f, ensure_ascii=False)
    os.replace(sys.argv[3] + ".tmp", sys.argv[3])
