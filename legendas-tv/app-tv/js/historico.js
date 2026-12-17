/* Histórico sem conta: os últimos vídeos vistos, guardados na TV com uma cópia no PC. A lista do que "não deve repetir" (só os
 * números dos vídeos) é a do feed.js; aqui ela também é copiada e, se o app for reinstalado, volta. ES5. */
var Historico = (function () {
    "use strict";
    var CHAVE = "legenda.historico.v1", MAX = 150, GRAVAR_MS = 4000;
    var lista = null, novos = [], timer = 0;

    function bom(x) { return x && x.it && x.it.id && x.it.uri; }
    function carregar() {
        if (lista) { return lista; }
        lista = [];
        try { lista = (JSON.parse(localStorage.getItem(CHAVE) || "[]") || []).filter(bom).slice(0, MAX); } catch (e) { lista = []; }
        return lista;
    }
    function gravar() { try { localStorage.setItem(CHAVE, JSON.stringify(lista)); } catch (e) { Log.report("historico", "não coube: " + e.name); } }
    function pc(metodo, corpo, ok) {
        if (typeof LEGENDA_PC === "undefined" || !LEGENDA_PC) { return; }
        var x = new XMLHttpRequest();
        x.open(metodo, LEGENDA_PC + "/historico", true);
        x.timeout = 8000;
        x.onload = function () { var j = null; try { j = x.status === 200 ? JSON.parse(x.responseText) : null; } catch (e) {} if (j && ok) { ok(j); } };
        x.send(corpo ? JSON.stringify(corpo) : null);
    }
    function juntar(outra) {
        var ja = {}, i;
        lista = carregar().concat((outra || []).filter(bom)).sort(function (a, b) { return b.em - a.em; }).filter(function (x) {
            if (ja[x.it.id]) { return false; }
            ja[x.it.id] = true;
            return true;
        }).slice(0, MAX);
    }
    function despachar() {
        clearTimeout(timer);
        timer = 0;
        gravar();
        pc("POST", {itens: novos, vistos: Feed.vistos(novos.map(function (x) { return x.it; }))});
        novos = [];
    }
    return {
        /* Ao abrir: TV sem nada visto (reinstalada) recupera do PC; senão, atualiza a cópia. */
        iniciar: function () {
            carregar();
            if (lista.length || Feed.vistos().ids.length) { pc("POST", {itens: lista, vistos: Feed.vistos()}); return; }
            pc("GET", null, function (j) {
                Feed.lembrar(j.vistos || {});
                juntar(j.itens);
                gravar();
                Log.report("historico", "recuperado do PC: " + lista.length + " vídeos");
            });
        },
        registrar: function (it) {
            var c = {}, k, x;
            for (k in it) { if (it.hasOwnProperty(k) && k !== "url") { c[k] = it[k]; } }       // o endereço do vídeo é refeito na hora
            c.desc = String(it.desc || "").slice(0, 300);
            x = {em: Date.now(), it: c};
            juntar([]);
            lista = [x].concat(lista.filter(function (y) { return y.it.id !== it.id; })).slice(0, MAX);
            novos.push(x);
            if (!timer) { timer = setTimeout(despachar, GRAVAR_MS); }                          // passando rápido: grava uma vez só
        },
        guardar: function () { if (timer) { despachar(); } },
        itens: function () { return carregar().map(function (x) { return x.it; }); },
        quantos: function () { return carregar().length; },
        /* Apaga a lista, na TV e no PC. O bloqueio de repetidos continua. */
        limpar: function () { lista = []; novos = []; clearTimeout(timer); timer = 0; gravar(); pc("POST", {limpar: true}); }
    };
})();
