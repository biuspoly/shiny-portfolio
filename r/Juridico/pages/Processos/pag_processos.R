# Processos: a carteira numa tabela, com recortes no alto (Todos, Parados, Prazo em 7 dias, Sem DataJud,
# cada um com a contagem), e a ficha do processo escolhido ao lado: o prazo em aberto, o cadastro curto e
# a linha do tempo (movimentos do DataJud + comunicações do DJEN).

pag_processos <- function() {

  # DADOS ----------------------------------------------------------------------

  d0 <- isolate(dados())
  classes0 <- sort(unique(na.omit(d0$processos$classe)))
  nomes_recortes <- c(todos = "Todos", parados = "Parados", prazo = "Prazo em 7 dias", sem = "Sem DataJud")

  processos_pro <- reactive({
    p <- dados()$processos
    p[filtrar_em(p$banco, input$bancos_pro) & filtrar_em(p$tribunal, input$tribunais_pro) &
        filtrar_em(p$classe, input$classes_pro), , drop = FALSE]
  })

  observeEvent(input$limpar_pro, {
    for (campo in c("bancos_pro", "tribunais_pro", "classes_pro")) updatePickerInput(session, campo, selected = character(0))
    updateRadioButtons(session, "recorte_pro", selected = "todos")
  })

  observeEvent(dados(), {
    atualizar_picker_bancos(session, "bancos_pro", dados()$processos, input$bancos_pro)
    classes <- sort(unique(na.omit(dados()$processos$classe)))
    updatePickerInput(session, "classes_pro", choices = classes, selected = intersect(input$classes_pro, classes))
  }, ignoreInit = TRUE)

  # PRAZOS ---------------------------------------------------------------------
  # Intimações e citações ainda a vencer: 15 dias úteis a partir do dia útil seguinte à publicação (que é o
  # dia útil seguinte à disponibilização no DJEN), sem feriados.

  prazos_pro <- reactive({
    com <- dados()$comunicacoes
    com <- com[com$numero %in% processos_pro()$numero & filtrar_em(com$banco, input$bancos_pro) &
                 grepl("Intima|Cita", com$tipo), , drop = FALSE]
    com$vencimento <- dia_util_seguinte(dia_util_seguinte(com$data, 1), PRAZO_DIAS_UTEIS)
    com$faltam <- as.integer(com$vencimento - dados()$referencia)
    com <- com[com$faltam >= 0, , drop = FALSE]
    com[order(com$vencimento, com$numero), , drop = FALSE]
  })

  # O prazo mais próximo de cada processo (com nome = número CNJ).
  proximo_prazo_pro <- reactive({
    pz <- prazos_pro()
    as.Date(vapply(split(as.numeric(pz$vencimento), pz$numero), min, numeric(1)), origin = "1970-01-01")
  })

  # CARTEIRA -------------------------------------------------------------------

  base_pro <- reactive({
    p <- processos_pro()
    p$parado <- eh_parado(p, dados()$referencia)
    p$prazo <- proximo_prazo_pro()[p$numero]
    p
  })

  # Os recortes com a contagem de cada um, refeita a cada filtro.
  observe({
    p <- base_pro()
    ref <- dados()$referencia
    contagem <- c(todos = nrow(p), parados = sum(p$parado), prazo = sum(!is.na(p$prazo) & p$prazo - ref <= 7),
                  sem = sum(p$situacao_datajud != "ok"))
    updateRadioButtons(session, "recorte_pro", selected = isolate(input$recorte_pro) %||% "todos",
                       choiceValues = names(contagem),
                       choiceNames = lapply(names(contagem), function(k) tagList(nomes_recortes[[k]], span(class = "conta", num(contagem[[k]])))))
  })

  carteira_pro <- reactive({
    p <- base_pro()
    ref <- dados()$referencia
    manter <- switch(input$recorte_pro %||% "todos",
                     parados = p$parado,
                     prazo = !is.na(p$prazo) & p$prazo - ref <= 7,
                     sem = p$situacao_datajud != "ok",
                     rep(TRUE, nrow(p)))
    p <- p[manter, , drop = FALSE]
    p[order(p$ultima_comunicacao, decreasing = TRUE), , drop = FALSE]
  })

  output$tabela_pro <- renderReactable({
    p <- carteira_pro()
    if (!nrow(p)) vazio("Nenhum processo neste recorte com os filtros escolhidos.")
    ref <- dados()$referencia
    exibir <- data.frame(numero = p$numero, banco = p$banco, mov = as.integer(ref - as.Date(p$ultimo_movimento_em)),
                         prazo = as.integer(p$prazo - ref), situacao = p$situacao_datajud)
    sub <- paste(coalesce(p$classe, "–"), "·", p$tribunal)
    reactable(
      exibir,
      theme = tema_reactable_jur, language = lingua_reactable,
      selection = "single", onClick = "select", defaultSelected = 1L,
      searchable = TRUE, highlight = TRUE, wrap = FALSE, defaultPageSize = 10, paginationType = "simple",
      columns = list(
        .selection = colDef(show = FALSE),
        numero = colDef("Processo", minWidth = 186, cell = function(v, i) {
          div(div(class = "numero-cnj", v), div(class = "cel-sub", sub[i]))
        }),
        banco = colDef("", width = 40, align = "center", cell = function(v) selo_banco(v)),
        mov = colDef("Último movimento", width = 162, cell = function(v, i) {
          if (is.na(v)) return(span(class = "cel-sub", "–"))
          tagList(span(class = "cel-txt", sprintf("há %s dias", num(v))), if (p$parado[i]) chip("parado", "aviso"))
        }),
        # O prazo só vira selo quando aperta (7 dias ou menos); fora disso, a data em cinza.
        prazo = colDef("Prazo", width = 76, align = "center", cell = function(v) {
          if (is.na(v)) return(span(class = "cel-sub", "–"))
          if (v > 7) return(span(class = "cel-sub", format(ref + v, "%d/%m")))
          chip(if (v == 0) "hoje" else sprintf("%d dia%s", v, if (v > 1) "s" else ""), if (v <= 3) "erro" else "aviso")
        }),
        situacao = colDef("DataJud", width = 106, align = "center", cell = function(v) selo_situacao(v))
      )
    )
  })

  selecionado_pro <- reactive({
    p <- carteira_pro()
    req(nrow(p))
    i <- getReactableState("tabela_pro", "selected")
    if (is.null(i) || !length(i) || i > nrow(p)) i <- 1L
    p[i, , drop = FALSE]
  })

  # FICHA DO PROCESSO ----------------------------------------------------------

  output$ficha_pro <- renderUI({
    p <- selecionado_pro()
    d <- dados()
    ref <- d$referencia
    dias <- if (is.na(p$ultimo_movimento_em)) NA else as.integer(ref - as.Date(p$ultimo_movimento_em))
    item <- function(rotulo, valor) tagList(tags$dt(rotulo), tags$dd(valor))
    pz <- prazos_pro()
    pz <- pz[pz$numero == p$numero, , drop = FALSE]
    comunicacoes <- if (p$comunicacoes > 0) {
      sprintf("%d (%s a %s)", p$comunicacoes, data_br(p$primeira_comunicacao), data_br(p$ultima_comunicacao))
    } else "nenhuma"
    tagList(
      div(class = "ficha-topo", selo_banco(p$banco, "g"),
          div(div(class = "numero-cnj ficha-cnj", p$numero),
              div(class = "ficha-sub", p$banco, " · ", p$tribunal, " ", selo_situacao(p$situacao_datajud),
                  if (isTRUE(p$parado)) chip("parado", "aviso")))),
      if (nrow(pz)) {
        div(class = "aviso-prazo", icon("calendar-day"),
            span(tags$b(sprintf("Prazo em %s", format(pz$vencimento[1], "%d/%m"))),
                 sprintf(" · %s de %s · %s", pz$tipo[1], format(pz$data[1], "%d/%m"),
                         if (pz$faltam[1] == 0) "vence hoje" else sprintf("faltam %d dias", pz$faltam[1]))))
      },
      tags$dl(
        class = "cadastro",
        item("Classe", p$classe %||% "–"),
        # O órgão do DJEN primeiro: o do DataJud às vezes vem com o nome do magistrado ("GADES - FULANO").
        item("Órgão", p$orgao %||% p$orgao_julgador %||% "–"),
        item("Ajuizamento", data_br(p$data_ajuizamento)),
        item("Comunicações", comunicacoes),
        item("Último movimento", if (is.na(dias)) "–" else sprintf("%s · há %s dias", p$ultimo_movimento, num(dias)))
      ),
      div(class = "secao", "Linha do tempo"),
      linha_do_tempo_ui(d$movimentos[d$movimentos$numero == p$numero, , drop = FALSE],
                        d$comunicacoes[d$comunicacoes$numero == p$numero, , drop = FALSE], limite = 20)
    )
  })

  # UI -------------------------------------------------------------------------

  tagList(
    cabecalho_tela("Processos", "A carteira com recortes por situação. Clique num processo para ver a ficha e a linha do tempo."),
    linha_filtros(
      pickerInput("bancos_pro", "Bancos", choices = bancos_da_base(d0$processos), multiple = TRUE, width = "210px",
                  options = picker_multiplo("Todos os bancos"), choicesOpt = opcoes_bancos(bancos_da_base(d0$processos))),
      pickerInput("tribunais_pro", "Tribunais", choices = TRIBUNAIS, multiple = TRUE, width = "170px",
                  options = picker_multiplo("Todos os tribunais")),
      pickerInput("classes_pro", "Classe processual", choices = classes0, multiple = TRUE, width = "210px",
                  options = picker_multiplo("Todas as classes")),
      botao_limpar("limpar_pro")
    ),
    fluidRow(
      box(
        title = div(class = "cartao-cab", segmentado("recorte_pro", c(Todos = "todos"), "todos"),
                    ajuda(sprintf(paste(
                      "Parados: último movimento no DataJud há %d+ dias (até a última coleta).",
                      "Prazo: estimativa de %d dias úteis a partir do dia útil seguinte à publicação, sem feriados; só intimações e citações.",
                      "Sem DataJud: sem registro (sigilo ou tribunal sem envio), erro na consulta ou ainda não consultado."
                    ), DIAS_PARADO, PRAZO_DIAS_UTEIS))),
        width = 8, maximizable = TRUE,
        withSpinner(reactableOutput("tabela_pro"), type = 4, color = VINHO)
      ),
      box(title = "Ficha do processo", width = 4, uiOutput("ficha_pro"))
    )
  )
}
