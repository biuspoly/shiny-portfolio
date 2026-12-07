// Gráficos do Financeiro (ECharts). O Python manda as opções em JSON; o que precisa de função
// (formatadores) vem como texto "fmt:<nome>" e é trocado aqui pela função de mesmo nome.
(function () {
  var FONTE = "'Source Sans Pro', -apple-system, 'Segoe UI', Roboto, sans-serif";

  function numero(v, casas) {
    return Number(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  }

  function compacto(v) {
    var a = Math.abs(v), s = v < 0 ? "-" : "";
    if (a >= 1e6) return s + "R$ " + numero(a / 1e6, 2) + " mi";
    if (a >= 1e3) return s + "R$ " + numero(a / 1e3, 0) + " mil";
    return s + "R$ " + numero(a, 0);
  }

  var FMT = {
    reais: function (v) { return v == null || v === "-" ? "-" : "R$ " + numero(v, 0); },
    compacto: function (v) { return v == null || v === "-" ? "-" : compacto(v); },
    eixoCompacto: function (v) {
      var a = Math.abs(v), s = v < 0 ? "-" : "";
      if (a >= 1e6) return s + numero(a / 1e6, a % 1e6 === 0 ? 0 : 1) + " mi";
      if (a >= 1e3) return s + numero(a / 1e3, 0) + " mil";
      return s + numero(a, 0);
    },
    pct: function (v) { return v == null || v === "-" ? "-" : numero(v, 1) + "%"; },
    eixoPct: function (v) { return numero(v, 0) + "%"; },
    // Cascata: o tooltip mostra o efeito da etapa (com sinal), não a altura da barra.
    cascata: function (p) {
      var d = (p && p.data) || {};
      return "<b>" + p.name + "</b><br/>" + (d.texto || "");
    },
    rotuloCascata: function (p) { return (p.data && p.data.rotulo) || ""; },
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

  window.graficoFin = function (id, opcoes) {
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
      // O ResizeObserver avisa uma vez logo de início sem mudança real: ignorar não corta a animação.
      if (el.clientWidth === largura && el.clientHeight === altura) return;
      largura = el.clientWidth; altura = el.clientHeight;
      inst.resize();
    }).observe(el);
  };
})();
