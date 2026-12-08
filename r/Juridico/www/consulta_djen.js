// Consulta ao Vivo: as comunicações do DJEN são buscadas pelo navegador de quem consulta, não pelo servidor.
// A API do DJEN (comunicaapi.pje.jus.br) recusa com HTTP 403 os pedidos de fora do Brasil, e o app publicado
// roda num servidor fora do país (Posit Connect Cloud). Ela aceita chamadas de outras páginas (CORS aberto):
// do navegador, no Brasil, ela responde. O navegador manda ao servidor só os campos que o app usa; o servidor
// busca o DataJud (que não tem a restrição) e junta as duas fontes. Se o navegador não conseguir, o servidor
// tenta o DJEN sozinho, como antes.
(function () {
  var URL_DJEN = "https://comunicaapi.pje.jus.br/api/v1/comunicacao";
  var ITENS = 50; // por página, como no RJud::djen_comunicacoes()
  var MAX_PAGINAS = 10;

  function primeiro(item, chaves) {
    for (var i = 0; i < chaves.length; i++) {
      var valor = item[chaves[i]];
      if (valor !== undefined && valor !== null) return String(valor);
    }
    return null;
  }

  // Os mesmos campos (e as mesmas alternativas de nome) que o RJud lê de cada item.
  function campos(item) {
    return {
      id: primeiro(item, ["id"]),
      data: primeiro(item, ["data_disponibilizacao", "dataDisponibilizacao"]),
      tribunal: primeiro(item, ["siglaTribunal", "sigla_tribunal"]),
      tipo: primeiro(item, ["tipoComunicacao", "tipo_comunicacao"]),
      documento: primeiro(item, ["tipoDocumento"]),
      classe: primeiro(item, ["nomeClasse"]),
      orgao: primeiro(item, ["nomeOrgao", "nome_orgao"]),
      // Só para reconhecer o banco no servidor; lá ele é descartado logo, como na consulta pelo RJud.
      texto: primeiro(item, ["texto"])
    };
  }

  async function buscar(digitos) {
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
        if (pagina === 1) return { ok: false, status: resposta.status, itens: "[]" };
        break;
      }
      var json = await resposta.json();
      var da_pagina = json.items || json.content || json.data || [];
      itens = itens.concat(da_pagina.map(campos));
      if (da_pagina.length < ITENS) break;
    }
    return { ok: true, status: 200, itens: JSON.stringify(itens) };
  }

  document.addEventListener("click", async function (evento) {
    var botao = evento.target.closest("#consultar");
    if (!botao || botao.disabled) return;
    var caixa = document.getElementById("cnj");
    var digitado = caixa ? caixa.value : "";
    var digitos = digitado.replace(/\D/g, "");
    var resultado = { ok: false, status: 0, itens: "[]" };
    if (digitos.length === 20) {
      var rotulo = botao.innerHTML;
      botao.disabled = true;
      botao.innerHTML = rotulo.replace("Consultar", "Consultando...");
      try {
        resultado = await buscar(digitos);
      } catch (erro) {
        resultado = { ok: false, status: 0, itens: "[]", erro: String(erro) };
      } finally {
        botao.disabled = false;
        botao.innerHTML = rotulo;
      }
    }
    resultado.numero = digitado;
    resultado.vez = Date.now(); // cada clique é um evento novo, mesmo com o mesmo número
    Shiny.setInputValue("djen_navegador", resultado, { priority: "event" });
  });
})();
