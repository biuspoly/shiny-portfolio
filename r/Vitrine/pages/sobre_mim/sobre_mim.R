sobre_mim = function(){

  # DADOS ------------------------------------------------------------------

  link_github   = "https://github.com/biuspoly"
  link_linkedin = "https://www.linkedin.com/in/marlon-hesly/"

  # Texto de apresentação: um item por parágrafo
  apresentacao = c(
    "Sou estatístico pela UFPE e trabalho há cinco anos com dados. Hoje sou analista de dados num grupo de distribuidoras de bebidas com 11 revendas, onde desenvolvo os painéis das áreas comercial, logística, financeira e fiscal.",
    "Comecei com Power BI e passei a construir os painéis como aplicações em Shiny, primeiro em R e hoje em Python. Assim, além de mostrar o dado, eles conferem notas, conciliam extratos e gravam no ERP. Também cuido dos pipelines que trazem os dados do ERP toda madrugada.",
    "Antes, passei pelo TRF5, onde apliquei gráficos de controle estatístico aos indicadores de eficiência (meu TCC), pela consultoria estatística para pesquisas acadêmicas e pelo BI numa indústria de cosméticos."
  )

  # Números (valueBox)
  numeros = data.frame(
    valor     = c("5 anos", "+25", "5", "9"),
    descricao = c("trabalhando com dados", "painéis em uso pelas equipes", "aplicações em R Shiny criadas do zero", "aplicações em Shiny for Python em produção"),
    icone     = c("chart-line", "gauge-high", "r-project", "python"),
    cor       = c("primary", "info", "success", "warning")
  )

  # Trajetória: do mais recente ao mais antigo
  trajetoria = data.frame(
    periodo = c("fev/2025 – atual", "jul/2023 – jan/2025", "jan/2023 – set/2023", "jun/2021 – dez/2022", "2016 – 2022"),
    titulo  = c("Analista de Dados · Meggal", "Analista de Redes e de Comunicação de Dados · Hair Fly Cosméticos", "Consultoria estatística · Autônomo", "Estagiário de Estatística · TRF5", "Bacharelado em Estatística · UFPE"),
    texto   = c(
      "Plataforma de BI das 11 revendas em R Shiny e, desde 2026, em Shiny for Python: painéis, pipelines do ERP e as áreas financeira e fiscal.",
      "Painéis em Power BI (DAX), relatórios em R e Excel e consultas SQL no Oracle.",
      "Análise estatística para TCCs e dissertações: escolha dos testes, execução em R e interpretação.",
      "Indicadores de desempenho judicial, relatórios em R e painéis em Qlik Sense; gráficos de controle nos indicadores de eficiência.",
      "Trabalho de conclusão sobre gráficos de controle nos indicadores do TRF5, publicado no repositório da UFPE."
    ),
    icone   = c("briefcase", "briefcase", "user-graduate", "scale-balanced", "graduation-cap"),
    cor     = c("primary", "info", "teal", "success", "warning")
  )

  # Competências: um grupo por linha, itens separados por ";"
  competencias = data.frame(
    grupo = c("Linguagens", "Estatística", "BI e visualização", "Dados", "Aplicações"),
    itens = c(
      "R;SQL;Python;DAX",
      "Controle estatístico de processo;Testes de hipótese;Séries temporais;Análise exploratória",
      "Power BI;Qlik Sense;ggplot2;Plotly;ECharts;Leaflet;Excel",
      "MySQL;Oracle;DuckDB;Parquet;tidyverse;Polars;pandas",
      "R Shiny;Shiny for Python;shinyMobile;AppSheet;Power Apps"
    ),
    cor   = c("primary", "success", "warning", "info", "secondary")
  )

  # SERVER ------------------------------------------------------------------

  # UI ----------------------------------------------------------------------

  fluidPage(
    h2("Sobre Mim"),

    fluidRow(
      class = "linha-mesma-altura",

      # Cartão de perfil
      box(
        width = 4,
        status = "primary",
        headerBorder = FALSE,
        collapsible = FALSE,
        elevation = 2,
        div(
          class = "perfil",
          div(class = "perfil-avatar", "MH"),
          h4("Marlon Hesly", class = "mb-1"),
          p("Analista de Dados · Estatístico (UFPE)", class = "text-muted mb-1"),
          p(icon("location-dot"), " Recife/PE", class = "text-muted"),
          div(
            class = "perfil-links",
            actionButton(
              "bt_sobre_mim_linkedin",
              label = "LinkedIn",
              icon = icon("linkedin"),
              status = "primary",
              size = "sm",
              onclick = paste0("window.open('", link_linkedin, "', '_blank')")
            ),
            actionButton(
              "bt_sobre_mim_github",
              label = "GitHub",
              icon = icon("github"),
              status = "secondary",
              size = "sm",
              onclick = paste0("window.open('", link_github, "', '_blank')")
            )
          )
        ),
        hr(),
        h6("Formação", class = "text-uppercase text-muted"),
        p(strong("Bacharelado em Estatística"), br(), "Universidade Federal de Pernambuco (UFPE), 2022"),
        p(strong("Técnico em Programação de Jogos Digitais"), br(), "Faculdade Joaquim Nabuco, 2015", class = "mb-0")
      ),

      # Apresentação
      box(
        width = 8,
        title = "Quem sou",
        status = "primary",
        collapsible = FALSE,
        elevation = 2,
        lapply(apresentacao, function(paragrafo) p(paragrafo, class = "texto-sobre")),
        callout(
          title = NULL,
          status = "info",
          width = 12,
          elevation = 0,
          p(
            "Para conversar sobre dados, projetos ou oportunidades, fale comigo pelo ",
            a("LinkedIn", href = link_linkedin, target = "_blank", .noWS = "after"),
            ".",
            class = "mb-0"
          )
        )
      )
    ),

    # Números
    fluidRow(
      class = "linha-mesma-altura",
      lapply(seq_len(nrow(numeros)), function(i) {
        valueBox(
          value = h4(numeros$valor[i], class = "mb-0"),
          subtitle = numeros$descricao[i],
          icon = icon(numeros$icone[i]),
          color = numeros$cor[i],
          width = 3,
          elevation = 2
        )
      })
    ),

    fluidRow(
      class = "linha-mesma-altura",

      # Trajetória
      box(
        width = 7,
        title = "Trajetória",
        status = "primary",
        collapsible = FALSE,
        elevation = 2,
        timelineBlock(
          width = 12,
          reversed = FALSE,
          lapply(seq_len(nrow(trajetoria)), function(i) {
            timelineItem(
              title = trajetoria$titulo[i],
              icon = icon(trajetoria$icone[i]),
              color = trajetoria$cor[i],
              time = trajetoria$periodo[i],
              border = FALSE,
              trajetoria$texto[i]
            )
          }),
          timelineStart(color = "secondary")
        )
      ),

      # Competências
      box(
        width = 5,
        title = "Competências",
        status = "primary",
        collapsible = FALSE,
        elevation = 2,
        lapply(seq_len(nrow(competencias)), function(i) {
          div(
            class = "grupo-competencias",
            h6(competencias$grupo[i], class = "text-uppercase text-muted"),
            lapply(strsplit(competencias$itens[i], ";")[[1]], function(item) {
              dashboardBadge(item, color = competencias$cor[i])
            })
          )
        })
      )
    )
  )

}
