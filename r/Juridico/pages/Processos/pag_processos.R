# Processos: a carteira numa tabela (clicar numa linha abre o processo ao lado), com o cadastro e o
# andamento: a linha do tempo (movimentos do DataJud + comunicações do DJEN) e os movimentos por ano.
# Abaixo da carteira, a agenda de prazos dos processos filtrados.

pag_processos <- function() {

  # DADOS ----------------------------------------------------------------------

  d0 <- isolate(dados())
  classes0 <- sort(unique(na.omit(d0$processos$classe)))
  situacoes <- c("ok", "sem registro", "erro", "não consultado")

  processos_pro <- reactive({
    p <- dados()$processos
    p <- p[filtrar_em(p$banco, input$bancos_pro) & filtrar_em(p$tribunal, input$tribunais_pro) &
             filtrar_em(p$classe, input$classes_pro) & filtrar_em(p$situacao_datajud, input$situacao_pro), , drop = FALSE]
    if (isTRUE(input$parados_pro)) p <- p[eh_parado(p, dados()$referencia), , drop = FALSE]
    p |> arrange(desc(ultima_comunicacao), numero)
  })

  observeEvent(input$limpar_pro, {
    for (campo in c("bancos_pro", "tribunais_pro", "classes_pro", "situacao_pro")) updatePickerInput(session, campo, selected = character(0))
    updatePrettySwitch(session, "parados_pro", value = FALSE)
  })

  observeEvent(dados(), {
    classes <- sort(unique(na.omit(dados()$processos$classe)))
    updatePickerInput(session, "classes_pro", choices = classes, selected = intersect(input$classes_pro, classes))
  }, ignoreInit = TRUE)

  # AGENDA DE PRAZOS -----------------------------------------------------------
  # As intimações e citações dos processos filtrados (a mesma conta que ficava na Visão Geral).

  prazos_pro <- reactive({
    com <- dados()$comunicacoes
    com <- com[com$numero %in% processos_pro()$numero & filtrar_em(com$banco, input$bancos_pro), , drop = FALSE]
    com <- com[grepl("Intima|Cita", com$tipo), , drop = FALSE]
    if (!nrow(com)) {
      com$publicacao <- com$vencimento <- as.Date(character())
      com$faltam <- integer()
      return(com)
    }
    com$publicacao <- dia_util_seguinte(com$data, 1)
    com$vencimento <- dia_util_seguinte(com$publicacao, PRAZO_DIAS_UTEIS)
    com$faltam <- as.integer(com$vencimento - dados()$referencia)
    com[order(com$vencimento, com$numero), , drop = FALSE]
  })

  output$titulo_agenda_pro <- renderUI({
    pz <- prazos_pro()
    tagList(
      "Agenda de prazos",
      ajuda(sprintf("Estimativa: %d dias úteis a partir do dia útil seguinte à publicação (que é o dia útil seguinte à disponibilização no DJEN), sem feriados. Só intimações e citações.", PRAZO_DIAS_UTEIS)),
      if (nrow(pz)) span(class = "titulo-resumo", sprintf("%d a vencer · %d vencidos", sum(pz$faltam >= 0), sum(pz$faltam < 0)))
    )
  })

  output$agenda_pro <- renderUI({
    pz <- prazos_pro()
    proximos <- head(pz[pz$faltam >= 0, , drop = FALSE], 8)
    if (!nrow(proximos)) return(p(class = "text-muted", "Nenhum prazo a vencer depois da última coleta, com os filtros escolhidos."))
    meses <- c("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
    tags$ul(
      class = "agenda",
      lapply(seq_len(nrow(proximos)), function(i) {
        e <- proximos[i, ]
        urgencia <- if (e$faltam <= 3) "urgente" else if (e$faltam <= 7) "proximo" else "folga"
        tags$li(
          div(class = paste("dia", urgencia),
              span(class = "num", format(e$vencimento, "%d")), span(class = "mes", meses[as.integer(format(e$vencimento, "%m"))])),
          selo_banco(e$banco),
          div(class = "corpo",
              div(class = "numero-cnj", e$numero),
              div(class = "small text-muted", paste0(e$banco, " · ", e$tribunal, " · ", e$tipo, " de ", format(e$data, "%d/%m")))),
          span(class = paste("faltam", urgencia), if (e$faltam == 0) "vence hoje" else sprintf("%d dia%s", e$faltam, if (e$faltam > 1) "s" else ""))
        )
      })
    )
  })

  # TABELA ---------------------------------------------------------------------

  output$titulo_tabela_pro <- renderUI({
    tagList(
      sprintf("Carteira (%s de %s processos)", num(nrow(processos_pro())), num(nrow(dados()$processos))),
      ajuda("Clique numa linha para ver o processo. DataJud: ok = cadastro e movimentos encontrados; sem registro = o DataJud não tem o número (sigilo ou tribunal sem envio); erro = a consulta falhou (em geral o limite de pedidos), a próxima coleta tenta de novo.")
    )
  })

  output$tabela_pro <- renderReactable({
    p <- processos_pro()
    referencia <- dados()$referencia
    exibir <- data.frame(
      numero = p$numero, banco = p$banco, tribunal = p$tribunal, classe = coalesce(p$classe, "–"),
      ultima_comunicacao = p$ultima_comunicacao, ultimo_movimento = as.Date(p$ultimo_movimento_em),
      situacao = p$situacao_datajud
    )
    parado <- eh_parado(p, referencia)
    reactable(
      exibir,
      theme = tema_reactable_jur, language = lingua_reactable,
      selection = "single", onClick = "select", defaultSelected = if (nrow(exibir)) 1L else NULL,
      searchable = TRUE, highlight = TRUE, compact = TRUE, wrap = FALSE,
      defaultPageSize = 14, paginationType = "simple",
      # As larguras somam ~760px, o que cabe no card numa tela de 1366px: o número CNJ inteiro (com 200px
      # ele saía cortado em "...8.18.00…") e o selo "sem registro" sem cortar.
      columns = list(
        .selection = colDef(show = FALSE),
        numero = colDef("Processo", minWidth = 196, class = "numero-cnj numero-cnj-tabela"),
        banco = colDef("Banco", minWidth = 140, cell = function(v) banco_com_selo(v)),
        tribunal = colDef("TJ", width = 48, align = "center"),
        classe = colDef("Classe", minWidth = 92),
        ultima_comunicacao = colDef("Últ. com.", width = 88, align = "center", format = colFormat(date = TRUE, locales = "pt-BR")),
        ultimo_movimento = colDef(
          "Últ. mov.", width = 88, align = "center", format = colFormat(date = TRUE, locales = "pt-BR"), na = "–",
          # Parado há 90+ dias: a data em vinho, como o alerta das tabelas do Comercial.
          style = function(value, index) if (parado[index]) list(color = VINHO, fontWeight = "600") else NULL
        ),
        situacao = colDef("DataJud", width = 110, align = "center", cell = function(v) selo_situacao(v))
      )
    )
  })

  selecionado_pro <- reactive({
    p <- processos_pro()
    if (!nrow(p)) return(NULL)
    indice <- getReactableState("tabela_pro", "selected")
    if (is.null(indice) || !length(indice) || indice > nrow(p)) indice <- 1L
    p[indice, , drop = FALSE]
  })

  # PROCESSO ESCOLHIDO ---------------------------------------------------------

  output$titulo_processo_pro <- renderUI({
    p <- selecionado_pro()
    if (is.null(p)) return("Processo")
    span(class = "titulo-processo", selo_banco(p$banco, "m"), span(class = "numero-cnj", p$numero), selo_situacao(p$situacao_datajud))
  })

  output$cadastro_pro <- renderUI(cadastro_ui(selecionado_pro()))

  output$linha_pro <- renderUI({
    p <- selecionado_pro()
    if (is.null(p)) return(p(class = "text-muted", "Escolha um processo na lista."))
    d <- dados()
    linha_do_tempo_ui(d$movimentos[d$movimentos$numero == p$numero, , drop = FALSE],
                      d$comunicacoes[d$comunicacoes$numero == p$numero, , drop = FALSE])
  })

  output$graf_ano_pro <- renderEcharts4r({
    p <- selecionado_pro()
    req(p)
    m <- dados()$movimentos
    m <- m[m$numero == p$numero & !is.na(m$data_hora), , drop = FALSE]
    if (!nrow(m)) vazio("Sem movimentos no DataJud para este processo.")
    data.frame(ano = format(m$data_hora, "%Y", tz = "UTC")) |>
      count(ano) |>
      e_charts(ano) |>
      e_bar(n, name = "Movimentos", barMaxWidth = 28, itemStyle = list(color = VINHO, borderRadius = c(4, 4, 0, 0))) |>
      e_legend(show = FALSE) |>
      e_tooltip(trigger = "axis") |>
      e_y_axis(minInterval = 1, splitLine = list(lineStyle = list(color = "#eee"))) |>
      e_grid(left = 40, right = 10, top = 14, bottom = 30)
  })

  # UI -------------------------------------------------------------------------

  fluidPage(
    fluidRow(
      box(
        id = "box_pro_filtro", width = 12, status = "primary", collapsible = FALSE,
        title = fluidRow(
          column(3, pickerInput("bancos_pro", "Bancos", choices = BANCOS, multiple = TRUE,
                                options = picker_multiplo(), choicesOpt = opcoes_bancos())),
          column(2, pickerInput("tribunais_pro", "Tribunais", choices = TRIBUNAIS, multiple = TRUE, options = picker_multiplo())),
          column(2, pickerInput("classes_pro", "Classe processual", choices = classes0, multiple = TRUE, options = picker_multiplo("Todas"))),
          column(2, pickerInput("situacao_pro", "Situação no DataJud", choices = situacoes, multiple = TRUE, options = picker_multiplo("Todas"))),
          column(2, class = "coluna-switch",
                 prettySwitch("parados_pro", sprintf("Só parados %d+ dias", DIAS_PARADO), status = "primary", fill = TRUE)),
          column(1, class = "coluna-botao", botao_limpar("limpar_pro"))
        )
      )
    ),
    # Os box dentro de column() com width = NULL: com width = 12 cada um ganhava outra coluna (e o recuo
    # dela), e as bordas não batiam com as do card de filtros.
    fluidRow(
      column(
        8,
        box(
          title = uiOutput("titulo_tabela_pro", inline = TRUE),
          width = NULL, status = "primary", collapsible = FALSE, maximizable = TRUE,
          withSpinner(reactableOutput("tabela_pro"), type = 4, color = cores_iniciais[2]),
          div(class = "dv-legenda",
              span(class = "dv-legenda-alerta"), sprintf("último movimento há %d+ dias (até a última coleta)", DIAS_PARADO))
        ),
        # A agenda veio da Visão Geral: abaixo da carteira, com os mesmos filtros da tabela.
        box(
          title = uiOutput("titulo_agenda_pro", inline = TRUE),
          width = NULL, status = "primary", collapsible = FALSE, maximizable = TRUE,
          uiOutput("agenda_pro")
        )
      ),
      column(
        4,
        box(
          title = uiOutput("titulo_processo_pro", inline = TRUE),
          width = NULL, status = "primary", collapsible = FALSE,
          uiOutput("cadastro_pro")
        ),
        # Sem maximizable: no tabBox o botão caía numa linha só dele, embaixo das abas.
        tabBox(
          id = "abas_pro", width = NULL, status = "primary", collapsible = FALSE,
          side = "left", type = "tabs",
          tabPanel("Linha do tempo", uiOutput("linha_pro")),
          tabPanel("Movimentos por ano", echarts4rOutput("graf_ano_pro", height = "260px"))
        )
      )
    )
  )
}
