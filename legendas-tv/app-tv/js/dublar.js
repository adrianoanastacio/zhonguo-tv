/* Dublagem: pede ao PC, acompanha e diz qual vídeo tocar. Motores: k = Kokoro (voz feita no PC; só o reconhecimento de quem fala custa, uns centavos); g = Gemini, f = Fish Audio e q = Qwen (pagos).
 * Depois do motor vem a diretora, a IA que lê a história, decide quem fala e escolhe as vozes: "gt" = Gemini com a Terra, "gl" = Gemini com a Luna; sem letra, dublagem antiga.
 * O vídeo dublado é um arquivo do PC; no app ele é uma cópia do item com id próprio ("123-g"), orig = id do Douyin e dub = motor. ES5. */
var Dublar = (function () {
    "use strict";
    var ESPERANDO = "legenda.dub.esperando.v1", VISTAS = "legenda.dub.vistas.v1";
    var MOTOR = {k: "Kokoro", g: "Gemini", f: "Fish Audio", q: "Qwen"}, DIRETORA = {t: "Terra", l: "Luna"}, QUAL = "legenda.diretora.v1", NOME = {}, RAPIDO_MS = 5000, LENTO_MS = 60000;
    var lista = [], esperando = ler(ESPERANDO), vistas = ler(VISTAS), avisar = null, mudou = null, consultou = 0, ocupado = false, ja = "";

    (function () {
        for (var m in MOTOR) { if (MOTOR.hasOwnProperty(m)) { NOME[m] = MOTOR[m]; NOME[m + "t"] = MOTOR[m] + " · Terra"; NOME[m + "l"] = MOTOR[m] + " · Luna"; } }
    })();
    function pago(m) { return !!m && m.charAt(0) !== "k"; }
    function doVideo(id, pagas) {
        return lista.filter(function (j) { return pago(j.motor) === pagas && j.chave === id + "." + j.motor && j.estado !== "falhou"; })
                    .sort(function (a, b) { return b.em - a.em; });
    }
    function diretora() { var d = null; try { d = localStorage.getItem(QUAL); } catch (e) {} return d === "l" ? "l" : "t"; }
    function ler(k) { try { return JSON.parse(localStorage.getItem(k) || "{}") || {}; } catch (e) { return {}; } }
    function por(k, o) { try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) {} }
    function pc(metodo, caminho, corpo, ok) {
        if (typeof LEGENDA_PC === "undefined" || !LEGENDA_PC) { ok(null); return; }
        var x = new XMLHttpRequest();
        x.open(metodo, LEGENDA_PC + caminho, true);
        x.timeout = 8000;
        x.onload = function () { var j = null; try { j = JSON.parse(x.responseText); } catch (e) {} ok(x.status === 200 ? j : null); };
        x.onerror = x.ontimeout = function () { ok(null); };
        x.send(corpo ? JSON.stringify(corpo) : null);
    }
    function original(it) {
        if (!it || !it.dub) { return it; }
        var c = {}, k;
        for (k in it) { if (it.hasOwnProperty(k) && k !== "dub" && k !== "orig") { c[k] = it[k]; } }
        c.id = it.orig;
        return c;
    }
    function dublado(it, motor) {
        var c = {}, k, o = original(it);
        for (k in o) { if (o.hasOwnProperty(k)) { c[k] = o[k]; } }
        c.id = o.id + "-" + motor; c.orig = o.id; c.dub = motor;
        return c;
    }
    function acabou(j) { return j.estado === "pronta" || j.estado === "falhou"; }
    function ha() { for (var k in esperando) { if (esperando.hasOwnProperty(k)) { return true; } } return false; }
    function receber(j) {
        ocupado = false;
        if (!j || !j.lista) { return; }
        var vivos = {}, i, x;
        lista = j.lista;
        for (i = 0; i < lista.length; i++) {
            x = lista[i]; vivos[x.chave] = true;
            if (!acabou(x)) { esperando[x.chave] = 1; }
            else if (esperando[x.chave]) {
                delete esperando[x.chave];
                if (avisar) { avisar(x.estado === "pronta" ? "Dublagem pronta (" + NOME[x.motor] + ")" : "A dublagem não deu certo: " + x.erro, x.it); }
            }
        }
        for (i in esperando) { if (!vivos[i]) { delete esperando[i]; } }
        for (i in vistas) { if (!vivos[i]) { delete vistas[i]; } }
        x = JSON.stringify(lista);
        if (x !== ja) { ja = x; por(ESPERANDO, esperando); por(VISTAS, vistas); if (mudou) { mudou(); } }
    }
    function buscar() {
        if (ocupado) { return; }
        ocupado = true; consultou = Date.now();
        pc("GET", "/dublagens", null, receber);
    }
    return {
        NOME: NOME,
        pago: pago,
        /* a diretora escolhida na TV, lembrada de uma vez para outra */
        diretora: diretora,
        nomeDiretora: function () { return DIRETORA[diretora()]; },
        trocarDiretora: function () { try { localStorage.setItem(QUAL, diretora() === "t" ? "l" : "t"); } catch (e) {} },
        /* as dublagens pagas deste vídeo que existem ou estão sendo feitas, a mais nova primeiro */
        pagas: function (id) { return doVideo(id, true); },
        gratis: function (id) { return doVideo(id, false); },
        ligar: function (aviso, aoMudar) {
            avisar = aviso; mudou = aoMudar;
            buscar();
            setInterval(function () { if (Date.now() - consultou >= (ha() ? RAPIDO_MS : LENTO_MS)) { buscar(); } }, 1000);
        },
        buscar: buscar,
        original: original,
        dublado: dublado,
        endereco: function (it) { return LEGENDA_PC + "/dublado/" + it.orig + "." + it.dub + ".mp4"; },
        lista: function () { return lista; },
        de: function (id, motor) { for (var i = 0; i < lista.length; i++) { if (lista[i].chave === id + "." + motor) { return lista[i]; } } return null; },
        acabou: acabou,
        nova: function (j) { return j.estado === "pronta" && !vistas[j.chave]; },
        vista: function (it) { if (it.dub && !vistas[it.orig + "." + it.dub]) { vistas[it.orig + "." + it.dub] = 1; por(VISTAS, vistas); if (mudou) { mudou(); } } },
        /* em que pé está, em poucas palavras */
        situacao: function (j) {
            if (j.estado === "pronta") { return "Dublagem pronta"; }
            if (j.estado === "falhou") { return "Não deu certo: " + j.erro; }
            if (j.estado === "vozes" && j.total) { return "Gravando vozes: " + j.feitas + " de " + j.total; }
            return {fila: "Dublagem na fila", legenda: "Esperando a legenda", video: "Baixando o vídeo", roteiro: "Preparando as falas", vozes: "Gravando vozes", montando: "Montando o vídeo"}[j.estado] || "Preparando";
        },
        orcar: function (it, motor, ok) { var o = original(it); pc("POST", "/dublar/orcamento", {id: o.id, motor: motor, dur: Math.round(o.dur / 1000)}, ok); },
        pedir: function (it, motor, teto, ok) {
            var o = original(it), c = {}, k;
            for (k in o) { if (o.hasOwnProperty(k) && k !== "url") { c[k] = o[k]; } }
            c.desc = String(o.desc || "").slice(0, 300);
            pc("POST", "/dublar", {it: c, motor: motor, teto: teto}, function (j) {
                if (j && j.ok) { esperando[o.id + "." + motor] = 1; delete vistas[o.id + "." + motor]; por(ESPERANDO, esperando); ocupado = false; buscar(); }
                ok(j);
            });
        },
        tirar: function (chave, ok) { delete esperando[chave]; pc("POST", "/dublar/tirar", {chave: chave}, function (j) { ocupado = false; buscar(); if (ok) { ok(j); } }); }
    };
})();

/* A tela Fila: o que foi guardado com Depois e as dublagens, primeiro o que já dá para ver. */
var Fila = (function () {
    "use strict";
    function ha(ms) {
        var m = Math.floor((Date.now() - ms) / 60000);
        return m < 1 ? "agora" : m < 60 ? "há " + m + " min" : m < 1440 ? "há " + Math.floor(m / 60) + " h" : "há " + Math.floor(m / 1440) + " d";
    }
    function entradas() {
        var l = Depois.lista().map(function (g) {
            return {tipo: "depois", id: g.it.id, it: g.it, em: g.em, pronto: !!g.estado, falhou: g.estado === "falhou",
                    rotulo: g.estado === "pronta" ? "Legenda pronta" + (g.voltou ? " · já apareceu" : "") : g.estado === "falhou" ? "Não teve legenda" : "Preparando legenda · " + ha(g.em)};
        }).concat(Dublar.lista().map(function (j) {
            var p = j.estado === "pronta";
            return {tipo: "dub", id: j.it.id + "-" + j.motor, it: Dublar.dublado(j.it, j.motor), em: j.em * 1000, pronto: p, falhou: j.estado === "falhou", job: j,
                    rotulo: (p ? "Dublado com " + Dublar.NOME[j.motor] : Dublar.situacao(j))};
        }));
        return l.sort(function (a, b) { return (b.pronto ? 1 : 0) - (a.pronto ? 1 : 0) || b.em - a.em; });
    }
    return {
        entradas: entradas,
        /* quantos esperam a pessoa ou o PC: guardados, dublagens em andamento e dublagens prontas ainda não vistas */
        quantos: function () { return Depois.lista().length + Dublar.lista().filter(function (j) { return !Dublar.acabou(j) || Dublar.nova(j); }).length; },
        resumo: function () {
            var l = entradas(), p = l.filter(function (e) { return e.pronto; }).length, f = l.filter(function (e) { return !e.pronto && !e.falhou; }).length;
            return l.length ? p + (p === 1 ? " pronto" : " prontos") + " · " + f + " em preparo" : "";
        }
    };
})();
