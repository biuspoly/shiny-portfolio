// Popovers (ui.popover: "Versões" e "Detalhes" dos cards) fecham ao clicar fora deles.
// O ui.popover só fecha pelo X, pelo Esc ou clicando de novo no botão; com trigger="focus" fecharia
// também ao clicar dentro, e os botões de versão dentro do popover deixariam de funcionar.
document.addEventListener("click", function (evento) {
  document.querySelectorAll('[data-bs-toggle="popover"][aria-describedby]').forEach(function (botao) {
    var janela = document.getElementById(botao.getAttribute("aria-describedby"));
    if (botao.contains(evento.target) || (janela && janela.contains(evento.target))) return;
    var popover = window.bootstrap && bootstrap.Popover.getInstance(botao);
    if (popover) popover.hide();
  });
});
