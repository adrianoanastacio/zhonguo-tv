/* Legenda em português: avisa ao servidor no PC quais vídeos vêm aí e mostra as falas na hora certa.
 * ES5, como o resto do app. Se o PC estiver desligado, o app segue funcionando sem legenda. */
var Legenda = (function () {
    "use strict";
    var ADIANTE = 3, CONSULTA_MS = 1500, REENVIO_MS = 15000, MELHORA_MS = 4000, ESPERA_MS = 2500;
    var atual = null, proximos = null, falas = null, ultima = null;
    var consultou = 0, enviou = 0, ocupado = false, caixa = null;
    var completa = false, desde = 0, esperou = false, avisar = null, semPC = 0, avisouPC = false;

    function pedir(metodo, caminho, corpo, ok) {
        var x = new XMLHttpRequest();
        x.open(metodo, LEGENDA_PC + caminho, true);
        x.timeout = 5000;
        x.onload = function () {
            var j = null;
            try { j = x.status === 200 ? JSON.parse(x.responseText) : null; } catch (e) {}
            ok(j);
        };
        x.onerror = x.ontimeout = function () { ok(null); };
        x.send(corpo || null);
    }
    function dados(it) { return {id: it.orig || it.id, uri: it.uri, titulo: (it.desc || "").slice(0, 300)}; }
    /* Fila inteligente (só nas recomendações). O 1º seguinte a TV já pode estar carregando: não se mexe. O 2º ainda não
     * (o app só o carrega 3,5 s depois da troca): se for longo e o PC não tiver a legenda, entra no lugar dele o primeiro
     * que for curto ou já estiver pronto. O longo fica logo atrás, sendo preparado, e no máximo ADIAR_MAX vezes. */
    var LONGO_MS = 60000, ADIAR_MAX = 5, JANELA_MS = 3000, adiados = {}, puxar = null;
    function arrumar(prontos) {
        function espera(it) { return !!it && !it.live && !!it.uri && it.dur > LONGO_MS && prontos.indexOf(it.id) < 0; }
        var segundo = proximos(2), n, it;
        if (!puxar || !espera(segundo) || Date.now() - desde > JANELA_MS) { return; }
        if ((adiados[segundo.id] || 0) >= ADIAR_MAX) { return; }
        for (n = 3; n <= 8; n++) {
            it = proximos(n);
            if (!it) { return; }
            if (!espera(it)) {
                if (!puxar(n, 2)) { return; }
                adiados[segundo.id] = (adiados[segundo.id] || 0) + 1;
                Log.report("fila", segundo.id + " (" + Math.round(segundo.dur / 1000) + " s) adiado pela " + adiados[segundo.id] + "ª vez; entrou " + it.id);
                enviar();                                  // avisa o PC da ordem nova
                return;
            }
        }
    }
    /* O PC recusou (grande demais): sai da fila antes de aparecer. O que a pessoa guardou com o botão Depois fica, e o próximo
     * imediato só sai no comecinho da troca, antes de a TV carregar ele (1,5 s). */
    var remover = null, repetiu = false, REPETIR_MS = 4000;
    function tirarRecusados(ids) {
        var guardados = Depois.itens().map(function (it) { return it.id; }), tirou = false, i, prox;
        if (!remover || !ids) { return false; }
        for (i = 0; i < ids.length; i++) {
            prox = proximos(1);
            if (ids[i] === atual.id || guardados.indexOf(ids[i]) >= 0) { continue; }
            if (prox && prox.id === ids[i] && (Date.now() - desde > 1200 || !proximos(2))) { continue; }
            if (remover(ids[i])) { tirou = true; Log.report("fila", ids[i] + " tirado: grande demais para legendar"); }
        }
        return tirou;
    }
    function enviar() {
        enviou = Date.now();
        if (!atual) {                                                    // numa live ou sem vídeo: só pergunta pelos guardados
            pedir("POST", "/fila", JSON.stringify({videos: [], guardados: Depois.pendentes().map(dados)}), function (j) { if (!atual) { Depois.conferir(j && j.guardados); } });
            return;
        }
        var l = [dados(atual)], titulos = [], i, it;
        for (i = 1; i <= ADIANTE; i++) {
            it = proximos(i);
            if (it && it.uri && !it.live) { l.push(dados(it)); titulos.push(it.desc); }
        }
        if (typeof Traduz !== "undefined") { Traduz.prever(titulos); }      // títulos dos próximos já ficam prontos
        pedir("POST", "/fila", JSON.stringify({videos: l, guardados: Depois.pendentes().map(dados)}), function (j) {
            if (Depois.conferir(j && j.guardados)) { if (atual) { enviar(); } return; }
            if (j && atual && dados(atual).id === l[0].id && tirarRecusados(j.recusados)) { enviar(); return; }
            if (j && j.prontos && atual && dados(atual).id === l[0].id) { arrumar(j.prontos); }
        });
    }
    function mostrar(t) {
        if (t === ultima) { return; }
        ultima = t;
        caixa.textContent = t;
        caixa.className = t ? "show" : "";
    }
    function achar(t) {
        for (var i = 0; i < falas.length; i++) {
            if (t >= falas[i][0] && t < falas[i][1]) { return falas[i][2]; }
        }
        return "";
    }
    /* Avisos curtos. Se a legenda já estava pronta quando o vídeo abriu, não avisa nada. */
    function aviso(t) { if (avisar) { avisar(t, 2500); } }
    function receber(j) {
        if (!j) {
            semPC++;
            if (semPC === 3 && !avisouPC) { avisouPC = true; aviso("Legendas: o PC não respondeu"); }
            return;
        }
        semPC = 0; avisouPC = false;
        if (j.estado === "falhou") { completa = true; aviso("Não deu para legendar este vídeo"); return; }
        var tinha = falas && falas.length, fim = j.final !== false;     // servidor antigo não manda "final"
        if (j.falas) {
            if (j.falas.length) {
                if (tinha && fim && j.fonte === "tela") { aviso("Legenda melhorada (tela)"); }
                else if (!tinha && esperou) { aviso(j.fonte === "tela" ? "Legenda pronta (tela)" : "Legenda pronta (áudio)"); }
            } else if (fim && esperou) { aviso("Sem fala nem legenda neste vídeo"); }
            falas = j.falas; completa = fim;
        }
        if (!completa && !(falas && falas.length) && !esperou && Date.now() - desde > ESPERA_MS) {
            esperou = true; aviso("Preparando legenda…");
        }
    }
    /* Anota paradas de 3 s ou mais e manda o diário ao PC (nunca à internet). */
    var paradoT = -1, paradoDesde = 0, anotado = false;
    function mandarDiario() { try { Diag.upload(function () {}); } catch (e) {} }
    function vigiar(agora) {
        var v = document.getElementById("video") || document.querySelector("video");
        if (!v || v.paused || v.currentTime !== paradoT) {
            if (anotado) { Log.report("parada", "voltou depois de " + Math.round((agora - paradoDesde) / 1000) + " s"); mandarDiario(); }
            paradoT = v ? v.currentTime : -1; paradoDesde = agora; anotado = false;
            return;
        }
        if (!anotado && agora - paradoDesde >= 3000) {
            var b = 0, i;
            anotado = true;
            try { for (i = 0; i < v.buffered.length; i++) { if (v.buffered.start(i) <= v.currentTime + 0.2 && v.buffered.end(i) > b) { b = v.buffered.end(i); } } } catch (e) {}
            Log.report("parada", "id=" + (atual && atual.id) + " t=" + v.currentTime.toFixed(1) + " buffer=" + Math.max(0, b - v.currentTime).toFixed(1) + "s readyState=" + v.readyState + " rede=" + v.networkState);
            setTimeout(mandarDiario, 10000);
        }
    }
    function passo() {
        vigiar(Date.now());
        if (!atual) { if (Date.now() - enviou > REENVIO_MS && Depois.pendentes().length) { enviar(); } return; }
        var agora = Date.now(), id = atual.id;
        /* uma segunda vez logo depois: nesse tempo o PC já viu o tamanho dos que acabaram de entrar na lista */
        if (agora - enviou > REENVIO_MS || !repetiu && agora - desde > REPETIR_MS) { repetiu = true; enviar(); }
        if (!completa && !ocupado && agora - consultou > (falas ? MELHORA_MS : CONSULTA_MS)) {
            ocupado = true; consultou = agora;
            pedir("GET", "/legenda/" + (atual.orig || id), null, function (j) {
                ocupado = false;
                if (atual && atual.id === id) { receber(j); }
            });
        }
        if (!falas) { mostrar(""); return; }
        var s = Player.state();
        mostrar(s.id === id && s.shown ? achar(s.t) : "");
    }
    return {
        /* a legenda do vídeo atual já apareceu ou já se sabe que não vem? */
        pronta: function () { return completa || !!(falas && falas.length); },
        /* chamado pelo app.js a cada troca de vídeo; peek(n) devolve o n-ésimo seguinte */
        trocar: function (item, peek, toast, puxarFn, removerFn) {
            if (typeof LEGENDA_PC === "undefined" || !LEGENDA_PC) { return; }
            if (!caixa) { caixa = document.getElementById("legenda"); setInterval(passo, 150); setTimeout(mandarDiario, 15000); }
            falas = null; consultou = 0; completa = false; esperou = false; ocupado = false; desde = Date.now(); avisar = toast; puxar = puxarFn || null; remover = removerFn || null; repetiu = false;
            atual = item && item.uri && !item.live ? item : null;
            proximos = peek;
            mostrar("");
            if (atual) { enviar(); }
        }
    };
})();
