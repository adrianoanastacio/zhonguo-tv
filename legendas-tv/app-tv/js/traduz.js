/* Tradução de títulos e comentários pelo PC (POST /textos). Mostra o original na hora e troca quando a tradução chega.
 * Sem o PC, fica o original. ES5, como o resto do app. */
var Traduz = (function () {
    "use strict";
    var CHINES = /[\u4e00-\u9fff]/, LOTE = 30, MAX_MEM = 1500;
    var mem = {}, nMem = 0, espera = [], pedidos = {}, timer = 0, pausaAte = 0;

    function limpo(t) { return String(t || "").replace(/\s+/g, " ").trim().slice(0, 600); }
    function guardar(t, pt) {
        if (nMem > MAX_MEM) { mem = {}; nMem = 0; }
        if (!mem.hasOwnProperty(t)) { nMem++; }
        mem[t] = pt;
    }
    function precisa(t) { return CHINES.test(t) && !mem.hasOwnProperty(t) && typeof LEGENDA_PC !== "undefined" && !!LEGENDA_PC; }
    function pedir(t, cb) {
        if (pedidos[t]) { if (cb) { pedidos[t].push(cb); } return; }
        if (Date.now() < pausaAte) { return; }
        pedidos[t] = cb ? [cb] : [];
        espera.push(t);
        if (!timer) { timer = setTimeout(enviar, 80); }
    }
    function enviar() {
        timer = 0;
        var lote = espera.splice(0, LOTE);
        if (!lote.length) { return; }
        if (espera.length) { timer = setTimeout(enviar, 80); }
        var x = new XMLHttpRequest(), feito = false;
        function fim(pt) {
            if (feito) { return; }
            feito = true;
            if (!pt) { pausaAte = Date.now() + 10000; }           // PC desligado: não insiste a cada texto
            for (var i = 0; i < lote.length; i++) {
                var cbs = pedidos[lote[i]] || [], r = pt && pt[i];
                delete pedidos[lote[i]];
                if (r) { guardar(lote[i], r); for (var k = 0; k < cbs.length; k++) { cbs[k](r); } }
            }
        }
        x.open("POST", LEGENDA_PC + "/textos", true);
        x.timeout = 45000;
        x.onload = function () { var j = null; try { j = x.status === 200 ? JSON.parse(x.responseText) : null; } catch (e) {} fim(j && j.pt); };
        x.onerror = x.ontimeout = function () { fim(null); };
        x.send(JSON.stringify({textos: lote}));
    }
    return {
        /* põe o texto em el; antes/depois são partes que não se traduzem */
        em: function (el, texto, antes, depois, pronto) {
            var t = limpo(texto);
            antes = antes || ""; depois = depois || "";
            el.__texto = t;                                         // o mesmo elemento pode ser reaproveitado por outro vídeo
            el.textContent = antes + (mem.hasOwnProperty(t) ? mem[t] : texto || "") + depois;
            if (precisa(t)) {
                pedir(t, function (pt) {
                    if (el.__texto !== t) { return; }
                    el.textContent = antes + pt + depois;
                    if (pronto) { pronto(); }
                });
            }
        },
        /* o que já estiver traduzido; senão devolve o original e pede para a próxima vez */
        ja: function (texto) { var t = limpo(texto); if (mem.hasOwnProperty(t)) { return mem[t]; } if (precisa(t)) { pedir(t); } return texto; },
        prever: function (textos) { for (var i = 0; i < textos.length; i++) { var t = limpo(textos[i]); if (precisa(t)) { pedir(t); } } }
    };
})();

/* Mensagens técnicas que o app usa por dentro em chinês: aqui só para mostrar. */
function ptErro(m) {
    "use strict";
    m = String(m || "");
    var T = [[/没有更多了/, "não há mais vídeos"], [/这里是空的/, "lista vazia"], [/(\d+) 秒无响应/, "sem resposta em $1 s"], [/超时/, "tempo esgotado"], [/连接失败|连不上/, "falha de conexão"],
             [/空正文/, "resposta vazia"], [/不是 JSON/, "resposta inválida"], [/脚本加载失败|镜像都加载不了|框没加载上|框不可访问/, "a página do Douyin não carregou"],
             [/签名桥重建了/, "conexão reiniciada"], [/还没有 ticket guard/, "a conta ainda não está pronta para isso"], [/三分钟内传过/, "já enviado há pouco"], [/刚传过/, "já enviado agora"], [/诊断日志关着/, "diário desligado"], [/日志里还没什么东西/, "ainda não há o que enviar"], [/正在上传上一份/, "ainda enviando o anterior"]];
    for (var i = 0; i < T.length; i++) { var r = T[i][0].exec(m); if (r) { return T[i][1].replace("$1", r[1] || ""); } }
    return /[\u4e00-\u9fff]/.test(m) ? "erro do Douyin" : m;
}
