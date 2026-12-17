/* Botão "Depois": o vídeo sai da frente, o PC continua preparando a legenda e ele volta para "Para você" quando ficar pronta.
 * O guardado só sai desta lista quando foi assistido (80%) ou quando a pessoa o tira na tela Fila: passar por ele ou ele não abrir
 * não apaga nada. A lista fica gravada na TV. ES5, como o resto do app.
 * Cada guardado: {it, t: onde parou, em: quando, estado: "" | "pronta" | "falhou", voltou: já apareceu de novo}. */
var Depois = (function () {
    "use strict";
    var CHAVE = "legenda.depois.v1", MAX = 20, TOTAL = 40, LOGO = 2, MAIS_TARDE = 5;
    var lista = null, fila = null, avisar = null, mudou = null;

    function carregar() {
        if (lista) { return; }
        lista = [];
        try {
            var l = JSON.parse(localStorage.getItem(CHAVE) || "[]"), i, g;
            for (i = 0; i < l.length; i++) {
                g = l[i];
                if (g && g.it && g.it.id && g.it.uri) { lista.push({it: g.it, t: g.t || 0, em: g.em || Date.now(), estado: g.estado || "", voltou: !!g.voltou}); }
            }
        } catch (e) {}
    }
    function salvar() {
        try { localStorage.setItem(CHAVE, JSON.stringify(lista)); } catch (e) { Log.report("depois", "não coube na memória: " + e.name); }
        if (mudou) { mudou(); }
    }
    function achar(id) {
        carregar();
        for (var i = 0; i < lista.length; i++) { if (lista[i].it.id === id) { return i; } }
        return -1;
    }
    function naFila(f, id) {
        for (var n = 0, it; (it = f.peek(n)); n++) { if (it.id === id) { return true; } }      // 0 = o que está passando
        return false;
    }
    function aguardando() { carregar(); return lista.filter(function (g) { return !g.voltou; }); }
    function tirar(id) {
        var i = achar(id);
        if (i < 0) { return false; }
        lista.splice(i, 1);
        salvar();
        return true;
    }
    return {
        /* pegarFila: devolve a fila de "Para você"; aviso(titulo, texto): o aviso grande do alto; aoMudar(): a lista mudou */
        ligar: function (pegarFila, aviso, aoMudar) { fila = pegarFila; avisar = aviso; mudou = aoMudar || null; },
        cheia: function () { return aguardando().length >= MAX; },
        /* tira o vídeo atual da fila. t = onde parou; pronta = a legenda já está pronta */
        guardar: function (it, t, pronta) {
            var f = fila(), i = achar(it.id);
            f.tirar();
            if (i >= 0) { lista.splice(i, 1); }
            lista.push({it: it, t: t, em: Date.now(), estado: pronta ? "pronta" : "", voltou: false});
            for (i = 0; lista.length > TOTAL && i < lista.length; i++) { if (lista[i].voltou) { lista.splice(i--, 1); } }
            if (pronta) { f.inserir(it, MAIS_TARDE + 1); }
            salvar();
            Log.report("depois", "guardado " + it.id + " em " + t.toFixed(1) + " s" + (pronta ? ", legenda já pronta" : "") + "; na lista " + lista.length);
        },
        itens: function () { carregar(); return lista.map(function (g) { return g.it; }); },
        lista: function () { carregar(); return lista.slice(); },
        /* os que o PC ainda precisa preparar */
        pendentes: function () { carregar(); return lista.filter(function (g) { return !g.estado; }).map(function (g) { return g.it; }); },
        /* estados: {id: "pronta" | "falhou"} vindos do PC, ou null se ele não respondeu. Avisa na hora, em qualquer aba; devolve true se
         * a fila de "Para você" mudou. */
        conferir: function (estados) {
            carregar();
            var f = fila && fila(), n = LOGO, entrou = false, novo = false, i, g, e;
            for (i = 0; i < lista.length; i++) {
                g = lista[i]; e = estados && estados[g.it.id];
                if (e && !g.estado) {
                    g.estado = e; novo = true;
                    Log.report("depois", g.it.id + " " + e + " depois de " + Math.round((Date.now() - g.em) / 1000) + " s");
                    if (avisar) { avisar(e === "pronta" ? "Legenda pronta" : "Vídeo guardado: não teve legenda", g.it); }
                }
                if (!g.estado || g.voltou || !f || !f.current() || naFila(f, g.it.id)) { continue; }
                f.inserir(g.it, n++);
                entrou = true;
                Log.report("depois", "voltou para a fila " + g.it.id);
            }
            if (novo) { salvar(); }
            return entrou;
        },
        /* um guardado vai aparecer em "Para você": diz de onde continuar. Ele fica na lista até ser assistido. */
        retomar: function (id) {
            var i = achar(id), g = lista[i];
            if (!g || g.voltou) { return 0; }
            g.voltou = true;
            salvar();
            return g.t || 0;
        },
        onde: function (id) { var i = achar(id); return i < 0 ? 0 : lista[i].t || 0; },
        assistido: function (id) { if (tirar(id)) { Log.report("depois", "assistido " + id); } },
        tirar: tirar
    };
})();
