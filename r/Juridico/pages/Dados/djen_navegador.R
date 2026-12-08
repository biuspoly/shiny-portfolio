# DJEN pelo navegador (Consulta ao Vivo), com o shinyjs.
#
# A API do DJEN (comunicaapi.pje.jus.br) recusa com HTTP 403 os pedidos de fora do Brasil, e o app publicado
# roda num servidor fora do país (Posit Connect Cloud). Ela aceita chamadas de outras páginas (CORS aberto):
# feita do navegador de quem consulta, no Brasil, ela responde. O DataJud é o contrário (recusa o navegador,
# atende o servidor), então ele continua no servidor, pelo RJud.
#
# O servidor decide tudo: ao clicar em Consultar, o observeEvent chama js$buscarDjen(numero = ...); o navegador
# busca as comunicações e devolve no input `djen_navegador` só os campos que o app usa (os mesmos que o
# RJud::djen_comunicacoes() lê de cada item). Se o navegador não conseguir, o servidor tenta o DJEN sozinho.

JS_DJEN <- r"---[
shinyjs.buscarDjen = async function(params) {
  params = shinyjs.getParams(params, { numero: null });
  var digitos = String(params.numero || "");
  var URL_DJEN = "https://comunicaapi.pje.jus.br/api/v1/comunicacao";
  var ITENS = 50, MAX_PAGINAS = 10;

  function primeiro(item, chaves) {
    for (var i = 0; i < chaves.length; i++) {
      var valor = item[chaves[i]];
      if (valor !== undefined && valor !== null) return String(valor);
    }
    return null;
  }
  function campos(item) {
    return {
      id: primeiro(item, ["id"]),
      data: primeiro(item, ["data_disponibilizacao", "dataDisponibilizacao"]),
      tribunal: primeiro(item, ["siglaTribunal", "sigla_tribunal"]),
      tipo: primeiro(item, ["tipoComunicacao", "tipo_comunicacao"]),
      documento: primeiro(item, ["tipoDocumento"]),
      classe: primeiro(item, ["nomeClasse"]),
      orgao: primeiro(item, ["nomeOrgao", "nome_orgao"]),
      texto: primeiro(item, ["texto"]),  // só para reconhecer o banco; o servidor o descarta
      // As partes intimadas (um nome por linha), também só para reconhecer o banco e descartadas.
      partes: (item.destinatarios || []).map(function (d) { return d && d.nome; }).filter(Boolean).join("\n")
    };
  }

  var resultado;
  try {
    var itens = [];
    for (var pagina = 1; pagina <= MAX_PAGINAS; pagina++) {
      var controle = new AbortController();
      var limite = setTimeout(function () { controle.abort(); }, 30000);
      var url = URL_DJEN + "?numeroProcesso=" + digitos + "&pagina=" + pagina + "&itensPorPagina=" + ITENS;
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
  resultado.numero = digitos;
  resultado.vez = Date.now();  // cada consulta é um evento novo, mesmo com o mesmo número
  Shiny.setInputValue("djen_navegador", resultado, { priority: "event" });
};
]---"

# Vai no corpo da página (app.R): o shinyjs e a função buscarDjen.
djen_navegador_ui <- function() {
  tagList(shinyjs::useShinyjs(), shinyjs::extendShinyjs(text = JS_DJEN, functions = "buscarDjen"))
}

# As comunicações que o navegador devolveu, como o RJud::djen_comunicacoes() as monta. NULL quando o
# navegador não conseguiu: aí o servidor tenta.
djen_do_navegador <- function(resposta) {
  if (is.null(resposta) || !isTRUE(resposta$ok)) return(NULL)
  itens <- jsonlite::fromJSON(resposta$itens %||% "[]", simplifyDataFrame = TRUE)
  if (!NROW(itens)) return(data.frame())
  itens <- as.data.frame(itens, stringsAsFactors = FALSE)
  itens[] <- lapply(itens, as.character)
  itens
}
