# Pedaços de tela do Jurídico, usados por mais de uma página: o selo de cada banco, o selo da situação
# no DataJud, o cadastro, a linha do tempo, os indicadores, a lista com barras e o tema das tabelas.

# Ícone do banco (o SVG do catálogo, pages/Dados/bancos.csv). Tamanhos: p (tabelas), m (títulos), g (cartões).
# Banco fora do catálogo: a primeira letra num círculo cinza, no mesmo tamanho.
selo_banco <- function(banco, tamanho = "p") {
  arquivo <- unname(ICONES_BANCOS[banco])
  classe <- paste0("banco-selo banco-selo-", tamanho)
  if (is.na(arquivo) || !nzchar(arquivo)) {
    return(span(class = paste(classe, "banco-selo-sem-icone"), title = banco, toupper(substr(banco %||% "?", 1, 1))))
  }
  tags$img(class = classe, src = paste0("img/bancos/", arquivo), alt = banco, title = banco)
}

# O selo e o nome, lado a lado (as colunas Banco das tabelas).
banco_com_selo <- function(banco, tamanho = "p") span(class = "banco-celula", selo_banco(banco, tamanho), span(banco))

# Os bancos no pickerInput, cada um com o seu selo.
opcoes_bancos <- function(bancos = BANCOS) {
  list(content = vapply(bancos, function(b) as.character(banco_com_selo(b)), character(1), USE.NAMES = FALSE))
}

# O picker de bancos de uma tela ganha os bancos de fora da coleta que a Consulta ao Vivo salvou.
atualizar_picker_bancos <- function(session, id, processos, marcados) {
  bancos <- bancos_da_base(processos)
  updatePickerInput(session, id, choices = bancos, selected = intersect(marcados, bancos),
                    choicesOpt = opcoes_bancos(bancos))
}

# A situação no DataJud como selo de estado: ok em verde, sem registro em âmbar, erro em vermelho.
selo_situacao <- function(situacao) {
  chip(situacao, switch(situacao, "ok" = "ok", "sem registro" = "aviso", "erro" = "erro", "neutro"))
}

# Ícone de ajuda ao lado de um título: o texto aparece ao passar o mouse.
ajuda <- function(texto) span(class = "ajuda", title = texto, icon("circle-info"))

cadastro_ui <- function(p) {
  if (is.null(p) || !nrow(p)) return(p(class = "text-muted", "Escolha um processo na lista."))
  item <- function(rotulo, valor) tagList(tags$dt(rotulo), tags$dd(valor))
  comunicacoes <- if (p$comunicacoes > 0) {
    sprintf("%d (%s a %s)", p$comunicacoes, data_br(p$primeira_comunicacao), data_br(p$ultima_comunicacao))
  } else "nenhuma"
  bancos <- strsplit(p$bancos %||% p$banco, ", ", fixed = TRUE)[[1]]
  tags$dl(
    class = "cadastro",
    item("Banco", span(class = "d-inline-flex flex-wrap gap-2", lapply(bancos, banco_com_selo))),
    item("Tribunal", p$tribunal),
    item("Classe", p$classe %||% "–"),
    # O órgão do DJEN primeiro: o do DataJud às vezes vem com o nome do magistrado ("GADES - FULANO").
    item("Órgão", p$orgao %||% p$orgao_julgador %||% "–"),
    item("Grau", p$grau %||% "–"),
    item("Ajuizamento", data_br(p$data_ajuizamento)),
    item("Comunicações", comunicacoes),
    item("Última", if (is.na(p$ultimo_tipo)) "–" else paste(p$ultimo_tipo, "·", p$ultimo_documento %||% "")),
    item("Último movimento", if (is.na(p$ultimo_movimento)) "–" else paste0(p$ultimo_movimento, " (", data_br(p$ultimo_movimento_em), ")")),
    item("DataJud", tagList(selo_situacao(p$situacao_datajud %||% "não consultado"),
                            if (!is.na(p$datajud_em)) span(class = "small text-muted ms-1", "consultado em", data_br(substr(p$datajud_em, 1, 10)))))
  )
}

# Movimentos (DataJud) e comunicações (DJEN) numa linha só, do mais recente para o mais antigo.
linha_do_tempo_ui <- function(movimentos, comunicacoes, limite = 60) {
  eventos <- rbind(
    data.frame(quando = movimentos$data_hora, so_dia = rep(FALSE, nrow(movimentos)), fonte = rep("DataJud", nrow(movimentos)),
               titulo = movimentos$descricao, detalhe = ifelse(is.na(movimentos$grau), "", movimentos$grau)),
    data.frame(quando = as.POSIXct(comunicacoes$data, tz = "UTC"), so_dia = rep(TRUE, nrow(comunicacoes)),
               fonte = rep("DJEN", nrow(comunicacoes)),
               titulo = paste0(comunicacoes$tipo, ifelse(is.na(comunicacoes$documento) | comunicacoes$documento == comunicacoes$tipo, "", paste(" ·", comunicacoes$documento))),
               detalhe = coalesce(comunicacoes$orgao, ""))
  )
  if (!nrow(eventos)) return(p(class = "text-muted", "Sem movimentos nem comunicações para este processo."))
  eventos <- eventos[order(eventos$quando, decreasing = TRUE), ]
  mostrados <- head(eventos, limite)
  itens <- lapply(seq_len(nrow(mostrados)), function(i) {
    e <- mostrados[i, ]
    tags$li(
      class = tolower(e$fonte),
      div(span(class = "quando", if (e$so_dia) data_br(e$quando) else data_hora_br(e$quando)), span(class = "fonte", e$fonte)),
      div(class = "titulo", e$titulo),
      if (nzchar(e$detalhe)) div(class = "detalhe", e$detalhe)
    )
  })
  tagList(
    tags$ol(class = "linha-tempo", itens),
    if (nrow(eventos) > limite) p(class = "small text-muted mt-2 mb-0", sprintf("Mostrando os %d mais recentes de %s eventos.", limite, num(nrow(eventos))))
  )
}

vazio <- function(texto) validate(need(FALSE, texto))

# Peças das telas ------------------------------------------------------------
# O desenho segue painéis conhecidos (Stripe, Linear, Plausible): cartões de borda fina, uma linha de
# filtros no alto de cada tela, indicadores com mini-tendência e listas com uma barra clara atrás da linha.

# O título da tela, com uma frase do que ela mostra.
cabecalho_tela <- function(titulo, texto) div(class = "pagina-cab", div(h1(titulo), p(texto)))

# A linha de filtros (no alto da tela, acima de tudo o que ela filtra).
linha_filtros <- function(...) div(class = "filtros-linha", ...)

# Controle segmentado: um radioButtons do Shiny, com outro CSS (.segmentado).
segmentado <- function(id, escolhas, selecionado = NULL, rotulo = NULL) {
  div(class = "segmentado", radioButtons(id, rotulo, choices = escolhas, selected = selecionado, inline = TRUE))
}

# Mini-tendência (SVG): a linha fina em cinza e o último ponto em vinho.
sparkline <- function(y, largura = 132, altura = 34) {
  if (length(y) < 2) return(NULL)
  x <- seq(0, largura, length.out = length(y))
  yy <- altura - 3 - (altura - 6) * y / max(y, 1)
  HTML(sprintf(paste0(
    '<svg class="spark" viewBox="0 0 %d %d" width="%d" height="%d" aria-hidden="true">',
    '<polyline points="%s" fill="none" stroke="#B9AEB0" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>',
    '<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s" stroke="#fff" stroke-width="2"/></svg>'),
    largura, altura, largura, altura, paste(sprintf("%.1f,%.1f", x, yy), collapse = " "),
    x[length(x)] - 4, yy[length(yy)], VINHO))
}

# Um indicador: o rótulo, o número grande, um extra opcional ao lado (mini-tendência, medidor) e o rodapé.
kpi <- function(rotulo, valor, rodape = NULL, icone = NULL, extra = NULL, aviso = FALSE) {
  div(class = paste("kpi", if (aviso) "kpi-aviso"),
      div(class = "kpi-topo", span(class = "kpi-rotulo", rotulo), if (!is.null(icone)) span(class = "kpi-icone", icon(icone))),
      div(class = "kpi-meio", div(class = "kpi-valor", valor), extra),
      div(class = "kpi-rodape", rodape))
}

# Medidor fino: a parte de um todo (ex.: parados entre os que têm DataJud).
medidor <- function(parte) div(class = "medidor", span(style = sprintf("width:%.0f%%", 100 * min(max(parte, 0), 1))))

# Selo de estado: ok (verde), aviso (âmbar), erro (vermelho) ou neutro.
chip <- function(texto, tipo = "neutro") span(class = paste("chip", paste0("chip-", tipo)), texto)

# Lista com barras (no estilo do Plausible): cada linha com uma barra clara atrás, do tamanho de `parte`.
# `colunas` são os nomes das colunas de número; `linhas` uma lista com nome (tags), parte (0 a 1) e valores.
lista_barras <- function(colunas, linhas, primeira = "") {
  div(class = "lista-barras", style = sprintf("--colunas: %d", length(colunas)),
      div(class = "lb-cab", span(primeira), lapply(colunas, span)),
      lapply(linhas, function(l) {
        tags[[l$tag %||% "div"]](
          class = paste("lb-linha", l$classe), type = if (identical(l$tag, "button")) "button", onclick = l$onclick, title = l$titulo,
          span(class = "lb-fundo", style = sprintf("width:%.1f%%", 100 * l$parte)),
          div(class = "lb-nome", l$nome),
          l$valores
        )
      }))
}

# Tabelas: cabeçalho discreto (cinza, sem fundo), linhas com borda fina e a escolhida em vinho claro.
tema_reactable_jur <- reactableTheme(
  borderColor = "#EFEAE6",
  highlightColor = "#FBF8F6",
  cellPadding = "8px 8px",
  style = list(fontSize = "0.84rem", color = "#1F1A1B"),
  headerStyle = list(color = "#8A8183", fontWeight = "600", fontSize = "0.72rem", borderBottom = "1px solid #E9E4DF"),
  rowSelectedStyle = list(backgroundColor = "#F5EAEC", boxShadow = paste0("inset 3px 0 0 ", VINHO)),
  searchInputStyle = list(width = "260px", borderRadius = "8px", borderColor = "#DCD5CF", marginBottom = "0.6rem")
)

lingua_reactable <- reactableLang(
  searchPlaceholder = "Buscar...",
  noData = "Sem dados com os filtros",
  pageInfo = "{rowStart}–{rowEnd} de {rows} linhas",
  pagePrevious = "Anterior",
  pageNext = "Próxima",
  pageNumbers = "{page} de {pages}",
  pageSizeOptions = "Mostrar {rows}"
)

# Opções dos pickers múltiplos, como nas telas do Comercial: nada marcado é "todos". size = 10: a lista
# rola dentro dela (com "auto", a das classes passava do pé da janela).
picker_multiplo <- function(nenhum = "Todos") {
  pickerOptions(container = "body", size = 10, noneSelectedText = nenhum, actionsBox = TRUE, liveSearch = TRUE,
                selectAllText = "Todos", deselectAllText = "Nenhum", noneResultsText = "Nada com {0}",
                selectedTextFormat = "count > 2", countSelectedText = "{0} escolhidos")
}

# O botão de limpar filtros, discreto, no fim da linha de filtros.
botao_limpar <- function(id) {
  actionButton(id, label = "Limpar", icon = icon("eraser"), class = "btn-limpar") |>
    tagAppendAttributes(title = "Limpar filtros")
}
