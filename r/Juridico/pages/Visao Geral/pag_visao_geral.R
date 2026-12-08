# Visão Geral: a carteira de relance, enxuta. Três indicadores, um cartão por banco (clicar filtra o
# banco) e dois gráficos: as comunicações por dia e o cruzamento banco × tribunal. A agenda de prazos
# fica na tela Processos.

pag_visao_geral <- function() {

  # DADOS ----------------------------------------------------------------------
  # Só para montar os filtros: o resto lê dados() dentro dos render, e a página não se refaz sozinha.

  d0 <- isolate(dados())
  datas0 <- d0$comunicacoes$data[!is.na(d0$comunicacoes$data)]
  classes0 <- sort(unique(na.omit(d0$processos$classe)))

  # A base sem o filtro de banco (os cartões dos bancos mostram todos, com os outros filtros).
  base_vg <- reactive({
    p <- dados()$processos
    p[filtrar_em(p$tribunal, input$tribunais_vg) & filtrar_em(p$classe, input$classes_vg), , drop = FALSE]
  })
  com_base_vg <- reactive({
    com <- dados()$comunicacoes
    com <- com[com$numero %in% base_vg()$numero, , drop = FALSE]
    periodo <- input$periodo_vg
    if (length(periodo) == 2 && !anyNA(periodo)) com <- com[com$data >= periodo[1] & com$data <= periodo[2], , drop = FALSE]
    com
  })

  processos_vg <- reactive({
    p <- base_vg()
    p[filtrar_em(p$banco, input$bancos_vg), , drop = FALSE]
  })
  comunicacoes_vg <- reactive({
    com <- com_base_vg()
    com[filtrar_em(com$banco, input$bancos_vg) & com$numero %in% processos_vg()$numero, , drop = FALSE]
  })
  parados_vg <- reactive({
    p <- processos_vg()
    p[eh_parado(p, dados()$referencia), , drop = FALSE]
  })

  observeEvent(input$limpar_vg, {
    for (campo in c("bancos_vg", "tribunais_vg", "classes_vg")) updatePickerInput(session, campo, selected = character(0))
    datas <- dados()$comunicacoes$data[!is.na(dados()$comunicacoes$data)]
    if (length(datas)) updateDateRangeInput(session, "periodo_vg", start = min(datas), end = max(datas))
  })

  # Depois de salvar na carteira (Consulta ao Vivo): as classes e o período acompanham os dados novos.
  observeEvent(dados(), {
    d <- dados()
    classes <- sort(unique(na.omit(d$processos$classe)))
    updatePickerInput(session, "classes_vg", choices = classes, selected = intersect(input$classes_vg, classes))
    datas <- d$comunicacoes$data[!is.na(d$comunicacoes$data)]
    if (length(datas)) updateDateRangeInput(session, "periodo_vg", min = min(datas), max = max(datas))
  }, ignoreInit = TRUE)

  # Clicar no cartão de um banco filtra o banco; clicar de novo volta para todos.
  observeEvent(input$banco_card_vg, {
    banco <- input$banco_card_vg
    novo <- if (identical(input$bancos_vg, banco)) character(0) else banco
    updatePickerInput(session, "bancos_vg", selected = novo)
  })

  # CARTÕES DOS BANCOS ---------------------------------------------------------

  output$bancos_vg_ui <- renderUI({
    p <- base_vg()
    com <- com_base_vg()
    parado <- eh_parado(p, dados()$referencia)
    escolhidos <- input$bancos_vg
    div(
      class = "bancos-cartoes",
      lapply(BANCOS, function(banco) {
        estado <- if (!length(escolhidos)) "" else if (banco %in% escolhidos) " ativo" else " apagado"
        n_parados <- sum(parado & p$banco == banco)
        tags$button(
          type = "button",
          class = paste0("banco-cartao", estado),
          style = paste0("--cor-banco:", CORES_BANCOS[[banco]]),
          title = if (identical(escolhidos, banco)) "Clique para ver todos os bancos" else paste("Clique para filtrar", banco),
          onclick = sprintf("Shiny.setInputValue('banco_card_vg', '%s', {priority: 'event'})", banco),
          selo_banco(banco, "g"),
          div(
            class = "banco-cartao-corpo",
            div(class = "banco-cartao-nome", banco),
            div(class = "banco-cartao-valor", num(sum(p$banco == banco)), span("processos")),
            div(
              class = "banco-cartao-detalhe",
              span(icon("envelope"), num(sum(com$banco == banco)), "comunicações"),
              span(class = if (n_parados > 0) "alerta", icon("hourglass-half"), num(n_parados), "parados")
            )
          )
        )
      })
    )
  })

  # INDICADORES ----------------------------------------------------------------

  output$ibox_vg_processos <- renderInfoBox({
    p <- processos_vg()
    infoBox(
      title = "Processos na carteira", value = num(nrow(p)),
      subtitle = sprintf("%d bancos em %d tribunais", length(unique(p$banco)), length(unique(p$tribunal))),
      icon = icon("folder-open"), color = "secondary"
    )
  })

  output$ibox_vg_comunicacoes <- renderInfoBox({
    com <- comunicacoes_vg()
    detalhe <- if (!nrow(com)) "nenhuma no período" else {
      tipos <- sort(table(com$tipo), decreasing = TRUE)
      sprintf("em %s processos · %s%% %s", num(length(unique(com$numero))), round(100 * tipos[[1]] / nrow(com)), tolower(names(tipos)[1]))
    }
    infoBox(title = "Comunicações no período", value = num(nrow(com)), subtitle = detalhe,
            icon = icon("envelope-open-text"), color = "warning")
  })

  output$ibox_vg_parados <- renderInfoBox({
    p <- processos_vg()
    infoBox(
      title = sprintf("Sem movimento há %d+ dias", DIAS_PARADO), value = num(nrow(parados_vg())),
      subtitle = sprintf("de %d no DataJud, até a coleta de %s", sum(p$situacao_datajud == "ok"), format(dados()$referencia, "%d/%m")),
      icon = icon("hourglass-half"), color = "gray-dark"
    )
  })

  # GRÁFICOS -------------------------------------------------------------------

  output$graf_vg_dia <- renderEcharts4r({
    com <- comunicacoes_vg()
    if (!nrow(com)) vazio("Nenhuma comunicação no período e nos filtros escolhidos.")
    bancos <- intersect(BANCOS, unique(com$banco))
    grade <- expand.grid(data = seq(min(com$data), max(com$data), by = "day"), banco = bancos, stringsAsFactors = FALSE)
    contagem <- count(com, data, banco, name = "n")
    serie <- left_join(grade, contagem, by = c("data", "banco")) |>
      mutate(n = coalesce(n, 0L), dia = format(data, "%d/%m"), banco = factor(banco, levels = bancos)) |>
      arrange(banco, data)
    serie |>
      group_by(banco) |>
      e_charts(dia) |>
      e_bar(n, stack = "total", barMaxWidth = 26) |>
      e_color(unname(CORES_BANCOS[bancos])) |>
      e_tooltip(trigger = "axis") |>
      e_legend(bottom = 0) |>
      e_y_axis(minInterval = 1, splitLine = list(lineStyle = list(color = "#eee"))) |>
      e_grid(left = 40, right = 12, top = 18, bottom = 58)
  })

  output$graf_vg_mapa <- renderEcharts4r({
    p <- processos_vg()
    if (!nrow(p)) vazio("Nenhum processo com os filtros escolhidos.")
    bancos <- intersect(rev(BANCOS), unique(p$banco))
    tribunais <- intersect(TRIBUNAIS, unique(p$tribunal))
    grade <- expand.grid(tribunal = tribunais, banco = bancos, stringsAsFactors = FALSE)
    mapa <- left_join(grade, count(p, tribunal, banco, name = "n"), by = c("tribunal", "banco")) |>
      mutate(n = coalesce(n, 0L))
    # O número em branco nas células escuras e em vinho nas claras (branco com contorno vinho nas claras
    # parecia um dígito vazado); o zero fica sem número.
    meio <- max(mapa$n) / 2
    rotulo <- htmlwidgets::JS(sprintf(
      "function(p){var v=p.value[2]; return v==0 ? '' : (v>%s ? '{escuro|'+v+'}' : '{claro|'+v+'}');}", meio
    ))
    mapa |>
      e_charts(tribunal) |>
      e_heatmap(banco, n, name = "Processos", itemStyle = list(borderColor = "#fff", borderWidth = 2),
                label = list(show = TRUE, formatter = rotulo,
                             rich = list(escuro = list(color = "#fff", fontWeight = "bold"),
                                         claro = list(color = VINHO, fontWeight = "bold")))) |>
      e_visual_map(n, show = FALSE, inRange = list(color = c(CREME, VINHO))) |>
      e_tooltip(formatter = htmlwidgets::JS("function(p){return p.value[1] + ' · ' + p.value[0] + ': <b>' + p.value[2] + '</b> processos';}")) |>
      e_y_axis(axisLine = list(show = FALSE), axisTick = list(show = FALSE)) |>
      e_x_axis(axisLine = list(show = FALSE), axisTick = list(show = FALSE)) |>
      e_grid(left = 110, right = 10, top = 10, bottom = 30)
  })

  # UI -------------------------------------------------------------------------

  fluidPage(
    fluidRow(
      box(
        id = "box_vg_filtro", width = 12, status = "primary", collapsible = FALSE,
        title = fluidRow(
          column(3, pickerInput("bancos_vg", "Bancos", choices = BANCOS, multiple = TRUE,
                                options = picker_multiplo(), choicesOpt = opcoes_bancos())),
          column(2, pickerInput("tribunais_vg", "Tribunais", choices = TRIBUNAIS, multiple = TRUE, options = picker_multiplo())),
          column(3, pickerInput("classes_vg", "Classe processual", choices = classes0, multiple = TRUE, options = picker_multiplo("Todas"))),
          column(3, dateRangeInput("periodo_vg", "Comunicações entre",
                                   start = if (length(datas0)) min(datas0), end = if (length(datas0)) max(datas0),
                                   min = if (length(datas0)) min(datas0), max = if (length(datas0)) max(datas0),
                                   format = "dd/mm/yyyy", language = "pt-BR", separator = " a ")),
          column(1, class = "coluna-botao", botao_limpar("limpar_vg"))
        )
      ),
      infoBoxOutput("ibox_vg_processos", width = 4),
      infoBoxOutput("ibox_vg_comunicacoes", width = 4),
      infoBoxOutput("ibox_vg_parados", width = 4),
      column(12, uiOutput("bancos_vg_ui"))
    ),
    fluidRow(
      box(
        title = tagList("Comunicações por dia", ajuda("Comunicações do DJEN por data de disponibilização, empilhadas por banco.")),
        width = 8, status = "primary", collapsible = FALSE, maximizable = TRUE,
        echarts4rOutput("graf_vg_dia", height = "330px")
      ),
      box(
        title = tagList("Processos: banco × tribunal", ajuda("Quantos processos da carteira há em cada cruzamento.")),
        width = 4, status = "primary", collapsible = FALSE, maximizable = TRUE,
        echarts4rOutput("graf_vg_mapa", height = "330px")
      )
    )
  )
}
