# Pedaços de tela do Jurídico, usados por mais de uma página: o selo de cada banco, o selo da situação
# no DataJud, o cadastro, a linha do tempo e o tema das tabelas (no desenho das tabelas das irmãs).

# Ícone do banco (o SVG do Financeiro original). Tamanhos: p (tabelas), m (títulos), g (cartões).
# Banco fora da lista: a primeira letra num círculo cinza, no mesmo tamanho.
selo_banco <- function(banco, tamanho = "p") {
  arquivo <- unname(ICONES_BANCOS[banco])
  classe <- paste0("banco-selo banco-selo-", tamanho)
  if (is.na(arquivo)) {
    return(span(class = paste(classe, "banco-selo-sem-icone"), title = banco, toupper(substr(banco %||% "?", 1, 1))))
  }
  tags$img(class = classe, src = paste0("img/bancos/", arquivo), alt = banco, title = banco)
}

# O selo e o nome, lado a lado (as colunas Banco das tabelas).
banco_com_selo <- function(banco, tamanho = "p") span(class = "banco-celula", selo_banco(banco, tamanho), span(banco))

# Os bancos no pickerInput, cada um com o seu selo.
opcoes_bancos <- function() {
  list(content = vapply(BANCOS, function(b) as.character(banco_com_selo(b)), character(1), USE.NAMES = FALSE))
}

selo_situacao <- function(situacao) span(class = paste("selo", gsub(" ", "-", situacao)), situacao)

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
                            if (!is.na(p$datajud_em)) span(class = "small text-muted ml-1", "consultado em", data_br(substr(p$datajud_em, 1, 10)))))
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

# Tabelas: o tema neutro do Comercial (cabeçalho claro, corpo sem cor), com o vinho no cabeçalho.
tema_reactable_jur <- reactableTheme(
  borderColor = "#EFE7E1",
  highlightColor = "#FBF7F4",
  cellPadding = "6px 8px",
  style = list(fontSize = "0.84rem", fontVariantNumeric = "tabular-nums", color = "#2b2326"),
  headerStyle = list(background = CREME, color = VINHO, fontWeight = "600", borderBottom = "1px solid #D9C7B5"),
  rowSelectedStyle = list(backgroundColor = "rgba(176,141,87,.18)", boxShadow = paste0("inset 3px 0 0 ", VINHO)),
  searchInputStyle = list(width = "100%")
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

# O botão de limpar filtros, o mesmo das irmãs.
botao_limpar <- function(id) {
  actionButton(id, label = NULL, icon = icon("eraser"), status = "primary", width = "100%") %>%
    tagAppendAttributes(title = "Limpar filtros")
}
