# Consulta ao Vivo: um número CNJ no RJud::acompanhar() (DataJud + DJEN), com o resultado na tela e o
# botão para salvar na carteira (os mesmos parquets da coleta, só com metadados).

pag_consulta <- function() {

  d0 <- isolate(dados())
  cabecalho <- cabecalho_tela("Consulta ao vivo", "Um processo pelo número CNJ, direto no DataJud e no DJEN, com o botão para levá-lo à carteira.")

  # Sem o RJud (Shinylive), a tela só explica onde a consulta funciona.
  if (!tem_rjud) {
    return(tagList(
      cabecalho,
      fluidRow(box(
        width = 12, title = "Disponível só no servidor",
        p("A consulta ao vivo usa a biblioteca RJud e as APIs públicas do CNJ, que só respondem a um servidor:",
          " ela funciona no app em R rodando no servidor (Posit), não no navegador."),
        p(class = "small text-muted mb-0", "As outras telas mostram a carteira coletada pelo mesmo RJud.")
      ))
    ))
  }

  consulta <- reactiveVal(NULL)
  bancos_consulta <- c(TODOS_BANCOS, setdiff(bancos_da_base(d0$processos), TODOS_BANCOS))

  # A lista da carteira começa com uma opção vazia: num select simples o navegador marca a primeira opção,
  # e o primeiro número da carteira já entrava na caixa do CNJ ao abrir a tela.
  numeros_carteira <- function(processos) c("Escolha um número..." = "", processos$numero)

  observeEvent(dados(), {
    updatePickerInput(session, "cnj_carteira", choices = numeros_carteira(dados()$processos), selected = "")
  }, ignoreInit = TRUE)

  observeEvent(input$cnj_carteira, {
    numero <- input$cnj_carteira
    req(nzchar(numero))
    updateTextInput(session, "cnj", value = numero)
    banco <- dados()$processos$banco[dados()$processos$numero == numero][1]
    if (!is.na(banco)) updatePickerInput(session, "banco_consulta", selected = banco)
  })

  # 1º passo: o navegador busca o DJEN (limitação do DJEN: só atende endereços no Brasil, e o servidor
  # publicado fica fora do país; ver pages/Dados/djen_navegador.R). O botão fica desabilitado até a volta.
  observeEvent(input$consultar, {
    digitos <- gsub("\\D", "", input$cnj %||% "")
    if (nchar(digitos) != 20) {
      consulta(list(erro_entrada = "O número CNJ tem 20 dígitos (NNNNNNN-DD.AAAA.J.TR.OOOO). Confira e tente de novo."))
      return()
    }
    shinyjs::disable("consultar")
    shinyjs::js$buscarDjen(numero = digitos)
  })

  # 2º passo: com as comunicações do navegador (ou sem elas, se ele não conseguiu), o RJud consulta o DataJud.
  observeEvent(input$djen_navegador, {
    on.exit(shinyjs::enable("consultar"))
    navegador <- input$djen_navegador
    digitos <- gsub("\\D", "", navegador$numero %||% "")
    req(nchar(digitos) == 20)
    # Número digitado que já está na carteira: o banco vem dela (para "Atualizar" não trocar o banco).
    banco <- dados()$processos$banco[match(formatar_cnj(digitos), dados()$processos$numero)]
    if (!is.na(banco)) updatePickerInput(session, "banco_consulta", selected = banco)
    resultado <- withProgress(message = "Consultando o DataJud...", detail = "às vezes leva até um minuto", value = 0.3, {
      tryCatch(
        consultar_processo(formatar_cnj(digitos), navegador),
        error = function(e) list(erro_entrada = paste("A consulta falhou:", conditionMessage(e)))
      )
    })
    # Fora da carteira, o banco vem das comunicações do DJEN: o mais citado já fica escolhido.
    if (is.na(banco) && length(resultado$bancos)) updatePickerInput(session, "banco_consulta", selected = resultado$bancos[1])
    consulta(resultado)
  })

  tabelas_consulta <- reactive({
    r <- consulta()
    req(r, is.null(r$erro_entrada))
    montar_tabelas(r, input$banco_consulta %||% BANCOS[1])
  })

  # Os bancos reconhecidos no texto das comunicações do DJEN, cada um com o seu ícone.
  bancos_achados_ui <- function(r) {
    if (!is.null(r$erros$djen) || !nrow(r$comunicacoes)) return(NULL)
    if (!length(r$bancos)) return(p(class = "small text-muted mb-2", "Nenhum banco do catálogo nas comunicações do DJEN."))
    div(class = "bancos-achados", span(class = "bancos-achados-titulo", "Bancos nas comunicações"),
        lapply(r$bancos, banco_com_selo))
  }

  output$resultado_consulta <- renderUI({
    r <- consulta()
    if (is.null(r)) {
      return(div(class = "sem-cabecalho", box(
        width = NULL,
        div(
          class = "consulta-vazia",
          div(class = "consulta-vazia-selos", lapply(BANCOS, selo_banco, tamanho = "m")),
          h5("Consulte um processo pelo número CNJ"),
          p(class = "text-muted mb-0",
            "O resultado mostra o cadastro e a linha do tempo, e pode ir para a carteira:",
            br(), "os mesmos parquets que a coleta grava, só com metadados.")
        )
      )))
    }
    if (!is.null(r$erro_entrada)) {
      return(div(class = "sem-cabecalho", box(width = NULL, div(class = "alert alert-warning mb-0", icon("triangle-exclamation"), " ", r$erro_entrada))))
    }
    tab <- tabelas_consulta()
    exibir <- tab$processo
    exibir$classe <- if (is.na(exibir$classe_datajud)) normalizar_classe(exibir$classe_djen) else exibir$classe_datajud
    tab$comunicacoes$classe <- normalizar_classe(tab$comunicacoes$classe)
    na_carteira <- r$numero %in% dados()$processos$numero
    pode_salvar <- nrow(tab$movimentos) > 0 || nrow(tab$comunicacoes) > 0

    selo_fonte <- function(nome, chave, texto) {
      erro <- !is.null(r$erros[[chave]])
      chip(paste0(nome, ": ", if (erro) "falhou" else texto), if (erro) "erro" else "ok")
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
      width = NULL, maximizable = TRUE,
      title = span(
        class = "titulo-processo",
        selo_banco(exibir$banco, "m"),
        span(class = "numero-cnj", r$numero),
        selo_fonte("DataJud", "datajud", sprintf("%s movimentos", num(nrow(tab$movimentos)))),
        selo_fonte("DJEN", "djen", sprintf("%s comunicações", num(nrow(tab$comunicacoes)))),
        span(class = "cartao-sub", sprintf("%.1f s", r$segundos))
      ),
      avisos,
      bancos_achados_ui(r),
      fluidRow(
        column(5, div(class = "secao", "Cadastro"), cadastro_ui(exibir)),
        column(7, div(class = "secao", "Linha do tempo"), linha_do_tempo_ui(tab$movimentos, tab$comunicacoes, limite = 40))
      ),
      footer = div(
        class = "d-flex flex-wrap align-items-center gap-3",
        actionButton("salvar", if (na_carteira) "Atualizar na carteira" else "Salvar na carteira",
                     icon = icon("floppy-disk"), class = "btn-primary", disabled = if (!pode_salvar) NA),
        span(class = "small text-muted",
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
  # A linha do alto é a mesma linha de filtros das outras telas, com o que a consulta pede.

  tagList(
    cabecalho,
    linha_filtros(
      textInput("cnj", "Número CNJ", placeholder = "0000000-00.0000.8.00.0000", width = "250px"),
      pickerInput("cnj_carteira", "Ou um da carteira", choices = numeros_carteira(d0$processos), selected = "", width = "240px",
                  options = pickerOptions(container = "body", size = 10, liveSearch = TRUE)),
      # O catálogo inteiro (os da coleta primeiro): a consulta reconhece o banco e já o escolhe aqui.
      pickerInput("banco_consulta", "Banco que é parte", choices = bancos_consulta, width = "220px",
                  options = pickerOptions(container = "body", size = 10, liveSearch = TRUE, noneResultsText = "Nenhum banco com {0}"),
                  choicesOpt = opcoes_bancos(bancos_consulta)),
      actionButton("consultar", "Consultar", icon = icon("magnifying-glass"), class = "btn-primary btn-consultar")
    ),
    p(class = "nota-consulta",
      icon("circle-info"), " Usa o ", tags$code("RJud::acompanhar()"),
      ": o DataJud dá o cadastro e os movimentos; o DJEN, as comunicações. O DataJud às vezes demora (até um minuto).",
      br(), tags$b("Limitação do DJEN:"), " a API dele só atende endereços no Brasil. O RJud funciona: rodando no Brasil,",
      " ele busca as duas fontes sozinho. Como o servidor deste app fica fora do país, aqui as comunicações do DJEN",
      " são buscadas pelo seu navegador."),
    uiOutput("resultado_consulta")
  )
}
