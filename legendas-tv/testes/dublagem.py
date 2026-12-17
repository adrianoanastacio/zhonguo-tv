"""Dublagem sem gastar nada: IA, voz do Gemini e site do Douyin de mentira. Kokoro de verdade só com:  python dublagem.py kokoro
Rodar com o python do whisper-ctranslate2."""
import http.server, io, json, os, sys, tempfile, threading, time, types, urllib.request, subprocess, wave
sys.dont_write_bytecode = True; T = tempfile.mkdtemp(); os.environ.update(DUBLAR_PASTA=T + "/dub", DUBLAR_API_VOZ="http://127.0.0.1:8311/voz")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import servidor as s, dublagem as d
import numpy as np
s.CACHE = T; s.CHAVE = "teste"; s.API = "http://x"; s.URL_VIDEO = "http://127.0.0.1:8311/video?"
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x568:d=20:r=25", "-f", "lavfi", "-i", "sine=220:d=20", "-c:v", "libx264", "-g", "50", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", T + "/v.mp4"], check=True)
corpos, vozes, modo, pedidas = [], [], {"br": True, "credito": 999, "lento": 0, "juntos": 99, "agora": 0, "recusas": 0}, []
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): b = open(T + "/v.mp4", "rb").read(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        j = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if modo["agora"] >= modo["juntos"]:
            modo["recusas"] += 1; b = b'{"error":{"code":402,"metadata":{"reason":"in_flight_budget_exhausted"}}}'; self.send_response(402); self.send_header("Content-Length", str(len(b))); self.end_headers(); return self.wfile.write(b)
        modo["agora"] += 1; time.sleep(modo["lento"]); modo["agora"] -= 1; cod, b = 200, b"{}"
        if not modo["br"] and (j["voice"].startswith("pt-br") or j["voice"] in d.FISH.values() and j["voice"] not in d.FISH2.values()): cod = 400
        elif modo["credito"] <= 0: cod = 402
        else:
            modo["credito"] -= 1; vozes.append(j["voice"]); seg = len(j["input"]) / modo.get("ritmo", 12.7); corpos.append(j); falados[int(int(seg * 24000) / 1.5)] = j["input"]; o = io.BytesIO(); w = wave.open(o, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
            hz = 120 if j["voice"] in d.diretora.HOMENS or j["voice"] in modo.get("graves", ()) else 440      # voz de homem grave, as outras agudas
            w.writeframes((np.sin(np.arange(int(seg * 24000)) * 2 * np.pi * hz / 24000) * 9000).astype(np.int16).tobytes()); w.close(); b = o.getvalue()
            if j["response_format"] == "mp3": b = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ar", "44100", "-f", "mp3", "pipe:1"], input=b, capture_output=True).stdout
            elif not j["model"].startswith("google"): cod, b = 400, b"wav nao"
        self.send_response(cod); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8311), H).serve_forever, daemon=True).start()
def ia(u, dados, cab):
    sis, u = (m["content"] for m in json.loads(dados)["messages"])
    if sis == d.tipos.REGRAS: tipos_.append(u); return {"choices": [{"message": {"content": modo.get("tipo", "fala") + "|95|teste"}}]}
    if "Linhas:" not in u: return {"choices": [{"message": {"content": "\n".join(f"{n}|{t[:int(m)]}" for n, _, m, _, t in (l.split("|") for l in u.split("\n")))}}]}
    l = [x.split("|") for x in json.loads(dados)["messages"][1]["content"].split("Linhas:\n")[1].split("\n\n")[0].split("\n")]
    r = [f"{x[0]}|{'M1' if i % 3 == 1 else 'H1'}|calm|{'-' if x[5] == 'marca' else x[5]}" for i, x in enumerate(l)]
    return {"choices": [{"message": {"content": "\n".join(r if modo.get("ia", 1) else r[:1])}}]}
tipos_ = []
# Whisper de mentira: reconhece a gravação pelo tamanho e devolve as palavras pedidas, espalhadas por igual
falados = {}
class Whisper:
    def transcribe(self, y, word_timestamps=False, **k):
        W = types.SimpleNamespace
        if not word_timestamps: return iter(()), W(language="pt", language_probability=1.0)
        txt = falados[min(falados, key=lambda n: abs(n - len(y)))]; seg = len(y) / 16000
        if modo.get("ingles") and txt.count("\n\n") == 0 and modo["ingles"] > 0: modo["ingles"] -= 1; txt = "what the hell"
        elif modo.get("ingles_bloco"): txt = txt.replace(modo["ingles_bloco"], "what is this thing")
        pos, pal = 0, []
        for p in txt.split(): pal.append(W(word=" " + p, start=pos / len(txt) * seg, end=(pos + len(p)) / len(txt) * seg)); pos += len(p) + 1
        return iter([W(words=pal)]), W(language="pt", language_probability=1.0)
s.whisper = Whisper()
def ouvir_linhas(j, mp4, L, zh): return [{"ini": a, "fim": b, "zh": t, "achou": True, "dita": t not in modo.get("nao_ditas", ()), "nota": "nota" if t == modo.get("nota") else "", "marca": None, "tom": 200 + 10 * (n % 2)} for n, (a, b, t) in enumerate(L)]
ouvir_de_verdade = d.ouvir_linhas; d.ouvir_linhas = ouvir_linhas
s.pedir = ia; F = [[1, 3, "Oi, tudo bem com você?"], [4, 6, "Tudo ótimo, e você?"], [7, 9, "marca"], [10, 12, "Vamos comer alguma coisa agora mesmo."], [15, 16, "texto só na tela"]]
def legenda(i, **k): json.dump(dict({"falas": F, "zh": F[:4], "final": True, "fonte": "tela", "por": "ia", "titulo": "t"}, **k), open(s.arquivo(str(i)), "w"))
def it(i, dur=20000): return dict({"id": str(i), "uri": "v0200fg12345", "desc": "t", "dur": dur}, **({"uid": modo["uid"]} if modo.get("uid") else {}))
def espera(ch, t=60):
    for _ in range(t * 10):
        j = d.lista.get(ch)
        if j and j["estado"] in ("pronta", "falhou"): return j
        time.sleep(.1)
    raise SystemExit("demorou: " + str(d.lista.get(ch)))
def pede(i, m="g", **k): o = d.orcamento(str(i), m, 20); return d.pedir(it(i), m, o["teto"], **k)
for i in range(10001, 10012): legenda(i)
vistos = []
def ver(api, chave, c):
    vistos.append(c["model"]); r = modo.get("ver"); assert c["messages"][1]["content"][0]["video_url"]["url"].startswith("data:video/mp4;base64,")
    if not r or modo.get("so2") and len(vistos) == 1: raise OSError("sem resposta")
    return r, .0004
d.pessoas.perguntar = ver
d.iniciar(s)
if sys.argv[1:] == ["kokoro"]:
    pede(10001, "k"); j = espera("10001.k", 120); assert j["estado"] == "pronta", j; print("kokoro ok"); sys.exit()
o = d.orcamento("10001", "g", 20); assert o["exato"] and 0 < o["usd"] < o["teto"] < .01, o
assert pede(10001)["ok"]; j = espera("10001.g"); assert j["estado"] == "pronta" and j["total"] == 3, j; assert 0 < j["custo"] <= o["teto"]; assert abs(d.gasto() - j["custo"]) < 1e-6
p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", d.arquivo("10001.g")], capture_output=True).stdout)["streams"]; assert [x["codec_type"] for x in p] == ["video", "audio"] and abs(float(p[1]["duration"]) - 20) < .2
a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", d.arquivo("10001.g"), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(float)
def tom(a0, f): x = a[int(a0 * 8000):int((a0 + 1) * 8000)]; return abs(np.dot(x, np.exp(-2j * np.pi * f * np.arange(8000) / 8000)))
assert tom(1.2, 440) > 5 * tom(1.2, 220) and tom(17, 220) > 20 * tom(17, 440), "a voz não entrou ou o som original não voltou"
h = s.ThreadingHTTPServer(("127.0.0.1", 8312), s.Pedido); threading.Thread(target=h.serve_forever, daemon=True).start(); U = "http://127.0.0.1:8312"
r = urllib.request.urlopen(urllib.request.Request(U + "/dublado/10001.g.mp4", headers={"Range": "bytes=10-109"})); assert r.status == 206 and len(r.read()) == 100 and r.headers["Content-Range"].startswith("bytes 10-109/")
assert urllib.request.urlopen(urllib.request.Request(U + "/dublado/10001.g.mp4", method="OPTIONS")).headers["Access-Control-Allow-Headers"].startswith("Range")
assert json.load(urllib.request.urlopen(U + "/dublagens"))["lista"][0]["estado"] == "pronta"
for mau in ("/dublado/../servidor.py", "/dublado/10002.g.mp4", "/dublado/10001.x.mp4"):
    try: urllib.request.urlopen(U + mau); raise SystemExit("abriu " + mau)
    except urllib.error.HTTPError as e: assert e.code == 404
modo["br"] = False; vozes.clear(); pede(10002); assert espera("10002.g")["estado"] == "pronta" and set(vozes) <= {"Achird", "Kore", "Aoede", "Puck"} and vozes, vozes; modo["br"] = True
modo["credito"] = 1; pede(10003); j = espera("10003.g"); assert "saldo" in j["erro"]; g0 = d.gasto(); modo["credito"] = 999; vozes.clear(); pede(10003); assert espera("10003.g")["estado"] == "pronta" and len(vozes) == 1, "refez fala já paga"
d.ESPERA = .2; modo.update(juntos=1, lento=.3); legenda(10008, falas=[[k, k + .9, f"Fala número {k} do teste."] for k in range(1, 13)], zh=[[k, k + .9, "x"] for k in range(1, 13)]); vozes.clear(); pede(10008, "f"); j = espera("10008.f")
assert j["estado"] == "pronta" and modo["recusas"] and len(vozes) >= j["total"] and d.JUNTOS == {"max": 1, "agora": 0}, (j, modo, d.JUNTOS); d.JUNTOS["max"] = 3; modo.update(juntos=99, lento=0)
modo["ia"] = 0; pede(10004); assert espera("10004.g")["estado"] in ("pronta", "falhou") and d.lista["10004.g"]["custo"] <= d.lista["10004.g"]["teto"]; modo["ia"] = 1
legenda(10005, zh=[]); assert "fala" in d.orcamento("10005", "g", 20)["recusa"]; assert "20 minutos" in d.orcamento("1", "k", 1300)["recusa"]
assert not d.pedir(it(10006), "g", 0)["ok"], "aceitou sem o preço combinado"; d.LIMITE = d.gasto() + .0001; o = d.orcamento("10006", "g", 20); assert o["gratis"] and "limite" in o["recusa"]; assert not d.pedir(it(10006), "g", 9)["ok"]; d.LIMITE = 5
modo["lento"] = 1; pede(10007); time.sleep(1); d.tirar("10007.g"); time.sleep(3); assert "10007.g" not in d.lista and not os.path.exists(d.partes({"chave": "10007.g"})); modo["lento"] = 0
d.tirar("10001.g"); assert not os.path.exists(d.arquivo("10001.g"))
d.pedir(it(20000), "g", 1); time.sleep(3); assert "20000" in s.pedidos and "20000" in s.videos, "não pediu a legenda"; s.enfileirar([{"id": "30000", "uri": "v0200fg12345"}]); assert "20000" in s.pedidos, "a TV derrubou"; legenda(20000); assert espera("20000.g")["estado"] == "pronta"
# Fish Audio e Qwen: preço de cada um na mesma resposta, MP3, vozes próprias, reserva
o = d.orcamento("10009", "g", 20); assert [x["motor"] for x in o["opcoes"]] == ["g", "f", "q"] and o["opcoes"][0]["teto"] == o["teto"] and all(0 < x["usd"] < x["teto"] for x in o["opcoes"]), o
for m, mod, est in (("f", "fish-audio/s3-pro", "calm"), ("q", "qwen/qwen-audio-3.1-tts-flash", "Speak in Brazilian Portuguese, calm")):
    corpos.clear(); g0 = d.gasto(); assert pede(10009, m)["ok"]; j = espera(f"10009.{m}"); assert j["estado"] == "pronta" and 0 < j["custo"] <= j["teto"] and abs(d.gasto() - g0 - j["custo"]) < 1e-5, j
    assert all(c["model"] == mod and c["instructions"] == est and c["response_format"] == "mp3" for c in corpos), corpos[0]; assert urllib.request.urlopen(U + f"/dublado/10009.{m}.mp4").status == 200
modo["br"] = False; vozes.clear(); pede(10010, "f"); assert espera("10010.f")["estado"] == "pronta" and set(vozes) <= set(d.FISH2.values()); modo["br"] = True
# voz lenta: mede, encurta pela duração real e grava de novo, sem passar do combinado
modo["ritmo"] = 8; legenda(10011, falas=[[k * 2, k * 2 + 1.9, "Esta fala tem mais ou menos trinta."] for k in range(1, 9)], zh=[[k * 2, k * 2 + 1.9, "x"] for k in range(1, 9)]); corpos.clear(); pede(10011, "f"); j = espera("10011.f")
assert j["estado"] == "pronta" and len(corpos) > j["total"] and j["feitas"] == j["total"] and j["custo"] <= j["teto"], (j, len(corpos)); del modo["ritmo"]
for mau in ("x", "", "gf"): 
    try: d.pedir(it(10009), mau, 1); raise SystemExit("aceitou motor " + mau)
    except ValueError: pass
# quem fala, visto no vídeo: manda sobre a IA do texto (que diz M1 na segunda fala), vale para as outras vozes e não é cobrado de novo
legenda(10012, zh=F); modo["ver"] = "P1|homem|vendedor\nP2|homem|cliente\n1|P2\n2|P1\n3|P1\n4|P2\n5|P2"; vistos.clear(); vozes.clear(); g0 = d.gasto(); antes = d.orcamento("10012", "g", 20)
pede(10012); j = espera("10012.g"); assert j["estado"] == "pronta" and set(vozes) == {d.GEMINI["H1"], d.GEMINI["H2"]} and j["custo"] <= j["teto"] and len(vistos) == 1 and abs(d.gasto() - g0 - j["custo"]) < 1e-6, (j, vozes, vistos)
assert d.orcamento("10012", "g", 20)["usd"] < antes["usd"]; vozes.clear(); pede(10012, "q"); assert espera("10012.q")["estado"] == "pronta" and set(vozes) == {d.QWEN["H1"], d.QWEN["H2"]} and len(vistos) == 1, (vozes, vistos)
X = [dict(ini=a, fim=b, texto=c, zh=c) for a, b, c in F]; assert d.assistir({"id": "10012", "motor": "k", "teto": 0}, "", X)["papeis"] == ["H1", "H2", "H2", "H1", "H1"]
legenda(10017, zh=F); vistos.clear(); pede(10017); pede(10017, "f"); pede(10017, "q"); assert all(espera("10017." + m)["estado"] == "pronta" for m in "gfq") and len(vistos) == 1, vistos
# o primeiro modelo não responde: vai para o segundo; resposta incompleta: volta ao jeito antigo e dubla mesmo assim
legenda(10013, zh=F); modo["so2"] = 1; vistos.clear(); pede(10013); assert espera("10013.g")["estado"] == "pronta" and vistos == list(d.pessoas.MODELOS), vistos; del modo["so2"]
legenda(10014, zh=F); modo["ver"] = "P1|homem|x\n1|P1"; vistos.clear(); pede(10014); j = espera("10014.g"); assert j["estado"] == "pronta" and j["custo"] <= j["teto"] and not os.path.exists(d.sabido("10014")), j
g = {"P1": ("homem", ""), "P2": ("mulher", ""), "P3": ("homem", ""), "P4": ("menino", ""), "P5": ("homem", ""), "P6": ("homem", "")}; q = ["P1", "P3", "P3", "P2", "P4", "P5"]
assert d.pessoas.papeis(g, q, [[0, 1]] * 6) == {"P3": "H1", "P1": "H2", "P5": "N", "P2": "M1", "P4": "C"}
# Kokoro: só o reconhecimento é pago, dentro do combinado; sem limite, sem chave ou sem preço confirmado, dubla sem ele
if os.path.exists(d.VOZ_PY):
    modo["ver"] = "P1|mulher|a\nP2|homem|b\n1|P2\n2|P1\n3|P1\n4|P2\n5|P2"; vistos.clear(); legenda(10015, zh=F); o = d.orcamento("10015", "k", 20); assert 0 < o["usd"] < o["teto"] < .002 and o["reconhece"], o
    g0 = d.gasto(); pede(10015, "k"); j = espera("10015.k", 120); assert j["estado"] == "pronta" and len(vistos) == 1 and j["custo"] == .0004 and abs(d.gasto() - g0 - .0004) < 1e-6, j; assert d.orcamento("10015", "k", 20)["usd"] == 0 and d.orcamento("10015", "k", 20)["reconhece"]
    d.LIMITE = d.gasto(); o = d.orcamento("10016", "k", 20); assert o["teto"] == 0 and o["reconhece"] is False and not o.get("recusa"), o; d.LIMITE = 5
    legenda(10016, zh=F); vistos.clear(); d.pedir(it(10016), "k", 0); j = espera("10016.k", 120); assert j["estado"] == "pronta" and not vistos and j["custo"] == 0, j
c = d.pessoas.conferir; q = ["P1"] * 6 + ["P2"] * 6
assert c({"P1": ("homem", "voz feminina suave"), "P2": ("homem", "senhor de óculos")}, q, [.5] * 6 + [.7] * 6)[0] == {"P1": ("mulher", "voz feminina suave"), "P2": ("homem", "senhor de óculos")}
assert c({"P1": ("homem", "narração"), "P2": ("mulher", "avó")}, q, [.96] * 6 + [.1] * 6)[0] == {"P1": ("mulher", "narração"), "P2": ("homem", "avó")}
for t in ("P1|homem|de óculos", "P1|de óculos|homem", "- P1 | de óculos | Homem"): assert d.pessoas.ler(t + "\n1|P1", 1) == ({"P1": ("homem", "de óculos")}, ["P1"]), t
# ---------- a reforma: legenda como base, diretora e blocos ----------
Z = [[1, 3, "你好吗"], [4, 6, "我很好啊"], [6.2, 6.8, "啊"], [7, 8, "怀孕了"], [10, 12, "我们去吃饭吧"], [13, 14, "救命啊"], [15, 16, "海报"]]
P = ["Oi, tudo bem com você?", "Tudo ótimo por aqui.", "Ah!", "Tá grávida?", "Vamos comer alguma coisa agora.", "Socorro, gente!", "Cartaz da parede"]
def tela(i, **k): legenda(i, falas=[[a, b, t] for (a, b, _), t in zip(Z, P)] + k.pop("mais", []), lidas=Z, zh=k.pop("zh", [Z[0], Z[4]]), **k)
# todas as frases escritas entram, mesmo as que o Whisper não ouviu; o "Ah!" fica com o som do ator
tela(20001); b = d.linhas_base(s.abrir("20001")); assert [x[2] for x in b] == P and all(x[4] for x in b), b
assert all(map(d.so_som, ("Ah!", "Hahaha!", "Ai, ai!", "Hum...", "Ah...", "Uh... haha"))) and not any(map(d.so_som, ("Eu...", "Oi", "Ei!", "É", "Ah, é?", "Vai!", "Não", "Ué", "Hã, o quê?", "Ali...")))
# do áudio só entra o que não está escrito
tela(20002, zh=[Z[0], [1.1, 2.9, "你好吗你"], [8.4, 9.8, "再见了我的朋友"], [17, 18, "陈翔六点半"]], mais=[[1.1, 2.9, "Oi, tudo bem?"], [8.4, 9.8, "Tchau, amigo."], [17, 18, "Vinheta."]]); assert [x[2] for x in d.linhas_base(s.abrir("20002"))] == P[:4] + ["Tchau, amigo."] + P[4:]
def resposta(q, vozes1="Orus, Puck", vozes2="Kore, Aoede", n=7): return "HISTÓRIA: Dois amigos conversam.\nPERSONAGENS:\nP1: alguém\nP2: alguém\nFRASES:\n" + "\n".join(f"{k}|{x}|90" for k, x in enumerate(q, 1)) + f"\nELENCO\nELENCO|P1|caricato|voz fina e esquisita|{vozes1}\nELENCO|P2|realista|voz calma|{vozes2}\nMOTIVOS:\nMOTIVO|2|porque sim"
QW = "P1|vendedor, 20 a 30 anos|homem\nP2|cliente, 40 a 50 anos|homem\nCENA|0-20|rua|P1, P2|conversam\n" + "\n".join(f"{k}|P{1 + k % 2}" for k in range(1, 8)); dirs, pedido_ = [], []
def ver2(api, chave, c):
    if "video_url" in str(c["messages"][1]["content"])[:60]: vistos.append(c["model"]); return QW, .003
    dirs.append(c["model"]); pedido_.append(c["messages"][1]["content"]); r = modo.get("dir")
    if r is None: raise OSError("sem resposta")
    return r, .004
d.pessoas.perguntar = ver2; modo["dir"] = resposta(["P1", "P2", "P1", "P2", "P1", "P1", "-"], "Orus, Puck", "Orus, Sadachbia"); modo["nao_ditas"] = ["海报", "怀孕了"]
o = d.orcamento("20001", "gt", 20); ol = d.orcamento("20001", "gl", 20); assert o["opcoes"][0]["motor"] == "gt" and o["usd"] > ol["usd"] and [x["id"] for x in o["diretoras"]] == ["t", "l"], o
vistos.clear(); corpos.clear(); vozes.clear(); assert pede(20001, "gt")["ok"]; j = espera("20001.gt"); assert j["estado"] == "pronta" and j["custo"] <= j["teto"], j
assert dirs == ["openai/gpt-6.1-terra"] and "visto: P" in pedido_[0] and "Hz" in pedido_[0] and "怀孕了" in pedido_[0]
assert set(vozes) == {"Orus", "Sadachbia"}, vozes                                     # vozes da diretora, sem repetir entre pessoas
ditos = " ".join(c["input"] for c in corpos); assert all(x in ditos for x in (P[0], P[1], P[3], P[4], P[5])) and "Cartaz" not in ditos and "Ah!" not in ditos, ditos       # "-" só tira o que o som também não achou
assert all("português do Brasil" in c["instructions"] and c["instructions"].startswith("Fale somente") for c in corpos) and any("fina e esquisita" in c["instructions"] for c in corpos)
assert [x for x in d.publica() if x["chave"] == "20001.gt"][0]["motor"] == "gt" and urllib.request.urlopen(U + "/dublado/20001.gt.mp4").status == 200
# a outra diretora reaproveita quem assistiu; a mesma diretora em outra voz não paga nada de novo
pede(20001, "gl"); assert espera("20001.gl")["estado"] == "pronta" and len(vistos) == 1 and dirs[-1] == "openai/gpt-6-luna"; n = len(dirs); pede(20001, "ft"); assert espera("20001.ft")["estado"] == "pronta" and len(dirs) == n and len(vistos) == 1
assert d.orcamento("20001", "gt", 20)["diretoras"][0]["usd"] == 0
# diretora fora do ar ou incompleta: dubla com o que o primeiro modelo viu
for i, r in ((20003, None), (20004, "FRASES:\n1|P1|90")): tela(i); modo["dir"] = r; pede(i, "gt"); j = espera(f"{i}.gt"); assert j["estado"] == "pronta" and j["custo"] <= j["teto"] and not os.path.exists(d.sabido(f"{i}.t")), j
modo["dir"] = resposta(["P1", "P2"] * 3 + ["P1"])
# música não é dublada e não gasta; comentário só dubla o que foi ouvido
tela(20005); modo["tipo"] = "musica"; g0 = d.gasto(); pede(20005, "gt"); j = espera("20005.gt"); assert j["estado"] == "falhou" and "música" in j["erro"] and d.gasto() == g0; tela(20006, tipo="musica"); assert "música" in d.orcamento("20006", "gt", 20)["recusa"]
tela(20007, tipo="comentario"); modo["tipo"] = "fala"; corpos.clear(); pede(20007, "gt"); assert espera("20007.gt")["estado"] == "pronta" and "grávida" not in " ".join(c["input"] for c in corpos)
# nota colada: sai do chinês e a fala é traduzida de novo
tela(20008); modo["nota"] = "我们去吃饭吧"; refeitas = []; tb, s.traduzir_bloco = getattr(s, "traduzir_bloco"), lambda v, a, z: refeitas.append(z) or ["Bora comer logo!"]; corpos.clear(); pede(20008, "gt"); assert espera("20008.gt")["estado"] == "pronta" and refeitas == [["我们去吃饭吧"]] and "Bora comer logo!" in " ".join(c["input"] for c in corpos); s.traduzir_bloco = tb; del modo["nota"]
# uma fala sai em inglês no bloco: grava de novo só ela
modo["nao_ditas"] = []; tela(20009); modo["ingles_bloco"] = "Socorro, gente!"; corpos.clear(); pede(20009, "gt"); j = espera("20009.gt"); assert j["estado"] == "pronta" and sum("Socorro" in c["input"] for c in corpos) >= 2 and j["custo"] <= j["teto"], corpos; del modo["ingles_bloco"]
# voz desconhecida pela diretora ou do outro gênero: vale outra da lista certa
assert d.diretora.escalar({"P1": {"vozes": ["Kore", "Orus"]}, "P2": {"vozes": ["Orus"]}, "P3": {"vozes": []}}, {"P1": ("homem", ""), "P2": ("homem", ""), "P3": ("mulher", "")}, ["P1", "P2", "P3"]) == {"P1": "Orus", "P2": "Puck", "P3": "Zephyr"}
# alinhador quebrado: fica o tempo da tela
def quebra(*a): raise RuntimeError("x")
d.ouvir_linhas = quebra; tela(20010); pede(20010, "gt"); assert espera("20010.gt")["estado"] == "pronta"
d.ouvir_linhas = ouvir_de_verdade; tela(20011); pede(20011, "gt"); assert espera("20011.gt", 120)["estado"] == "pronta"                  # o alinhador de verdade, num vídeo sem fala
for mau in ("gx", "gtt", "t", "xt"): assert d.partir(mau) is None, mau
if os.path.exists(d.VOZ_PY): tela(20012); pede(20012, "kt"); j = espera("20012.kt", 120); assert j["estado"] == "pronta" and 0 < j["custo"] <= j["teto"], j
v = {"id": "30001", "titulo": "t", "uri": "v0200fg12345", "zh": [[1, 2, "x"]], "lidas": [[3, 4, "歌词"]]}; modo["tipo"] = "musica"; s.por_ia = lambda b: ["pt"] * len(b["zh"]); s.melhorar(v); g = s.abrir("30001"); assert g["tipo"] == "musica" and len(g["falas"]) == 1, g
# ---------- vozes que soam do outro sexo e elenco por canal ----------
assert "Pulcherrima" not in d.diretora.MULHERES and "Gacrux" not in d.diretora.MULHERES and len(d.diretora.MULHERES) == 12
assert d.genero.soa_errado("mulher", .82, 133) and not d.genero.soa_errado("homem", 1.0, 162) and not d.genero.soa_errado("mulher", .65, 178) and not d.genero.soa_errado("menino", .9, 250)
x = np.sin(np.arange(16000) * 2 * np.pi * 133 / 16000).astype(np.float32) * .3; assert abs(d.genero.altura(x) - 133) < 3
modo["nao_ditas"] = []; modo["dir"] = None; modo["tipo"] = "fala"
SERIE = "P1|Tracy, senhora de 70 anos, dona da casa|mulher\nP2|Alex, rapaz de 18 anos, filho dela|homem\nCENA|0-20|casa|P1, P2|conversam\n" + "\n".join(f"{k}|P{1 + k % 2}" for k in range(1, 8))
QW = SERIE; modo["uid"] = "canal1"; dirs.clear(); pedido_.clear(); vistos.clear()
# episódio 1: a diretora escolhe; o elenco fica guardado no canal
modo["dir"] = resposta(["P2", "P1"] * 3 + ["P2"], "Kore, Leda", "Orus, Puck"); tela(20101); corpos.clear(); vozes.clear(); pede(20101, "gt"); assert espera("20101.gt")["estado"] == "pronta"
c = json.load(open(d.canal_arq("canal1")))["personagens"]; assert c["Tracy"]["voz"] == "Kore" and c["Alex"]["voz"] == "Orus" and c["Tracy"]["videos"] == ["20101"], c
# episódio 2: a diretora quer outras vozes, mas os personagens do canal ficam com as suas
modo["dir"] = resposta(["P2", "P1"] * 3 + ["P2"], "Zephyr, Leda", "Puck, Fenrir") + "\nMESMO|P1|Tracy"; tela(20102); vozes.clear(); pede(20102, "gt"); assert espera("20102.gt")["estado"] == "pronta"
assert set(vozes) == {"Kore", "Orus"}, vozes; assert "PERSONAGENS DO CANAL" in pedido_[-1] and "Tracy: mulher" in pedido_[-1] and "voz Kore" in pedido_[-1]
assert json.load(open(d.canal_arq("canal1")))["personagens"]["Tracy"]["videos"] == ["20101", "20102"]
# episódio 3: gente nova não pega a voz de um personagem do canal, mesmo que a diretora peça
QW = SERIE.replace("Alex, rapaz de 18 anos, filho dela", "Bob, vizinho de 40 anos"); modo["dir"] = resposta(["P2", "P1"] * 3 + ["P2"], "Kore", "Orus, Puck"); tela(20103); vozes.clear(); pede(20103, "gt"); assert espera("20103.gt")["estado"] == "pronta"
assert set(vozes) == {"Kore", "Puck"}, vozes
# canal novo, sem elenco; e vídeo sem canal não guarda nada
modo["uid"] = "canal2"; QW = SERIE; modo["dir"] = resposta(["P2", "P1"] * 3 + ["P2"], "Leda", "Fenrir"); tela(20104); vozes.clear(); pede(20104, "gt"); assert espera("20104.gt")["estado"] == "pronta" and set(vozes) == {"Leda", "Fenrir"}, vozes
# a voz da Tracy sai grave: o PC percebe, troca por outra de mulher e regrava só as falas dela
modo["uid"] = "canal3"; modo["graves"] = {"Kore"}; modo["dir"] = resposta(["P2", "P1"] * 3 + ["P2"], "Kore, Leda", "Orus, Puck"); tela(20105); vozes.clear(); pede(20105, "gt"); j = espera("20105.gt")
assert j["estado"] == "pronta" and j["custo"] <= j["teto"] and "Orus" in vozes and vozes.count("Orus") == len([v for v in vozes if v == "Orus"]), (j, vozes)
nova = json.load(open(d.canal_arq("canal3")))["personagens"]["Tracy"]["voz"]; assert nova != "Kore" and nova in d.diretora.MULHERES and nova in vozes, (nova, vozes)
assert all(v != "Orus" for v in vozes[vozes.index(nova):]), vozes                       # o Alex não foi regravado
# sem dinheiro para regravar: fica a voz antiga, sem perder fala
conf = d.conferir_vozes; d.conferir_vozes = lambda j, rot: (j.update(teto=j["custo"] + 1e-4), conf(j, rot))
modo["uid"] = "canal4"; tela(20106); vozes.clear(); pede(20106, "gt"); j = espera("20106.gt"); assert j["estado"] == "pronta" and j["custo"] <= j["teto"] and "Zephyr" not in vozes, (j, vozes)
assert list(json.load(open(d.canal_arq("canal4")))["personagens"]) == ["Alex"]; d.conferir_vozes = conf        # voz que soa errado não vai para o canal
modo.pop("graves"); modo.pop("uid"); QW = SERIE
print("dublagem ok, gasto de mentira US$ %.5f" % d.gasto())
