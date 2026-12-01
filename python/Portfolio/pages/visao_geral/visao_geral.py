from shiny import reactive, ui


def visao_geral(input, output, session):

    # DADOS ------------------------------------------------------------------

    github = "https://github.com/biuspoly/"
    site_portfolio = "https://biuspoly.github.io/Shiny-Python-Portifolio/"

    # Apresentação (no R: callout)
    apresentacao = {
        "titulo": "Marlon Hesly",
        "subtitulo": "Análise de dados · Estatística · Ciência de dados",
        "texto": "Painéis, pipelines, automações e aplicações com dados, em R e Python.",
    }

    # Áreas: cada bloco abre a seção do menu (no R: infoBox)
    areas = [
        {
            "titulo": "Análise de Dados",
            "valor": "Painéis em Shiny R e Python",
            "icone": "chart-column",
            "cor": "primary",
            "aba": "id_analise_dados_gestao",
        },
        {
            "titulo": "Ciência de Dados",
            "valor": "Estatística e modelagem",
            "icone": "flask",
            "cor": "teal",
            "aba": "id_ciencia_dados",
        },
        {
            "titulo": "Engenharia de Dados",
            "valor": "Pipelines e APIs",
            "icone": "diagram-project",
            "cor": "indigo",
            "aba": "id_engenharia_dados",
        },
        {
            "titulo": "Automações",
            "valor": "R, Python e AppSheet",
            "icone": "gears",
            "cor": "purple",
            "aba": "id_automacoes",
        },
        {
            "titulo": "Apps e Mobile",
            "valor": "Aplicações no celular",
            "icone": "mobile-screen",
            "cor": "orange",
            "aba": "id_apps_mobile",
        },
        {
            "titulo": "Dev & Open Source",
            "valor": "Pacotes e projetos abertos",
            "icone": "code",
            "cor": "navy",
            "aba": "id_dev_open_source_pacotes",
        },
    ]

    # Projetos em destaque: um dicionário por card
    destaques = [
        # Acompanhamento Comercial ----------------------------------------------
        {
            "id": "comercial_py",
            "titulo": "Acompanhamento Comercial",
            "descricao": "Diário de vendas, curva ABC de clientes e mapa comercial.",
            "selos": ["Shiny Python", "Polars"],
            "cor": "primary",
            "print": "prints/shiny_py_comercial.webp",
            "link": site_portfolio + "comercial/",
            "modo": "app",
        },
        # Acompanhamento Logístico ----------------------------------------------
        {
            "id": "logistico_r",
            "titulo": "Acompanhamento Logístico",
            "descricao": "Frota, planilha de entregas, devoluções e comodato, na versão original em R.",
            "selos": ["Shiny R", "DuckDB"],
            "cor": "info",
            "print": "prints/shiny_r_logistico.webp",
            "link": site_portfolio + "r/logistico/",
            "modo": "app",
        },
        # Congestionamento no TRF5 ----------------------------------------------
        {
            "id": "trf5",
            "titulo": "Congestionamento no TRF5",
            "descricao": "Estudo de taxa de congestionamento e força de trabalho até 2021.",
            "selos": ["R Markdown", "Estatística"],
            "cor": "success",
            "print": "prints/ufpe.png",
            "link": "https://rstudio-pubs-static.s3.amazonaws.com/1018240_6c09a7b337324a8cbedadc9ffd9bc670.html",
            "modo": "externo",
        },
        # Pipelines de dados ----------------------------------------------------
        {
            "id": "pipelines",
            "titulo": "Pipelines de dados",
            "descricao": "Extração do ERP, camada bruta e tabelas dos apps, rodando de madrugada.",
            "selos": ["R", "Python"],
            "cor": "warning",
            "print": "prints/repo_pipeline_dados_python.png",
            "link": github + "pipeline-dados-python",
            "modo": "repo",
        },
        # Comodato Mobile -------------------------------------------------------
        {
            "id": "comodato_mobile",
            "titulo": "Comodato Mobile",
            "descricao": "App do motorista para consultar comodatos pendentes de assinatura.",
            "selos": ["shinyMobile"],
            "cor": "info",
            "print": "prints/mobile_comodato_r.png",
            "link": github + "comodato-mobile",
            "modo": "repo",
        },
        # RNFe ------------------------------------------------------------------
        {
            "id": "rnfe",
            "titulo": "RNFe",
            "descricao": "Documentos fiscais eletrônicos em R: XML, assinatura, SEFAZ e PDFs.",
            "selos": ["Pacote R"],
            "cor": "primary",
            "print": "prints/repo_rnfe.png",
            "link": github + "RNFe",
            "modo": "repo",
        },
    ]

    # Próximos projetos (no R: callout)
    proximos = "Painéis em Power BI e Excel, o app do motorista em Python (Flet) e o jogo Rivals Avenue, na Godot."

    # SERVER ------------------------------------------------------------------

    # Botão "Sobre mim" leva para a aba Sobre Mim
    @reactive.effect
    @reactive.event(input.bt_visao_geral_sobre_mim)
    def _():
        ui.update_navset("tabs", selected="id_sobre_mim", session=session)

    # UI ----------------------------------------------------------------------
    # TODO: apresentação + botão "Sobre mim", blocos das áreas, cards de destaque e próximos projetos

    return ui.div(
        ui.h2("Meu portfólio"),
    )
