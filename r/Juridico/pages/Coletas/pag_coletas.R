# Coletas: o registro de cada consulta às fontes (a coleta do DJEN por banco e tribunal e as consultas ao
# vivo salvas na carteira), a situação da carteira no DataJud e como rodar a coleta.

pag_coletas <- function() {

  # DADOS ----------------------------------------------------------------------

  fontes <- c("DJEN", "Consulta ao vivo")
  bancos0 <- bancos_da_base(isolate(dados())$processos)

  coletas_col <- reactive({
    co <- dados()$coletas
    co <- co[filtrar_em(co$fonte, input$fonte_col) & filtrar_em(co$banco, input$bancos_col) &
               filtrar_em(co$tribunal, input$tribunais_col), , drop = FALSE]
    if (identical(input$erros_col, "erro")) co <- co[!is.na(co$erro), , drop = FALSE]
    co[order(co$coletado_em, decreasing = TRUE), , drop = FALSE]
  })

  observeEvent(input$limpar_col, {
    for (campo in c("fonte_col", "bancos_col", "tribunais_col")) updatePickerInput(session, campo, selected = character(0))
    updateRadioButtons(session, "erros_col", selected = "todas")
  })

  # Depois de salvar na carteira (Consulta ao Vivo): o banco de fora da coleta entra no filtro.
  observeEvent(dados(), {
    atualizar_picker_bancos(session, "bancos_col", dados()$processos, input$bancos_col)
  }, ignoreInit = TRUE)

  # INDICADORES ----------------------------------------------------------------

  output$kpis_col <- renderUI({
    co <- coletas_col()
    ultima <- if (nrow(co)) as.POSIXct(max(co$coletado_em), format = "%Y-%m-%dT%H:%M:%S") else NA
    erros <- sum(!is.na(co$erro))
    div(
      class = "kpis kpis-3",
      kpi("Consultas registradas", num(nrow(co)), icone = "database",
          rodape = sprintf("%s registros trazidos", num(sum(co$registros, na.rm = TRUE)))),
      kpi("Última consulta", if (is.na(ultima)) "–" else format(ultima, "%d/%m %H:%M"), icone = "clock-rotate-left",
          rodape = if (nrow(co)) sprintf("%s s somados nas consultas", num(round(sum(co$segundos, na.rm = TRUE)))) else ""),
      kpi("Com erro", num(erros), icone = "triangle-exclamation", aviso = erros > 0,
          rodape = if (erros) chip("em geral o limite de pedidos (429)", "aviso") else "nenhuma falha")
    )
  })

  # TABELA ---------------------------------------------------------------------

  output$sub_tabela_col <- renderText(sprintf("%s consultas", num(nrow(coletas_col()))))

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
      highlight = TRUE, wrap = FALSE, defaultPageSize = 12, paginationType = "simple",
      columns = list(
        quando = colDef("Quando", width = 136),
        fonte = colDef("Fonte", width = 112, align = "center",
                       cell = function(v) chip(if (v == "DJEN") "DJEN" else "ao vivo", if (v == "DJEN") "neutro" else "ok")),
        banco = colDef("Banco", minWidth = 135, cell = function(v) banco_com_selo(v)),
        tribunal = colDef("TJ", width = 52, align = "center"),
        janela = colDef("Janela", width = 96, align = "center", class = "cel-sub"),
        registros = colDef("Reg.", width = 58, align = "right"),
        processos = colDef("Proc.", width = 58, align = "right"),
        segundos = colDef("Seg.", width = 56, align = "right", format = colFormat(digits = 1, locales = "pt-BR")),
        # O erro inteiro (às vezes o JSON da resposta) fica no title; na célula, o resumo.
        erro = colDef("Erro", minWidth = 80, na = "–", cell = function(v) {
          if (is.na(v)) return(span(class = "cel-sub", "–"))
          resumo <- if (grepl("429", v)) "limite (429)" else substr(v, 1, 40)
          chip(resumo, "erro") |> tagAppendAttributes(title = v)
        })
      )
    )
  })

  # SITUAÇÃO NO DATAJUD --------------------------------------------------------
  # A lista com a barra clara atrás (como o Por banco da Visão Geral), no lugar da pizza.

  output$situacao_col <- renderUI({
    p <- dados()$processos
    p <- p[filtrar_em(p$banco, input$bancos_col) & filtrar_em(p$tribunal, input$tribunais_col), , drop = FALSE]
    if (!nrow(p)) return(p(class = "text-muted mb-0", "Nenhum processo com os filtros escolhidos."))
    situacoes <- c("ok", "sem registro", "erro", "não consultado")
    n <- vapply(situacoes, function(s) sum(p$situacao_datajud == s), integer(1))
    situacoes <- situacoes[n > 0]
    n <- n[n > 0]
    lista_barras(
      c("Proc.", "%"), primeira = "Situação",
      lapply(seq_along(n), function(i) {
        list(parte = n[[i]] / nrow(p), nome = selo_situacao(situacoes[i]),
             valores = tagList(span(class = "lb-num lb-forte", num(n[[i]])),
                               span(class = "lb-num", sprintf("%.0f%%", 100 * n[[i]] / nrow(p)))))
      })
    )
  })

  # UI -------------------------------------------------------------------------

  tagList(
    cabecalho_tela("Coletas", "O registro de cada consulta às fontes do CNJ e a situação da carteira no DataJud."),
    linha_filtros(
      pickerInput("fonte_col", "Fonte", choices = fontes, multiple = TRUE, width = "170px", options = picker_multiplo("Todas as fontes")),
      pickerInput("bancos_col", "Bancos", choices = bancos0, multiple = TRUE, width = "210px",
                  options = picker_multiplo("Todos os bancos"), choicesOpt = opcoes_bancos(bancos0)),
      pickerInput("tribunais_col", "Tribunais", choices = TRIBUNAIS, multiple = TRUE, width = "170px",
                  options = picker_multiplo("Todos os tribunais")),
      botao_limpar("limpar_col"),
      div(class = "espaco"),
      segmentado("erros_col", c("Todas" = "todas", "Só com erro" = "erro"), "todas", "Consultas")
    ),
    uiOutput("kpis_col"),
    fluidRow(
      box(
        title = div(class = "cartao-cab", "Registro das coletas", span(class = "cartao-sub", textOutput("sub_tabela_col", inline = TRUE)),
                    ajuda("Cada linha é uma consulta: a coleta do DJEN (um banco num tribunal, numa janela de dias) ou uma consulta ao vivo salva na carteira.")),
        width = 8, maximizable = TRUE,
        withSpinner(reactableOutput("tabela_col"), type = 4, color = VINHO)
      ),
      column(
        4,
        box(
          title = div(class = "cartao-cab", "Situação no DataJud",
                      ajuda("Da carteira, com os filtros de banco e tribunal: quantos processos têm cadastro no DataJud.")),
          width = NULL,
          uiOutput("situacao_col")
        ),
        box(
          title = "Como atualizar", width = NULL,
          p(class = "small", "Da raiz do repositório:"),
          tags$pre(class = "comando", "Rscript coleta/juridico/coletar_juridico.R 30 40"),
          p(class = "small mb-1", tags$code("30"), " dias de comunicações no DJEN; ", tags$code("40"),
            " processos por banco, no máximo. 3º e 4º (opcionais): um banco (razão social) e um tribunal, para ensaio."),
          p(class = "small mb-1", "A coleta é incremental:"),
          tags$ol(
            class = "small ps-3 mb-0",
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
