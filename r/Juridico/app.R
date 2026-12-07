# Jurídico em R: a carteira de processos em que bancos são parte, nos TJs do Nordeste, pelas fontes
# públicas do CNJ com a biblioteca RJud (DataJud para cadastro e movimentos; DJEN para as comunicações).
# Escrito para o portfólio, no mesmo desenho das irmãs (Comercial, Logístico e Acessos): bs4Dash, menu
# lateral de ícones que recolhe, a marca Fictícia no topo, filtros num card no alto de cada tela e as
# páginas em pages/, carregadas na primeira vez que a aba abre.
#
# Os dados vêm dos parquets de data/, gravados por coleta/juridico/coletar_juridico.R. A tela Consulta ao
# Vivo chama o RJud::acompanhar() para um número CNJ e pode salvar o resultado na carteira (os mesmos
# parquets, no mesmo esquema da coleta). Só metadados: nada do texto das decisões nem dos advogados.

suppressPackageStartupMessages({
  library(shiny)
  library(bs4Dash)
  library(fresh)
  library(dplyr)
  library(shinyWidgets)
  library(reactable)
  library(glue)
  library(htmltools)
  library(shinycssloaders)
  library(echarts4r)
  library(nanoparquet)
})


# Diretorio ---------------------------------------------------------------
diretorio <- ""

# A consulta ao vivo precisa do RJud e de acesso às APIs do CNJ: no servidor (R local ou Posit) há; no
# Shinylive (webR, no navegador) não há o pacote, e as APIs recusam chamadas do navegador (CORS).
tem_rjud <- nzchar(system.file(package = "RJud"))

source(glue("{diretorio}pages/Dados/dados_juridico.R"), local = TRUE, encoding = "UTF-8")
source(glue("{diretorio}pages/Dados/funcoes_tela.R"), local = TRUE, encoding = "UTF-8")


# Tema --------------------------------------------------------------------
# Cores iniciais

cores_iniciais <- c("#6B1E2E", "#8E3B4C", "#FFF", "#272c30", "#fff", "#fff")

# Ordem das cores: 1- Sidebar; 2- Botoes e cabecalhos (caixas, cards); 3- Fontes (Botoes e cabecalhos)
#                 4- Fontes (Conteudo das caixas/ cards); 5- Entradas de texto; 6- background caixas

# As telas do menu: o id da aba, o nome e o ícone (os mesmos do app em Python).
telas <- list(
  id_visao_geral_jur = list(nome = "Visão Geral", icone = "chart-pie"),
  id_processos_jur = list(nome = "Processos", icone = "scale-balanced"),
  id_consulta_jur = list(nome = "Consulta ao Vivo", icone = "magnifying-glass"),
  id_coletas_jur = list(nome = "Coletas", icone = "clock-rotate-left")
)


# Caminhos static

try(addResourcePath("acomp_jur_www", "www"), silent = TRUE)


# UI + SERVER -------------------------------------------------------------
juridico_ui <- dashboardPage(
  help = NULL,
  header = dashboardHeader(
    title = dashboardBrand(title = tags$b("Fictícia"), image = "acomp_jur_www/img/marca_mini.svg", color = "secondary"),
    status = "light",
    sidebarIcon = tagList(
      tags$i(class = "fa fa-angle-left sidebar-toggle-left"),
      tags$i(class = "fa fa-angle-right sidebar-toggle-right")
    ),
    leftUi = tags$li(class = "dropdown", uiOutput("titulo_tela_ui")),
    rightUi = tags$li(class = "dropdown", uiOutput("ultima_atualizacao_ui"))
  ),
  sidebar = dashboardSidebar(
    width = 500,
    collapsed = TRUE,
    minified = TRUE,
    tags$style(".sidebar-menu {position: relative; top: 20px;}"),
    sidebarMenu(
      id = "tabs",
      menuItem(telas$id_visao_geral_jur$nome, tabName = "id_visao_geral_jur", icon = icon(telas$id_visao_geral_jur$icone), selected = TRUE),
      menuItem(telas$id_processos_jur$nome, tabName = "id_processos_jur", icon = icon(telas$id_processos_jur$icone)),
      menuItem(telas$id_consulta_jur$nome, tabName = "id_consulta_jur", icon = icon(telas$id_consulta_jur$icone)),
      menuItem(telas$id_coletas_jur$nome, tabName = "id_coletas_jur", icon = icon(telas$id_coletas_jur$icone))
    )
  ),
  body = dashboardBody(
    uiOutput("tema_dinamico"),
    includeCSS(glue("{diretorio}www/style_geral.css")),
    tabItems(
      tabItem(
        tabName = "id_visao_geral_jur",
        withSpinner(uiOutput("conteudo_visao_geral_jur"), type = 8, color = cores_iniciais[2])
      ),
      tabItem(
        tabName = "id_processos_jur",
        withSpinner(uiOutput("conteudo_processos_jur"), type = 8, color = cores_iniciais[2])
      ),
      tabItem(
        tabName = "id_consulta_jur",
        withSpinner(uiOutput("conteudo_consulta_jur"), type = 8, color = cores_iniciais[2])
      ),
      tabItem(
        tabName = "id_coletas_jur",
        withSpinner(uiOutput("conteudo_coletas_jur"), type = 8, color = cores_iniciais[2])
      )
    ),
    div(
      class = "rodape-juridico",
      "Dados públicos do DataJud (CNJ) e do Diário de Justiça Eletrônico Nacional (DJEN), coletados com o RJud. ",
      "Só metadados: sem o texto das decisões e sem nomes de advogados. Os bancos são parte nos processos; a distribuidora é fictícia."
    )
  ),
  title = "Acompanhamento jurídico"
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

  # Renderizar titulo e ultima atualizacao ----------------------------------

  output$titulo_tela_ui <- renderUI({
    tela <- telas[[input$tabs %||% "id_visao_geral_jur"]]
    tags$span(class = "titulo-tela", tags$b("Jurídico"), tags$span(class = "sep", "|"), tela$nome %||% "")
  })

  output$ultima_atualizacao_ui <- renderUI({
    hora <- dados()$atualizado_em
    tags$span(
      class = "ultima-atualizacao",
      icon("clock"),
      paste0("Atualizado em: ", if (is.na(hora)) "-" else format(hora, "%d/%m/%Y %H:%M"))
    )
  })

  # Carregar páginas separadas ---------------------------------------------
  # Cada página é carregada (source) na primeira vez que a aba abre, como no Comercial.

  source(glue("{diretorio}pages/lazy_loader.R"), local = TRUE, encoding = "UTF-8")
  setup_lazy_modules(output, diretorio, environment())

  # Tema ---------------------------------------------------------------------

  criar_tema <- function(cores_valor) {
    create_theme(
      bs4dash_vars(
        navbar_light_color = cores_valor[3],
        navbar_light_active_color = cores_valor[3],
        navbar_light_hover_color = cores_valor[3],
        card_bg = cores_valor[6]
      ),
      bs4dash_yiq(
        contrasted_threshold = 10,
        text_dark = cores_valor[3],
        text_light = cores_valor[3]
      ),
      bs4dash_layout(
        main_bg = cores_valor[6],
        sidebar_width = "220px"
      ),
      bs4dash_sidebar_light(
        bg = cores_valor[1],
        color = cores_valor[3],
        hover_color = cores_valor[3],
        submenu_color = cores_valor[3],
        submenu_hover_color = cores_valor[3],
        submenu_bg = cores_valor[1],
        submenu_active_bg = cores_valor[2]
      ),
      bs4dash_status(
        primary = cores_valor[2],
        light = cores_valor[1],
        secondary = cores_valor[1],
        warning = DOURADO
      ),
      bs4dash_color(
        gray_900 = cores_valor[4],
        white = cores_valor[5]
      )
    )
  }

  output$tema_dinamico <- renderUI({
    use_theme(criar_tema(cores_iniciais))
  })
}

# Executar app
shinyApp(juridico_ui, juridico_server)
