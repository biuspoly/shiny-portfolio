# Consulta ao Vivo: um número CNJ no RJud::acompanhar() (DataJud + DJEN), com o resultado na tela e o
# botão para salvar na carteira (os mesmos parquets da coleta, só com metadados).

pag_consulta <- function() {

  d0 <- isolate(dados())

  # Sem o RJud (Shinylive), a tela só explica onde a consulta funciona.
  if (!tem_rjud) {
    return(fluidPage(fluidRow(
      box(
        width = 12, status = "primary", collapsible = FALSE, title = "Consulta ao vivo",
        p("A consulta ao vivo usa a biblioteca RJud e as APIs públicas do CNJ, que só respondem a um servidor:",
          " ela funciona no app em R rodando no servidor (Posit), não no navegador."),
        p(class = "small text-muted mb-0", "As outras telas mostram a carteira coletada pelo mesmo RJud.")
      )
    )))
  }

  consulta <- reactiveVal(NULL)

  observeEvent(dados(), {
    updatePickerInput(session, "cnj_carteira", choices = dados()$processos$numero, selected = character(0))
  }, ignoreInit = TRUE)

  observeEvent(input$cnj_carteira, {
    numero <- input$cnj_carteira
    req(nzchar(numero))
    updateTextInput(session, "cnj", value = numero)
    banco <- dados()$processos$banco[dados()$processos$numero == numero][1]
    if (!is.na(banco)) updatePickerInput(session, "banco_consulta", selected = banco)
  })

  observeEvent(input$consultar, {
    digitos <- gsub("\\D", "", input$cnj %||% "")
    if (nchar(digitos) != 20) {
      consulta(list(erro_entrada = "O número CNJ tem 20 dígitos (NNNNNNN-DD.AAAA.J.TR.OOOO). Confira e tente de novo."))
      return()
    }
    # Número digitado que já está na carteira: o banco vem dela (para "Atualizar" não trocar o banco).
    banco <- dados()$processos$banco[match(formatar_cnj(digitos), dados()$processos$numero)]
    if (!is.na(banco)) updatePickerInput(session, "banco_consulta", selected = banco)
    resultado <- withProgress(message = "Consultando o DataJud e o DJEN...", detail = "o DataJud às vezes leva até um minuto", value = 0.3, {
      tryCatch(
        consultar_processo(formatar_cnj(digitos)),
        error = function(e) list(erro_entrada = paste("A consulta falhou:", conditionMessage(e)))
      )
    })
    consulta(resultado)
  })

  tabelas_consulta <- reactive({
    r <- consulta()
    req(r, is.null(r$erro_entrada))
    montar_tabelas(r, input$banco_consulta %||% BANCOS[1])
  })

  output$resultado_consulta <- renderUI({
    r <- consulta()
    if (is.null(r)) {
      return(box(
        width = NULL, collapsible = FALSE, headerBorder = FALSE, title = NULL,
        div(
          class = "consulta-vazia",
          div(class = "consulta-vazia-selos", lapply(BANCOS, selo_banco, tamanho = "m")),
          h5("Consulte um processo pelo número CNJ"),
          p(class = "text-muted mb-0",
            "O resultado mostra o cadastro e a linha do tempo, e pode ir para a carteira:",
            br(), "os mesmos parquets que a coleta grava, só com metadados.")
        )
      ))
    }
    if (!is.null(r$erro_entrada)) {
      return(box(width = NULL, collapsible = FALSE, headerBorder = FALSE, title = NULL,
                 div(class = "alert alert-warning mb-0", icon("triangle-exclamation"), " ", r$erro_entrada)))
    }
    tab <- tabelas_consulta()
    exibir <- tab$processo
    exibir$classe <- if (is.na(exibir$classe_datajud)) normalizar_classe(exibir$classe_djen) else exibir$classe_datajud
    tab$comunicacoes$classe <- normalizar_classe(tab$comunicacoes$classe)
    na_carteira <- r$numero %in% dados()$processos$numero
    pode_salvar <- nrow(tab$movimentos) > 0 || nrow(tab$comunicacoes) > 0

    selo_fonte <- function(nome, chave, texto) {
      erro <- !is.null(r$erros[[chave]])
      span(class = paste("selo-fonte", if (erro) "erro"), icon(if (erro) "circle-xmark" else "circle-check"),
           paste0(nome, ": ", if (erro) "falhou" else texto))
    }
    avisos <- c(
      lapply(names(r$erros), function(fonte) {
        div(class = "alert alert-warning py-2 mb-2", icon("triangle-exclamation"), " ", mensagem_amigavel(fonte, r$erros[[fonte]]))
      }),
      if (is.null(r$erros$datajud) && !nrow(tab$movimentos)) {
        list(div(class = "alert alert-info py-2 mb-2", icon("circle-info"), " ",
                 "O DataJud não tem este número (processo em sigilo, ou o tribunal ainda não enviou)."))
      },
      if (is.null(r$erros$djen) && !nrow(tab$comunicacoes)) {
        list(div(class = "alert alert-info py-2 mb-2", icon("circle-info"), " ", "Nenhuma comunicação no DJEN para este número."))
      }
    )

    box(
      width = NULL, status = "primary", collapsible = FALSE, maximizable = TRUE,
      title = span(
        class = "titulo-processo",
        selo_banco(exibir$banco, "m"),
        span(class = "numero-cnj", r$numero),
        selo_fonte("DataJud", "datajud", sprintf("%s movimentos", num(nrow(tab$movimentos)))),
        selo_fonte("DJEN", "djen", sprintf("%s comunicações", num(nrow(tab$comunicacoes)))),
        span(class = "titulo-resumo", sprintf("%.1f s", r$segundos))
      ),
      avisos,
      fluidRow(
        column(5, h6(class = "titulo-secao", "Cadastro"), cadastro_ui(exibir)),
        column(7, h6(class = "titulo-secao", "Linha do tempo"), linha_do_tempo_ui(tab$movimentos, tab$comunicacoes, limite = 40))
      ),
      footer = div(
        class = "d-flex flex-wrap align-items-center",
        actionButton("salvar", if (na_carteira) "Atualizar na carteira" else "Salvar na carteira",
                     icon = icon("floppy-disk"), status = "primary", disabled = if (!pode_salvar) NA),
        span(class = "small text-muted ml-3",
             if (isTRUE(r$salvo)) paste("Salvo às", format(r$salvo_em, "%H:%M:%S"), "em data/*.parquet.")
             else "Grava só metadados nos parquets da carteira (processos, comunicações e movimentos).")
      )
    )
  })

  observeEvent(input$salvar, {
    r <- consulta()
    req(r, is.null(r$erro_entrada))
    gravou <- tryCatch({
      salvar_na_carteira(tabelas_consulta(), r)
      TRUE
    }, error = function(e) {
      showNotification(paste("Não consegui gravar na carteira:", conditionMessage(e)), type = "error", duration = 8)
      FALSE
    })
    if (gravou) {
      r$salvo <- TRUE
      r$salvo_em <- Sys.time()
      consulta(r)
      versao(versao() + 1)
      showNotification(sprintf("%s salvo na carteira (%s).", r$numero, input$banco_consulta), type = "message")
    }
  })

  # UI -------------------------------------------------------------------------
  # O card do alto é o mesmo card de filtros das outras telas, com o que a consulta pede.

  fluidPage(
    fluidRow(
      box(
        id = "box_con_filtro", width = 12, status = "primary", collapsible = FALSE,
        title = fluidRow(
          column(3, textInput("cnj", "Número CNJ", placeholder = "0000000-00.0000.8.00.0000", width = "100%")),
          column(3, pickerInput("cnj_carteira", "Ou um da carteira", choices = d0$processos$numero, selected = character(0),
                                options = pickerOptions(container = "body", size = 10, liveSearch = TRUE, title = "Escolha um número..."))),
          column(3, pickerInput("banco_consulta", "Banco que é parte", choices = BANCOS,
                                options = pickerOptions(container = "body"), choicesOpt = opcoes_bancos())),
          # Rótulo curto (o longo quebrava em duas linhas em telas menores) e o botão no pé da coluna.
          column(3, class = "coluna-botao",
                 actionButton("consultar", "Consultar DataJud + DJEN", icon = icon("magnifying-glass"),
                              status = "primary", width = "100%"))
        ),
        # A nota no rodapé do card (solta, ela ficava sobre o plano de fundo, fora de qualquer caixa).
        footer = p(class = "nota-consulta mb-0",
                   icon("circle-info"), " Usa o ", tags$code("RJud::acompanhar()"),
                   ": o DataJud dá o cadastro e os movimentos; o DJEN, as comunicações. ",
                   "O DataJud às vezes demora (até um minuto) ou limita os pedidos.")
      ),
      column(12, uiOutput("resultado_consulta"))
    )
  )
}
