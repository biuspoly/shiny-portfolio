# Coletas: o registro de cada consulta às fontes (a coleta do DJEN por banco e tribunal e as consultas ao
# vivo salvas na carteira), a situação da carteira no DataJud e como rodar a coleta.

pag_coletas <- function() {

  # DADOS ----------------------------------------------------------------------

  coletas_col <- reactive({
    co <- dados()$coletas
    co <- co[filtrar_em(co$fonte, input$fonte_col) & filtrar_em(co$banco, input$bancos_col) &
               filtrar_em(co$tribunal, input$tribunais_col), , drop = FALSE]
    if (isTRUE(input$erros_col)) co <- co[!is.na(co$erro), , drop = FALSE]
    co[order(co$coletado_em, decreasing = TRUE), , drop = FALSE]
  })

  observeEvent(input$limpar_col, {
    for (campo in c("fonte_col", "bancos_col", "tribunais_col")) updatePickerInput(session, campo, selected = character(0))
    updatePrettySwitch(session, "erros_col", value = FALSE)
  })

  # INDICADORES ----------------------------------------------------------------

  output$ibox_col_consultas <- renderInfoBox({
    co <- coletas_col()
    infoBox(title = "Consultas registradas", value = num(nrow(co)),
            subtitle = sprintf("%s registros trazidos", num(sum(co$registros, na.rm = TRUE))),
            icon = icon("database"), color = "secondary")
  })

  output$ibox_col_ultima <- renderInfoBox({
    co <- coletas_col()
    ultima <- if (nrow(co)) as.POSIXct(max(co$coletado_em), format = "%Y-%m-%dT%H:%M:%S") else NA
    infoBox(title = "Última consulta", value = if (is.na(ultima)) "–" else format(ultima, "%d/%m/%Y %H:%M"),
            subtitle = if (nrow(co)) sprintf("%s s somados", num(round(sum(co$segundos, na.rm = TRUE)))) else "",
            icon = icon("clock-rotate-left"), color = "warning")
  })

  output$ibox_col_erros <- renderInfoBox({
    co <- coletas_col()
    erros <- sum(!is.na(co$erro))
    infoBox(title = "Com erro", value = num(erros),
            subtitle = if (erros) "em geral o limite de pedidos (429)" else "nenhuma falha",
            icon = icon("triangle-exclamation"), color = if (erros) "danger" else "primary")
  })

  # TABELA ---------------------------------------------------------------------

  output$titulo_tabela_col <- renderUI({
    tagList(sprintf("Registro das coletas (%s)", num(nrow(coletas_col()))),
            ajuda("Cada linha é uma consulta: a coleta do DJEN (um banco num tribunal, numa janela de dias) ou uma consulta ao vivo salva na carteira."))
  })

  output$tabela_col <- renderReactable({
    co <- coletas_col()
    exibir <- data.frame(
      quando = format(as.POSIXct(co$coletado_em, format = "%Y-%m-%dT%H:%M:%S"), "%d/%m/%Y %H:%M"),
      fonte = co$fonte, banco = co$banco, tribunal = co$tribunal,
      janela = ifelse(is.na(co$janela_inicio), "–", paste(format(co$janela_inicio, "%d/%m"), "a", format(co$janela_fim, "%d/%m"))),
      registros = co$registros, processos = co$processos, segundos = co$segundos,
      erro = co$erro
    )
    reactable(
      exibir,
      theme = tema_reactable_jur, language = lingua_reactable,
      compact = TRUE, highlight = TRUE, wrap = FALSE, defaultPageSize = 15, paginationType = "simple",
      columns = list(
        quando = colDef("Quando", width = 118),
        fonte = colDef("Fonte", width = 104, align = "center",
                       cell = function(v) span(class = paste("selo", if (v == "DJEN") "djen" else "ao-vivo"), v)),
        banco = colDef("Banco", minWidth = 135, cell = function(v) banco_com_selo(v)),
        tribunal = colDef("TJ", width = 52, align = "center"),
        janela = colDef("Janela", width = 96, align = "center"),
        registros = colDef("Reg.", width = 60, align = "right"),
        processos = colDef("Proc.", width = 60, align = "right"),
        segundos = colDef("Seg.", width = 56, align = "right", format = colFormat(digits = 1, locales = "pt-BR")),
        # O erro inteiro (às vezes o JSON da resposta) fica no title; na célula, o resumo.
        # minWidth 80: com 100 a tabela passava 4px do card (numa tela de 1366px) e rolava de lado.
        erro = colDef("Erro", minWidth = 80, na = "–", cell = function(v) {
          if (is.na(v)) return("–")
          resumo <- if (grepl("429", v)) "limite de pedidos (429)" else substr(v, 1, 40)
          span(class = "erro-coleta", title = v, resumo)
        })
      )
    )
  })

  # SITUAÇÃO NO DATAJUD --------------------------------------------------------

  output$graf_col_situacao <- renderEcharts4r({
    p <- dados()$processos
    p <- p[filtrar_em(p$banco, input$bancos_col) & filtrar_em(p$tribunal, input$tribunais_col), , drop = FALSE]
    if (!nrow(p)) vazio("Nenhum processo com os filtros escolhidos.")
    cores <- c("ok" = VINHO, "sem registro" = "#C9B79C", "erro" = "#b02a37", "não consultado" = "#9A9A9A")
    situacao <- count(p, situacao_datajud, name = "n")
    situacao |>
      e_charts(situacao_datajud) |>
      e_pie(n, name = "Processos", radius = c("50%", "75%"), center = c("50%", "45%"),
            itemStyle = list(borderColor = "#fff", borderWidth = 2), label = list(formatter = "{b}\n{c}", color = "#444")) |>
      e_color(unname(cores[situacao$situacao_datajud])) |>
      e_legend(show = FALSE) |>
      e_tooltip()
  })

  # UI -------------------------------------------------------------------------

  fontes <- c("DJEN", "Consulta ao vivo")

  fluidPage(
    fluidRow(
      box(
        id = "box_col_filtro", width = 12, status = "primary", collapsible = FALSE,
        title = fluidRow(
          column(2, pickerInput("fonte_col", "Fonte", choices = fontes, multiple = TRUE, options = picker_multiplo("Todas"))),
          column(3, pickerInput("bancos_col", "Bancos", choices = BANCOS, multiple = TRUE,
                                options = picker_multiplo(), choicesOpt = opcoes_bancos())),
          column(2, pickerInput("tribunais_col", "Tribunais", choices = TRIBUNAIS, multiple = TRUE, options = picker_multiplo())),
          column(2, class = "coluna-switch", prettySwitch("erros_col", "Só com erro", status = "primary", fill = TRUE)),
          column(1, offset = 2, class = "coluna-botao", botao_limpar("limpar_col"))
        )
      ),
      infoBoxOutput("ibox_col_consultas", width = 4),
      infoBoxOutput("ibox_col_ultima", width = 4),
      infoBoxOutput("ibox_col_erros", width = 4)
    ),
    fluidRow(
      box(
        title = uiOutput("titulo_tabela_col", inline = TRUE),
        width = 8, status = "primary", collapsible = FALSE, maximizable = TRUE,
        withSpinner(reactableOutput("tabela_col"), type = 4, color = cores_iniciais[2])
      ),
      # width = NULL dentro da column(): com 12, a borda direita ficava recuada em relação aos outros cards.
      column(
        4,
        box(
          title = tagList("Situação no DataJud", ajuda("Da carteira, com os filtros de banco e tribunal: quantos processos têm cadastro no DataJud.")),
          width = NULL, status = "primary", collapsible = FALSE,
          echarts4rOutput("graf_col_situacao", height = "220px")
        ),
        box(
          title = "Como atualizar", width = NULL, status = "primary", collapsible = FALSE,
          p(class = "small", "Da raiz do repositório:"),
          tags$pre(class = "comando", "Rscript coleta/juridico/coletar_juridico.R 30 40"),
          p(class = "small mb-1", tags$code("30"), " dias de comunicações no DJEN; ", tags$code("40"),
            " processos por banco, no máximo. 3º e 4º (opcionais): um banco (razão social) e um tribunal, para ensaio."),
          p(class = "small mb-1", "A coleta é incremental:"),
          tags$ol(
            class = "small pl-3 mb-0",
            tags$li("busca no DJEN as comunicações de cada banco em cada TJ;"),
            tags$li("escolhe a carteira: os processos de antes mais os mais recentes;"),
            tags$li("consulta no DataJud só o processo novo ou com comunicação nova;"),
            tags$li("grava os parquets em python/Juridico/data e copia para r/Juridico/data.")
          )
        )
      )
    )
  )
}
