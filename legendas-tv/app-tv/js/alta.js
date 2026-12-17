/* Aba "Em alta": os ~50 assuntos mais falados do Douyin agora. Cada cartão traz uma explicação escrita pela IA do PC a partir do
 * título e das descrições dos vídeos daquele assunto; OK abre os vídeos. Nada disso pede conta. ES5. */
var Alta = (function () {
    "use strict";
    var ENTRE_MS = 700, PAUSA_MS = 60000;
    var textos = {}, paginas = {}, quer = [], ocupado = false, pausaAte = 0, pintar = null;

    function pc(corpo, ok) {
        if (typeof LEGENDA_PC === "undefined" || !LEGENDA_PC) { ok(null); return; }
        var x = new XMLHttpRequest(), feito = false;
        function fim(j) { if (!feito) { feito = true; ok(j); } }
        x.open("POST", LEGENDA_PC + "/assuntos", true);
        x.timeout = 40000;
        x.onload = function () { var j = null; try { j = x.status === 200 ? JSON.parse(x.responseText) : null; } catch (e) {} fim(j); };
        x.onerror = x.ontimeout = function () { fim(null); };
        x.send(JSON.stringify(corpo));
    }
    function pedir(it, cursor) {
        return Bridge.get("/aweme/v1/web/hot/search/video/list/", {hotword: it.assunto, sentence_id: it.sid, offset: String(cursor), count: "10"}).then(function (j) {
            var cru = j.aweme_list || [], l = [], i, v;
            for (i = 0; i < cru.length; i++) { v = Feed.fromAweme(cru[i]); if (v) { l.push(v); } }
            return {list: l, more: !!j.has_more && !!cru.length && j.cursor > cursor, cursor: j.cursor || 0, status: j.status_code,
                    descs: cru.map(function (a) { return String(a && a.desc || "").replace(/\s+/g, " ").slice(0, 400); }).filter(function (d) { return d; })};
        });
    }
    function primeira(it) {
        if (!paginas[it.sid]) {
            paginas[it.sid] = pedir(it, 0);
            paginas[it.sid].then(null, function () { delete paginas[it.sid]; });
        }
        return paginas[it.sid];
    }
    function mostrar(it, t) { textos[it.sid] = t; if (pintar) { pintar(it); } }
    function andar() {
        if (ocupado || !quer.length) { return; }
        var it = quer.shift();
        if (textos[it.sid]) { andar(); return; }
        if (Date.now() < pausaAte) { quer = []; return; }
        ocupado = true;
        function livre() { ocupado = false; setTimeout(andar, ENTRE_MS); }
        primeira(it).then(function (p) {
            if (!p.descs.length) { mostrar(it, "Sem explicação para este assunto."); livre(); return; }
            pc({id: it.sid, titulo: it.assunto, descricoes: p.descs}, function (j) {
                if (j && j.texto) { mostrar(it, j.texto); }
                else {
                    pausaAte = Date.now() + PAUSA_MS;
                    Log.report("alta", j ? "a IA não respondeu" : "o PC não respondeu");
                    if (pintar) { pintar(it, j ? "Explicação indisponível agora." : "Ligue as legendas no PC para ver a explicação."); }
                }
                livre();
            });
        }).then(null, function (e) { Log.report("alta", "assunto " + it.sid + ": " + e.message); livre(); });
    }
    return {
        lista: function () {
            return Bridge.get("/aweme/v1/web/hot/search/list/", {detail_list: "1", source: "6", main_billboard_count: "5"}).then(function (j) {
                var l = j.data && j.data.word_list || [], out = [], ids = [], i, w, u;
                for (i = 0; i < l.length; i++) {
                    w = l[i];
                    if (!w || !w.word || !w.sentence_id || !w.position) { continue; }            // sem posição: fixado pelo Douyin, não é dos mais falados
                    u = w.word_cover && w.word_cover.url_list || [];
                    ids.push(String(w.sentence_id));
                    out.push({id: "alta" + w.sentence_id, sid: String(w.sentence_id), assunto: w.word, desc: w.word, card: u[0] || "", pos: w.position, calor: w.hot_value || 0, dur: 0});
                }
                if (!out.length) { throw new Error("lista vazia"); }
                /* as que o PC já explicou hoje chegam de uma vez */
                pc({ids: ids}, function (r) {
                    var t = r && r.textos || {};
                    for (var k = 0; k < out.length; k++) { if (t[out[k].sid]) { mostrar(out[k], t[out[k].sid]); } }
                });
                return {list: out, more: false, status: j.status_code};
            });
        },
        pagina: function (it, page) {
            return (page.n === 1 ? primeira(it) : pedir(it, page.cursor)).then(function (p) {
                page.cursor = p.cursor;
                return {list: p.list, more: p.more, status: p.status};
            });
        },
        texto: function (it) { return textos[it.sid] || ""; },
        /* os cartões na tela: só estes são explicados, um de cada vez */
        perto: function (itens) { quer = itens.filter(function (it) { return !textos[it.sid]; }); andar(); },
        aoPintar: function (f) { pintar = f; }
    };
})();
