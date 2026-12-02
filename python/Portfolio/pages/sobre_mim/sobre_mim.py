import faicons as fa
from shiny import ui


def sobre_mim(input, output, session):

    # DADOS ------------------------------------------------------------------

    link_github = "https://github.com/biuspoly"
    link_linkedin = "https://www.linkedin.com/in/marlon-hesly/"

    # Texto de apresentação: um item por parágrafo
    apresentacao = [
        "Sou estatístico pela UFPE e trabalho há cinco anos com dados. Hoje sou analista de dados num grupo de distribuidoras de bebidas com 11 revendas, onde desenvolvo os painéis das áreas comercial, logística, financeira e fiscal.",
        "Comecei com Power BI e passei a construir os painéis como aplicações em Shiny, primeiro em R e hoje em Python. Assim, além de mostrar o dado, eles conferem notas, conciliam extratos e gravam no ERP. Também cuido dos pipelines que trazem os dados do ERP toda madrugada.",
        "Antes, passei pelo TRF5, onde apliquei gráficos de controle estatístico aos indicadores de eficiência (meu TCC), pela consultoria estatística para pesquisas acadêmicas e pelo BI numa indústria de cosméticos.",
    ]

    # Números (no R: valueBox)
    numeros = [
        {"valor": "5 anos", "descricao": "trabalhando com dados", "icone": "chart-line", "cor": "primary"},
        {"valor": "+25", "descricao": "painéis em uso pelas equipes", "icone": "gauge-high", "cor": "info"},
        {"valor": "5", "descricao": "aplicações em R Shiny criadas do zero", "icone": "r-project", "cor": "success"},
        {"valor": "9", "descricao": "aplicações em Shiny for Python em produção", "icone": "python", "cor": "warning"},
    ]

    # Trajetória: do mais recente ao mais antigo
    trajetoria = [
        {
            "periodo": "fev/2025 – atual",
            "titulo": "Analista de Dados · Meggal",
            "texto": "Plataforma de BI das 11 revendas em R Shiny e, desde 2026, em Shiny for Python: painéis, pipelines do ERP e as áreas financeira e fiscal.",
            "icone": "briefcase",
            "cor": "primary",
        },
        {
            "periodo": "jul/2023 – jan/2025",
            "titulo": "Analista de Redes e de Comunicação de Dados · Hair Fly Cosméticos",
            "texto": "Painéis em Power BI (DAX), relatórios em R e Excel e consultas SQL no Oracle.",
            "icone": "briefcase",
            "cor": "info",
        },
        {
            "periodo": "jan/2023 – set/2023",
            "titulo": "Consultoria estatística · Autônomo",
            "texto": "Análise estatística para TCCs e dissertações: escolha dos testes, execução em R e interpretação.",
            "icone": "user-graduate",
            "cor": "teal",
        },
        {
            "periodo": "jun/2021 – dez/2022",
            "titulo": "Estagiário de Estatística · TRF5",
            "texto": "Indicadores de desempenho judicial, relatórios em R e painéis em Qlik Sense; gráficos de controle nos indicadores de eficiência.",
            "icone": "scale-balanced",
            "cor": "success",
        },
        {
            "periodo": "2016 – 2022",
            "titulo": "Bacharelado em Estatística · UFPE",
            "texto": "Trabalho de conclusão sobre gráficos de controle nos indicadores do TRF5, publicado no repositório da UFPE.",
            "icone": "graduation-cap",
            "cor": "warning",
        },
    ]

    # Competências: um grupo por item
    competencias = [
        {"grupo": "Linguagens", "itens": ["R", "SQL", "Python", "DAX"], "cor": "primary"},
        {
            "grupo": "Estatística",
            "itens": [
                "Controle estatístico de processo",
                "Testes de hipótese",
                "Séries temporais",
                "Análise exploratória",
            ],
            "cor": "success",
        },
        {
            "grupo": "BI e visualização",
            "itens": ["Power BI", "Qlik Sense", "ggplot2", "Plotly", "ECharts", "Leaflet", "Excel"],
            "cor": "warning",
        },
        {
            "grupo": "Dados",
            "itens": ["MySQL", "Oracle", "DuckDB", "Parquet", "tidyverse", "Polars", "pandas"],
            "cor": "info",
        },
        {
            "grupo": "Aplicações",
            "itens": ["R Shiny", "Shiny for Python", "shinyMobile", "AppSheet", "Power Apps"],
            "cor": "secondary",
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------

    perfil = ui.card(
        ui.div(
            ui.div("MH", class_="perfil-avatar"),
            ui.h4("Marlon Hesly", class_="mb-1"),
            ui.p("Analista de Dados · Estatístico (UFPE)", class_="text-muted mb-1"),
            ui.p(fa.icon_svg("location-dot"), " Recife/PE", class_="text-muted"),
            ui.div(
                ui.a(
                    fa.icon_svg("linkedin"),
                    " LinkedIn",
                    href=link_linkedin,
                    target="_blank",
                    class_="btn btn-primary btn-sm",
                ),
                ui.a(
                    fa.icon_svg("github"),
                    " GitHub",
                    href=link_github,
                    target="_blank",
                    class_="btn btn-secondary btn-sm",
                ),
                class_="perfil-links",
            ),
            class_="perfil",
        ),
        ui.hr(),
        ui.h6("Formação", class_="text-uppercase text-muted"),
        ui.p(ui.strong("Bacharelado em Estatística"), ui.br(), "Universidade Federal de Pernambuco (UFPE), 2022"),
        ui.p(
            ui.strong("Técnico em Programação de Jogos Digitais"),
            ui.br(),
            "Faculdade Joaquim Nabuco, 2015",
            class_="mb-0",
        ),
        class_="card-sobre borda-primary",
    )

    quem_sou = ui.card(
        ui.card_header("Quem sou"),
        *[ui.p(paragrafo, class_="texto-sobre") for paragrafo in apresentacao],
        ui.div(
            ui.p(
                "Para conversar sobre dados, projetos ou oportunidades, fale comigo pelo ",
                ui.a("LinkedIn", href=link_linkedin, target="_blank"),
                ".",
                class_="mb-0",
            ),
            class_="callout-info",
        ),
        class_="card-sobre borda-primary",
    )

    caixas_numeros = [
        ui.value_box(
            numero["descricao"],
            numero["valor"],
            showcase=fa.icon_svg(numero["icone"]),
            theme=numero["cor"],
        )
        for numero in numeros
    ]

    linha_do_tempo = ui.card(
        ui.card_header("Trajetória"),
        ui.div(
            *[
                ui.div(
                    ui.div(fa.icon_svg(item["icone"]), class_=f"tl-icone bg-{item['cor']}"),
                    ui.div(
                        ui.div(
                            ui.span(item["titulo"], class_="tl-titulo"),
                            ui.span(fa.icon_svg("clock", "regular"), " ", item["periodo"], class_="tl-periodo"),
                            class_="tl-cabecalho",
                        ),
                        ui.p(item["texto"], class_="mb-0"),
                        class_="tl-conteudo",
                    ),
                    class_="tl-item",
                )
                for item in trajetoria
            ],
            class_="linha-do-tempo",
        ),
        class_="card-sobre borda-primary",
    )

    quadro_competencias = ui.card(
        ui.card_header("Competências"),
        *[
            ui.div(
                ui.h6(grupo["grupo"], class_="text-uppercase text-muted"),
                ui.div(
                    *[ui.span(item, class_=f"badge text-bg-{grupo['cor']}") for item in grupo["itens"]],
                    class_="d-flex flex-wrap gap-1",
                ),
                class_="grupo-competencias",
            )
            for grupo in competencias
        ],
        class_="card-sobre borda-primary",
    )

    return ui.div(
        ui.h2("Sobre Mim", class_="mb-3"),
        ui.layout_columns(perfil, quem_sou, col_widths={"sm": 12, "lg": (4, 8)}, fill=False),
        ui.layout_columns(*caixas_numeros, col_widths={"sm": 12, "md": 6, "xl": 3}, fill=False),
        ui.layout_columns(linha_do_tempo, quadro_competencias, col_widths={"sm": 12, "lg": (7, 5)}, fill=False),
        class_="container py-4",
    )
