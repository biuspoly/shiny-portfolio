"""DJEN pelo navegador (Consulta ao Vivo), com o session.send_custom_message do Shiny.

Limitação do DJEN: a API de comunicações (comunicaapi.pje.jus.br) recusa com HTTP 403 os pedidos de fora
do Brasil, e o app publicado roda num servidor fora do país (Posit Connect Cloud). Ela aceita chamadas de
outras páginas (CORS aberto): feita do navegador de quem consulta, no Brasil, ela responde. O DataJud é o
contrário (recusa o navegador, atende o servidor), então ele continua no servidor (core/fontes.py).

É o equivalente, em Python, ao shinyjs::extendShinyjs() do app em R: o servidor manda a mensagem
"jur_buscar_djen" com o número; o handler abaixo busca as comunicações e devolve no input pedido só os
campos que o app usa (os mesmos que fontes.djen() lê de cada item). Se o navegador não conseguir, o
servidor tenta o DJEN sozinho, como antes.
"""

from shiny import ui

MENSAGEM = "jur_buscar_djen"

JS_DJEN = """
Shiny.addCustomMessageHandler("%(mensagem)s", async function (pedido) {
  var URL_DJEN = "https://comunicaapi.pje.jus.br/api/v1/comunicacao";
  var ITENS = 100, MAX_PAGINAS = 2;  // como fontes.djen()
  var inicio = performance.now();

  // Só os campos que fontes.comunicacoes_de_itens() lê (os destinatários e o texto servem para
  // reconhecer o banco no servidor e são descartados lá).
  function campos(item) {
    return {
      id: item.id,
      data_disponibilizacao: item.data_disponibilizacao || item.dataDisponibilizacao,
      siglaTribunal: item.siglaTribunal || item.sigla_tribunal,
      tipoComunicacao: item.tipoComunicacao || item.tipo_comunicacao,
      tipoDocumento: item.tipoDocumento,
      nomeClasse: item.nomeClasse,
      nomeOrgao: item.nomeOrgao || item.nome_orgao,
      texto: item.texto,
      destinatarios: (item.destinatarios || []).map(function (d) { return { nome: d && d.nome }; })
    };
  }

  var resultado;
  try {
    var itens = [];
    for (var pagina = 1; pagina <= MAX_PAGINAS; pagina++) {
      var controle = new AbortController();
      var limite = setTimeout(function () { controle.abort(); }, 40000);
      var url = URL_DJEN + "?numeroProcesso=" + pedido.numero + "&pagina=" + pagina + "&itensPorPagina=" + ITENS;
      var resposta;
      try {
        resposta = await fetch(url, { headers: { Accept: "application/json" }, signal: controle.signal });
      } finally {
        clearTimeout(limite);
      }
      if (!resposta.ok) {
        if (pagina === 1) throw { status: resposta.status };
        break;
      }
      var json = await resposta.json();
      var da_pagina = json.items || json.content || json.data || [];
      itens = itens.concat(da_pagina.map(campos));
      if (da_pagina.length < ITENS) break;
    }
    resultado = { ok: true, status: 200, itens: JSON.stringify(itens) };
  } catch (erro) {
    resultado = { ok: false, status: (erro && erro.status) || 0, itens: "[]" };
  }
  resultado.numero = pedido.numero;
  resultado.segundos = (performance.now() - inicio) / 1000;
  resultado.vez = Date.now();  // cada consulta é um evento novo, mesmo com o mesmo número
  Shiny.setInputValue(pedido.resposta, resultado, { priority: "event" });
});
""" % {"mensagem": MENSAGEM}


def djen_navegador_ui() -> ui.Tag:
    """Vai no cabeçalho da página (app.py): registra o handler da mensagem."""
    return ui.tags.script(JS_DJEN)
