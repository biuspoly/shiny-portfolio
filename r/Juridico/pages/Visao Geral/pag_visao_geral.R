# Visão Geral: a carteira de relance, enxuta. Quatro indicadores (carteira, comunicações com a
# mini-tendência, prazos dos próximos 7 dias e parados), as comunicações por dia e a lista por banco
# (clicar num banco filtra o banco). O período é uma janela de 7, 30 ou 90 dias até a última comunicação.

pag_visao_geral <- function() {

  # DADOS ----------------------------------------------------------------------
  # Só para montar os filtros: o resto lê dados() dentro dos render, e a página não se refaz sozinha.

  d0 <- isolate(dados())
  classes0 <- sort(unique(na.omit(d0$processos$classe)))
  janelas <- c("7 dias" = 7, "30 dias" = 30, "90 dias" = 90)

  janela_vg <- reactive(as.integer(input$janela_vg %||% 30))
  fim_vg <- reactive({
    datas <- dados()$comunicacoes$data
    if (any(!is.na(datas))) max(datas, na.rm = TRUE) else dados()$referencia
  })
  periodo_vg <- reactive(c(fim_vg() - janela_vg() + 1, fim_vg()))
  anterior_vg <- reactive(c(fim_vg() - 2 * janela_vg() + 1, fim_vg() - janela_vg()))

  processos_vg <- reactive({
    p <- dados()$processos
    p[filtrar_em(p$banco, input$bancos_vg) & filtrar_em(p$tribunal, input$tribunais_vg) &
        filtrar_em(p$classe, input$classes_vg), , drop = FALSE]
  })
  com_base_vg <- reactive({
    com <- dados()$comunicacoes
    com[com$numero %in% processos_vg()$numero & filtrar_em(com$banco, input$bancos_vg), , drop = FALSE]
  })
  no_periodo <- function(com, per) com[!is.na(com$data) & com$data >= per[1] & com$data <= per[2], , drop = FALSE]
  comunicacoes_vg <- reactive(no_periodo(com_base_vg(), periodo_vg()))

  observeEvent(input$limpar_vg, {
    for (campo in c("bancos_vg", "tribunais_vg", "classes_vg")) updatePickerInput(session, campo, selected = character(0))
    updateRadioButtons(session, "janela_vg", selected = 30)
  })

  # Depois de salvar na carteira (Consulta ao Vivo): bancos e classes acompanham os dados novos.
  observeEvent(dados(), {
    d <- dados()
    atualizar_picker_bancos(session, "bancos_vg", d$processos, input$bancos_vg)
    classes <- sort(unique(na.omit(d$processos$classe)))
    updatePickerInput(session, "classes_vg", choices = classes, selected = intersect(input$classes_vg, classes))
  }, ignoreInit = TRUE)

  # Clicar num banco da lista filtra o banco; clicar de novo volta para todos.
  observeEvent(input$banco_lista_vg, {
    banco <- input$banco_lista_vg
    updatePickerInput(session, "bancos_vg", selected = if (identical(input$bancos_vg, banco)) character(0) else banco)
  })

  # INDICADORES ----------------------------------------------------------------

  output$kpis_vg <- renderUI({
    p <- processos_vg()
    com <- comunicacoes_vg()
    ref <- dados()$referencia
    n <- nrow(com)
    n0 <- nrow(no_periodo(com_base_vg(), anterior_vg()))
    por_dia <- tabulate(as.integer(com$data - periodo_vg()[1]) + 1L, nbins = janela_vg())
    variacao <- if (n0 > 0) {
      d <- round(100 * (n - n0) / n0)
      span(class = "delta", HTML(if (d >= 0) "&#8599;" else "&#8600;"), sprintf("%s%d%%", if (d > 0) "+" else "", d),
           span(class = "vs", sprintf("vs %d dias anteriores", janela_vg())))
    } else {
      span(class = "vs", sprintf("média de %s por dia", format(round(n / janela_vg(), 1), decimal.mark = ",")))
    }

    # Prazos: intimações e citações, 15 dias úteis a partir do dia útil seguinte à publicação.
    pz <- dados()$comunicacoes
    pz <- pz[pz$numero %in% p$numero & filtrar_em(pz$banco, input$bancos_vg) & grepl("Intima|Cita", pz$tipo), , drop = FALSE]
    faltam <- as.integer(dia_util_seguinte(dia_util_seguinte(pz$data, 1), PRAZO_DIAS_UTEIS) - ref)
    em7 <- sum(faltam >= 0 & faltam <= 7)
    em3 <- sum(faltam >= 0 & faltam <= 3)

    parados <- sum(eh_parado(p, ref))
    com_datajud <- sum(p$situacao_datajud == "ok")

    div(
      class = "kpis",
      kpi("Processos na carteira", num(nrow(p)), icone = "scale-balanced",
          rodape = sprintf("%d bancos · %d tribunais", length(unique(p$banco)), length(unique(p$tribunal)))),
      kpi(sprintf("Comunicações em %d dias", janela_vg()), num(n), icone = "envelope-open-text",
          extra = sparkline(por_dia), rodape = variacao),
      kpi("Prazos nos próximos 7 dias", num(em7), icone = "calendar-day", aviso = em3 > 0,
          rodape = if (em3 > 0) chip(sprintf("%d em até 3 dias", em3), "aviso") else "nenhum urgente"),
      kpi(sprintf("Parados há %d+ dias", DIAS_PARADO), num(parados), icone = "hourglass-half",
          extra = medidor(parados / max(com_datajud, 1)),
          rodape = sprintf("%.0f%% dos %d com DataJud, até %s", 100 * parados / max(com_datajud, 1), com_datajud, format(ref, "%d/%m")))
    )
  })

  # COMUNICAÇÕES POR DIA -------------------------------------------------------

  output$sub_dia_vg <- renderText({
    per <- periodo_vg()
    sprintf("%s a %s · %s comunicações", format(per[1], "%d/%m"), format(per[2], "%d/%m"), num(nrow(comunicacoes_vg())))
  })

  output$graf_vg_dia <- renderEcharts4r({
    com <- comunicacoes_vg()
    if (!nrow(com)) vazio("Nenhuma comunicação no período e nos filtros escolhidos.")
    per <- periodo_vg()
    dias <- seq(per[1], per[2], by = "day")
    data.frame(dia = format(dias, "%d/%m"), n = tabulate(as.integer(com$data - per[1]) + 1L, nbins = length(dias))) |>
      e_charts(dia) |>
      e_bar(n, name = "Comunicações", barMaxWidth = 24, barCategoryGap = "30%",
            itemStyle = list(color = VINHO, borderRadius = c(4, 4, 0, 0)),
            emphasis = list(itemStyle = list(color = "#8E3346"))) |>
      e_legend(show = FALSE) |>
      e_tooltip(trigger = "axis", backgroundColor = "#fff", borderColor = "#E9E4DF", textStyle = list(color = "#1F1A1B"),
                axisPointer = list(type = "shadow", shadowStyle = list(color = "rgba(107,30,46,.06)"))) |>
      e_y_axis(minInterval = 1, splitLine = list(lineStyle = list(color = "#EFEAE6")), axisLabel = list(color = "#8A8183", fontSize = 11)) |>
      e_x_axis(axisTick = list(show = FALSE), axisLine = list(lineStyle = list(color = "#E2DCD7")),
               axisLabel = list(color = "#8A8183", fontSize = 11, hideOverlap = TRUE)) |>
      e_grid(left = 30, right = 6, top = 12, bottom = 24)
  })

  # POR BANCO ------------------------------------------------------------------
  # A barra clara atrás da linha é a parte do banco nas comunicações do período.

  output$lista_bancos_vg <- renderUI({
    p <- processos_vg()
    com <- comunicacoes_vg()
    parado <- eh_parado(p, dados()$referencia)
    bancos <- intersect(c(BANCOS, setdiff(bancos_da_base(p), BANCOS)), unique(p$banco))
    if (!length(bancos)) return(p(class = "text-muted mb-0", "Nenhum processo com os filtros escolhidos."))
    t <- data.frame(banco = bancos,
                    proc = vapply(bancos, function(b) sum(p$banco == b), integer(1)),
                    par = vapply(bancos, function(b) sum(parado & p$banco == b), integer(1)),
                    com = vapply(bancos, function(b) sum(com$banco == b), integer(1)))
    t <- t[order(-t$com, -t$proc), , drop = FALSE]
    maximo <- max(t$com, 1)
    escolhidos <- input$bancos_vg
    lista_barras(
      c("Proc.", "Parados", "Comunic."), primeira = "Banco",
      lapply(seq_len(nrow(t)), function(i) {
        r <- t[i, ]
        list(
          tag = "button", parte = r$com / maximo,
          classe = if (length(escolhidos) && r$banco %in% escolhidos) "ativo",
          titulo = if (identical(escolhidos, r$banco)) "Clique para ver todos os bancos" else paste("Clique para filtrar", r$banco),
          onclick = sprintf("Shiny.setInputValue('banco_lista_vg', '%s', {priority: 'event'})", r$banco),
          nome = tagList(selo_banco(r$banco), span(class = "lb-texto", r$banco)),
          valores = tagList(span(class = "lb-num", num(r$proc)),
                            span(class = paste("lb-num", if (r$par > 0) "lb-aviso"), if (r$par > 0) num(r$par) else "–"),
                            span(class = "lb-num lb-forte", num(r$com)))
        )
      })
    )
  })

  # UI -------------------------------------------------------------------------

  tagList(
    cabecalho_tela("Visão geral", "A carteira de relance: comunicações do DJEN, prazos e processos parados no DataJud."),
    linha_filtros(
      pickerInput("bancos_vg", "Bancos", choices = bancos_da_base(d0$processos), multiple = TRUE, width = "210px",
                  options = picker_multiplo("Todos os bancos"), choicesOpt = opcoes_bancos(bancos_da_base(d0$processos))),
      pickerInput("tribunais_vg", "Tribunais", choices = TRIBUNAIS, multiple = TRUE, width = "170px",
                  options = picker_multiplo("Todos os tribunais")),
      pickerInput("classes_vg", "Classe processual", choices = classes0, multiple = TRUE, width = "210px",
                  options = picker_multiplo("Todas as classes")),
      botao_limpar("limpar_vg"),
      div(class = "espaco"),
      segmentado("janela_vg", janelas, 30, "Período")
    ),
    uiOutput("kpis_vg"),
    fluidRow(
      box(
        title = div(class = "cartao-cab", "Comunicações por dia", span(class = "cartao-sub", textOutput("sub_dia_vg", inline = TRUE))),
        width = 7, maximizable = TRUE,
        echarts4rOutput("graf_vg_dia", height = "290px")
      ),
      box(
        title = div(class = "cartao-cab", "Por banco", ajuda("A barra atrás da linha é a parte do banco nas comunicações do período. Clique num banco para filtrar.")),
        width = 5,
        uiOutput("lista_bancos_vg")
      )
    )
  )
}
