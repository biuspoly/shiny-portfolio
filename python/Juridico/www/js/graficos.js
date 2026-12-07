// Gráficos do Jurídico (ECharts). O Python manda as opções em JSON; o que precisa de função
// (formatadores) vem como texto "fmt:<nome>" e é trocado aqui pela função de mesmo nome.
(function () {
  var FONTE = "'Source Sans Pro', -apple-system, 'Segoe UI', Roboto, sans-serif";

  function numero(v, casas) {
    return Number(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  }

  var FMT = {
    inteiro: function (v) { return v == null || v === "-" ? "-" : numero(v, 0); },
    pct: function (v) { return v == null || v === "-" ? "-" : numero(v, 1) + "%"; },
    // Mapa de calor banco x tribunal: [coluna, linha, valor].
    celula: function (p) { return p.value && p.value[2] ? numero(p.value[2], 0) : ""; },
    dicaCelula: function (p) {
      return "<b>" + p.data.banco + " · " + p.data.tribunal + "</b><br/>" + numero(p.value[2], 0) + " processos";
    },
  };

  function trocar(o) {
    if (Array.isArray(o)) { o.forEach(trocar); return; }
    if (!o || typeof o !== "object") return;
    Object.keys(o).forEach(function (k) {
      var v = o[k];
      if (typeof v === "string" && v.indexOf("fmt:") === 0 && FMT[v.slice(4)]) o[k] = FMT[v.slice(4)];
      else trocar(v);
    });
  }

  window.graficoJur = function (id, opcoes) {
    var el = document.getElementById(id);
    if (!el || typeof echarts === "undefined") return;
    trocar(opcoes);
    opcoes.textStyle = Object.assign({ fontFamily: FONTE }, opcoes.textStyle || {});
    var inst = null, largura = 0, altura = 0;
    function iniciar() {
      // Num nav_panel escondido o elemento nasce com largura 0: só desenha quando aparecer.
      if (inst || el.clientWidth === 0) return;
      inst = echarts.init(el);
      inst.setOption(opcoes);
      largura = el.clientWidth; altura = el.clientHeight;
    }
    iniciar();
    new ResizeObserver(function () {
      if (!inst) { iniciar(); return; }
      if (el.clientWidth === largura && el.clientHeight === altura) return;
      largura = el.clientWidth; altura = el.clientHeight;
      inst.resize();
    }).observe(el);
  };
})();
