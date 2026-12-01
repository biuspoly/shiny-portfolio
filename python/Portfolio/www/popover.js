// Popovers dos cards (ui.popover: "Versões" e "Detalhes"):
// - fecham ao clicar fora deles;
// - fecham ao clicar num botão de dentro (uma versão), para não ficarem por cima do projeto aberto.
// O ui.popover só fecha pelo X, pelo Esc ou clicando de novo no botão; com trigger="focus" fecharia
// antes de o clique no botão de dentro chegar, e as versões deixariam de abrir.
document.addEventListener("click", function (evento) {
  document.querySelectorAll('[data-bs-toggle="popover"][aria-describedby]').forEach(function (botao) {
    var janela = document.getElementById(botao.getAttribute("aria-describedby"));
    if (botao.contains(evento.target)) return;
    var dentro = janela && janela.contains(evento.target);
    var clicouNumBotao = dentro && evento.target.closest(".btn");
    if (dentro && !clicouNumBotao) return;
    var popover = window.bootstrap && bootstrap.Popover.getInstance(botao);
    if (popover) popover.hide();
  });
});
