// Marca o item do menu quando a troca de tela vem do servidor (ex.: "Atualizar ao vivo" em Processos).
(function () {
  function marcar(mensagem) {
    var botao = document.getElementById(mensagem.id);
    if (!botao) return;
    document.querySelectorAll(".sidebar .selecionado").forEach(function (el) {
      el.classList.remove("selecionado");
    });
    botao.classList.add("selecionado");
  }
  jQuery(document).one("shiny:connected", function () {
    Shiny.addCustomMessageHandler("marcarMenu", marcar);
  });
})();
