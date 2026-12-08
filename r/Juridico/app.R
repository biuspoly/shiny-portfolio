# Jurídico em R: a carteira de processos em que bancos são parte, nos TJs do Nordeste, pelas fontes
# públicas do CNJ com a biblioteca RJud (DataJud para cadastro e movimentos; DJEN para as comunicações).
# Escrito para o portfólio com o bslibdash (Bootstrap 5 sobre o bslib, com os nomes do shinydashboard):
# cabeçalho branco com a marca, menu lateral claro, uma linha de filtros no alto de cada tela e cartões de
# borda fina. As páginas ficam em pages/ e são carregadas na primeira vez que a aba abre.
#
# Os dados vêm dos parquets de data/, gravados por coleta/juridico/coletar_juridico.R. A tela Consulta ao
# Vivo chama o RJud::acompanhar() para um número CNJ e pode salvar o resultado na carteira (os mesmos
# parquets, no mesmo esquema da coleta). Só metadados: nada do texto das decisões nem dos advogados.

suppressPackageStartupMessages({
  library(shiny)
  library(dplyr)
  library(shinyWidgets)
  library(reactable)
  library(glue)
  library(htmltools)
  library(shinycssloaders)
  library(echarts4r)
  library(nanoparquet)
})

# O bslibdash entra só neste app, sem library(): ele usa os nomes do bs4Dash (box, dashboardPage, menuItem...)
# e até actionButton, column e icon, e o r/app.R roda todos os apps num processo só. Anexado, ele trocaria o
# box() do Comercial e da Vitrine (bs4Dash) e o actionButton() do shiny. Pelo mesmo motivo o bslib não é
# anexado (tooltip e popover também existem no bs4Dash).
dashboardPage <- bslibdash::dashboardPage
dashboardHeader <- bslibdash::dashboardHeader
dashboardSidebar <- bslibdash::dashboardSidebar
dashboardBody <- bslibdash::dashboardBody
sidebarMenu <- bslibdash::sidebarMenu
menuItem <- bslibdash::menuItem
tabItems <- bslibdash::tabItems
tabItem <- bslibdash::tabItem
box <- bslibdash::box


# Diretorio ---------------------------------------------------------------
diretorio <- ""

# A consulta ao vivo precisa do RJud e de acesso às APIs do CNJ: no servidor (R local ou Posit) há; no
# Shinylive (webR, no navegador) não há o pacote, e as APIs recusam chamadas do navegador (CORS).
tem_rjud <- nzchar(system.file(package = "RJud"))

source(glue("{diretorio}pages/Dados/dados_juridico.R"), local = TRUE, encoding = "UTF-8")
source(glue("{diretorio}pages/Dados/funcoes_tela.R"), local = TRUE, encoding = "UTF-8")
source(glue("{diretorio}pages/Dados/djen_navegador.R"), local = TRUE, encoding = "UTF-8")


# Tema --------------------------------------------------------------------
# O tema do bslibdash com o vinho da marca; o resto do visual está em www/style_geral.css.

tema_jur <- bslibdash::brand_bs_theme() |>
  bslib::bs_add_variables(
    primary = VINHO, warning = DOURADO, "body-bg" = "#F7F5F3", "body-color" = "#1F1A1B",
    "border-radius" = ".6rem", "font-family-sans-serif" = "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif"
  )

# As telas do menu: o id da aba, o nome e o ícone (os mesmos do app em Python).
telas <- list(
  id_visao_geral_jur = list(nome = "Visão Geral", icone = "chart-simple"),
  id_processos_jur = list(nome = "Processos", icone = "scale-balanced"),
  id_consulta_jur = list(nome = "Consulta ao Vivo", icone = "magnifying-glass"),
  id_coletas_jur = list(nome = "Coletas", icone = "clock-rotate-left")
)


# Caminhos static

try(addResourcePath("acomp_jur_www", "www"), silent = TRUE)


# UI + SERVER -------------------------------------------------------------
juridico_ui <- dashboardPage(
  title = "Acompanhamento jurídico",
  theme = tema_jur,
  header = dashboardHeader(
    title = span(class = "marca-jur", tags$img(src = "acomp_jur_www/img/marca_mini.svg", alt = ""),
                 tags$b("Fictícia"), span(class = "marca-sub", "Jurídico")),
    rightUi = uiOutput("ultima_atualizacao_ui", inline = TRUE)
  ),
  sidebar = dashboardSidebar(
    div(class = "menu-rotulo", "Jurídico"),
    sidebarMenu(
      id = "tabs",
      menuItem(telas$id_visao_geral_jur$nome, tabName = "id_visao_geral_jur", icon = icon(telas$id_visao_geral_jur$icone), selected = TRUE),
      menuItem(telas$id_processos_jur$nome, tabName = "id_processos_jur", icon = icon(telas$id_processos_jur$icone)),
      menuItem(telas$id_consulta_jur$nome, tabName = "id_consulta_jur", icon = icon(telas$id_consulta_jur$icone)),
      menuItem(telas$id_coletas_jur$nome, tabName = "id_coletas_jur", icon = icon(telas$id_coletas_jur$icone))
    )
  ),
  body = dashboardBody(
    includeCSS(glue("{diretorio}www/style_geral.css")),
    # shinyjs: a Consulta ao Vivo busca o DJEN pelo navegador (limitação do DJEN, que só atende no Brasil).
    djen_navegador_ui(),
    div(
      class = "conteudo-jur",
      tabItems(
        tabItem(tabName = "id_visao_geral_jur", withSpinner(uiOutput("conteudo_visao_geral_jur"), type = 8, color = VINHO)),
        tabItem(tabName = "id_processos_jur", withSpinner(uiOutput("conteudo_processos_jur"), type = 8, color = VINHO)),
        tabItem(tabName = "id_consulta_jur", withSpinner(uiOutput("conteudo_consulta_jur"), type = 8, color = VINHO)),
        tabItem(tabName = "id_coletas_jur", withSpinner(uiOutput("conteudo_coletas_jur"), type = 8, color = VINHO))
      ),
      div(
        class = "rodape-juridico",
        "Dados públicos do DataJud (CNJ) e do Diário de Justiça Eletrônico Nacional (DJEN), coletados com o RJud. ",
        "Só metadados: sem o texto das decisões e sem nomes de advogados. Os bancos são parte nos processos; a distribuidora é fictícia."
      )
    )
  )
)


juridico_server <- function(input, output, session) {
  # Dados -------------------------------------------------------------------
  # Um só para as quatro telas: a Consulta ao Vivo, ao salvar na carteira, soma 1 na versão e as outras
  # telas releem os parquets.

  versao <- reactiveVal(0)
  dados <- reactive({
    versao()
    ler_dados()
  })

  # Última atualização --------------------------------------------------------

  output$ultima_atualizacao_ui <- renderUI({
    hora <- dados()$atualizado_em
    span(class = "atualizado", icon("clock"),
         paste0("Atualizado em ", if (is.na(hora)) "-" else format(hora, "%d/%m/%Y %H:%M")))
  })

  # Carregar páginas separadas ---------------------------------------------
  # Cada página é carregada (source) na primeira vez que a aba abre, como no Comercial.

  source(glue("{diretorio}pages/lazy_loader.R"), local = TRUE, encoding = "UTF-8")
  setup_lazy_modules(output, diretorio, environment())
}

# Executar app
shinyApp(juridico_ui, juridico_server)
