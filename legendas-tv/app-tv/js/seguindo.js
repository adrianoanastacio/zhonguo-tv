/* "Seguindo" sem conta: a lista de criadores fica na TV, com uma cópia no PC. O Douyin entrega sem login os ~20 vídeos mais
 * recentes de cada um; aqui eles viram uma fila só. Com conta conectada vale o "Seguindo" do próprio Douyin. ES5. */
var Seguindo = (function () {
    "use strict";
    var CHAVE = "legenda.seguindo.v1", VEZ = "legenda.seguindo.vez", MAX = 100;
    var POR_VEZ = 3, DE_CADA = 5, VALE_MS = 20 * 60000;
    var lista = null, guardados = {}, mudou = false;

    function ler(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } }
    function limpar(l) {
        var out = [], ja = {}, i, x;
        for (i = 0; l && i < l.length && out.length < MAX; i++) {
            x = l[i];
            if (!x || typeof x.secUid !== "string" || !x.secUid || ja[x.secUid]) { continue; }
            ja[x.secUid] = true;
            out.push({secUid: x.secUid, nome: String(x.nome || ""), avatar: String(x.avatar || "")});
        }
        return out;
    }
    function carregar() { if (!lista) { lista = limpar(ler(CHAVE)); } return lista; }
    function pc(metodo, corpo, ok) {
        if (typeof LEGENDA_PC === "undefined" || !LEGENDA_PC) { return; }
        var x = new XMLHttpRequest();
        x.open(metodo, LEGENDA_PC + "/seguindo", true);
        x.timeout = 5000;
        x.onload = function () { var j = null; try { j = x.status === 200 ? JSON.parse(x.responseText) : null; } catch (e) {} if (j && ok) { ok(j); } };
        x.send(corpo || null);
    }
    function copiar() { pc("POST", JSON.stringify({lista: lista})); }
    function salvar() {
        try { localStorage.setItem(CHAVE, JSON.stringify(lista)); } catch (e) {}
        mudou = true;
        copiar();
    }
    function onde(id) { carregar(); for (var i = 0; i < lista.length; i++) { if (lista[i].secUid === id) { return i; } } return -1; }

    return {
        /* Ao abrir: TV sem lista nenhuma (app reinstalado) recupera a do PC; com lista, atualiza a cópia. */
        iniciar: function () {
            if (ler(CHAVE)) { carregar(); copiar(); return; }
            pc("GET", null, function (j) {
                if (ler(CHAVE) || !j.lista || !j.lista.length) { return; }
                lista = limpar(j.lista);
                salvar();
                Log.report("seguindo", "lista recuperada do PC: " + lista.length);
            });
        },
        tem: function (id) { return !!id && onde(id) >= 0; },
        quantos: function () { return carregar().length; },
        /* devolve "seguindo", "deixou" ou "cheia" */
        alternar: function (it) {
            var i = onde(it.secUid);
            if (i >= 0) { lista.splice(i, 1); salvar(); return "deixou"; }
            if (lista.length >= MAX) { return "cheia"; }
            lista.unshift({secUid: it.secUid, nome: it.author || "", avatar: it.avatar || ""});
            salvar();
            return "seguindo";
        },
        /* a lista mudou desde a última vez que a aba foi montada? */
        mudou: function () { var m = mudou; mudou = false; return m; },
        /* Uma página da aba. pedir(secUid) → Promise dos vídeos; visto(id) → já passou na TV.
         * Poucos criadores por vez, começando de onde a última visita parou; de cada um, os mais novos ainda não vistos. Quando
         * todos já foram visitados, novas voltas trazem os seguintes. */
        pagina: function (page, pedir, visto) {
            var s = page.seg, agora = Date.now(), vez, erros = [];
            if (!s) {
                vez = Number(ler(VEZ)) || 0;
                carregar();
                if (vez >= lista.length) { vez = 0; }
                s = page.seg = {fila: lista.slice(vez).concat(lista.slice(0, vez)), sobra: {}, n: 0, vez: vez};
            }
            function um(c) {
                var g = guardados[c.secUid];
                if (s.sobra[c.secUid]) { return Promise.resolve(); }
                var p = g && agora - g.em < VALE_MS ? Promise.resolve(g.l) : pedir(c.secUid).then(function (l) { guardados[c.secUid] = {em: agora, l: l}; return l; });
                return p.then(function (l) {
                    s.sobra[c.secUid] = l.filter(function (a) { return !visto(a.id); })
                        .sort(function (a, b) { return b.time - a.time; });
                }, function (e) { erros.push(e); });
            }
            var lote = s.fila.splice(0, POR_VEZ);
            return Promise.all(lote.map(um)).then(function () {
                if (lote.length && erros.length === lote.length) { s.fila = lote.concat(s.fila); throw erros[0]; }
                if (erros.length) { Log.report("seguindo", erros.length + " criador(es) não responderam: " + erros[0].message); }
                var out = [], volta = [];
                lote.forEach(function (c) {
                    var l = s.sobra[c.secUid];
                    if (!l) { return; }
                    out = out.concat(l.splice(0, DE_CADA));
                    if (l.length) { volta.push(c); }
                });
                out.sort(function (a, b) { return b.time - a.time; });
                s.fila = s.fila.concat(volta);
                s.n += lote.length;
                if (lista.length) { try { localStorage.setItem(VEZ, String((s.vez + s.n) % lista.length)); } catch (e) {} }
                return {list: out, more: s.fila.length > 0, status: 0};
            });
        }
    };
})();
