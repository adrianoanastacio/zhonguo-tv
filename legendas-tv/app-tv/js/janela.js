/* Janela de escolha no meio da tela (orçamento da dublagem, opções de um item da Fila) e o aviso grande do canto. ES5. */
var Janela = (function () {
    "use strict";
    var cur = null, foco = 0;
    var $ = function (id) { return document.getElementById(id); };

    function div(cls, txt, pai) {
        var d = document.createElement("div");
        d.className = cls;
        if (txt) { d.textContent = txt; }
        pai.appendChild(d);
        return d;
    }
    function pintar() {
        var el = $("janela"), cx, bs, i;
        el.innerHTML = "";
        if (!cur) { el.className = ""; return; }
        cx = div("cx", "", el);
        div("jt", cur.titulo, cx);
        if (cur.sub) { div("js", cur.sub, cx); }
        for (i = 0; i < cur.linhas.length; i++) { div("jl" + (cur.linhas[i].forte ? " forte" : ""), cur.linhas[i].t || cur.linhas[i], cx); }
        bs = div("jb", "", cx);
        for (i = 0; i < cur.botoes.length; i++) { div("b" + (i === foco ? " on" : ""), cur.botoes[i].nome, bs); }
        el.className = "show";
    }
    return {
        /* o = {titulo, sub, linhas: [texto ou {t, forte}], botoes: [{nome, fn}]}. Devolve um número: atualizar(n, o) só vale se a janela
         * ainda é a mesma. O botão com foco é o primeiro, ou o.foco. */
        abrir: function (o) { o.n = (Janela.n = (Janela.n || 0) + 1); cur = o; foco = o.foco || 0; pintar(); return o.n; },
        atualizar: function (n, o) { if (!cur || cur.n !== n) { return false; } o.n = n; cur = o; foco = o.foco || 0; pintar(); return true; },
        aberta: function () { return !!cur; },
        fechar: function () { cur = null; pintar(); },
        tecla: function (esq, dir, ok) {
            var b = cur.botoes;
            if (esq && foco > 0) { foco--; pintar(); }
            else if (dir && foco < b.length - 1) { foco++; pintar(); }
            else if (ok && b[foco]) { var fn = b[foco].fn; cur = null; pintar(); if (fn) { fn(); } }
        },
        estado: function () { return cur ? {titulo: cur.titulo, linhas: cur.linhas.map(function (l) { return l.t || l; }), botoes: cur.botoes.map(function (b) { return b.nome; }), foco: foco} : null; }
    };
})();

/* Avisos que não se perdem: um de cada vez, 7 segundos, num lugar próprio (as mensagens rápidas do app não os apagam). */
var Aviso = (function () {
    "use strict";
    var fila = [], mostrando = false, MS = 7000;
    function proximo() {
        var el = document.getElementById("aviso"), a = fila.shift();
        if (!a) { mostrando = false; return; }
        mostrando = true;
        el.innerHTML = "<div class=\"at\"></div><div class=\"ax\"></div><div class=\"ah\">Está na Fila</div>";
        el.childNodes[0].textContent = a.titulo;
        el.childNodes[1].textContent = a.texto;
        el.className = "show";
        setTimeout(function () { el.className = ""; setTimeout(proximo, 500); }, MS);
    }
    return {
        mostrar: function (titulo, it) {
            fila.push({titulo: titulo, texto: it && it.desc ? Traduz.ja(it.desc).slice(0, 90) : ""});
            Log.report("aviso", titulo + " " + (it ? it.orig || it.id : ""));
            if (!mostrando) { proximo(); }
        }
    };
})();
