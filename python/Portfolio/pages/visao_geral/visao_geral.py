import faicons as fa
from shiny import reactive, ui

from core.card_destaque import card_destaque


def visao_geral(input, output, session):

    # DADOS ------------------------------------------------------------------

    github = "https://github.com/biuspoly/"
    # Apps no Posit Connect Cloud
    posit_r = "https://01a2190a-f130-f119-72e4-d16f0322add0.share.connect.posit.cloud/"
    posit_py = "https://01a2190b-b942-a96c-d03c-a67adef5d830.share.connect.posit.cloud/"

    # Apresentação (no R: callout)
    apresentacao = {
        "titulo": "Marlon Hesly",
        "subtitulo": "Análise de dados · Estatística · Ciência de dados",
        "texto": "Estatístico pela UFPE e analista de dados. Painéis, pipelines e automações em R e Python, com dados reais de operação.",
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
            "link": posit_py + "comercial/",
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
            "link": posit_r + "?painel=logistico",
            "modo": "app",
        },
        # TCC: gráficos de controle no TRF5 -------------------------------------
        {
            "id": "tcc",
            "titulo": "TCC: gráficos de controle no TRF5",
            "descricao": "Gráficos de controle nos indicadores de eficiência do TRF5.",
            "selos": ["Estatística", "R Markdown"],
            "cor": "success",
            "print": "prints/ufpe.png",
            "link": "docs/tcc_marlon_amaral.pdf",  # a cópia do PDF do Repositório da UFPE
            "modo": "pdf",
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

    # Cada bloco de área leva à aba dele
    def ligar_area(area):
        @reactive.effect
        @reactive.event(input[f"bt_area_{area['aba']}"])
        def _():
            ui.update_navset("tabs", selected=area["aba"], session=session)

    for area in areas:
        ligar_area(area)

    # UI ----------------------------------------------------------------------

    cartao_apresentacao = ui.card(
        ui.div(
            ui.div(
                ui.h4(apresentacao["titulo"], class_="mb-1"),
                ui.h6(apresentacao["subtitulo"], class_="text-muted"),
                ui.p(apresentacao["texto"], class_="mb-0"),
            ),
            ui.input_action_button(
                "bt_visao_geral_sobre_mim", "Sobre mim", icon=fa.icon_svg("user"), class_="btn-primary"
            ),
            class_="apresentacao",
        ),
        class_="callout-card",
    )

    # No R: infoBox. Aqui, ui.value_box com o quadrado colorido do ícone à esquerda.
    blocos_areas = [
        ui.value_box(
            area["titulo"],
            area["valor"],
            # o botão cobre o bloco inteiro (stretched-link): clicar em qualquer ponto abre a aba
            ui.input_action_button(f"bt_area_{area['aba']}", area["titulo"], class_="stretched-link area-botao"),
            showcase=ui.div(fa.icon_svg(area["icone"]), class_=f"area-icone bg-{area['cor']}"),
            # largura fixa: sem ela, o espaço do ícone cresce com a tela e o ícone estoura o quadrado
            showcase_layout=ui.showcase_left_center(width="5rem", max_height="4rem"),
            class_="area-bloco",
        )
        for area in areas
    ]

    return ui.div(
        ui.h2("Meu portfólio", class_="mb-3"),
        cartao_apresentacao,
        ui.layout_columns(*blocos_areas, col_widths={"sm": 12, "md": 6, "lg": 4}, gap="1rem", fill=False),
        ui.h3("Projetos em destaque", class_="mt-4 mb-3"),
        ui.layout_columns(
            *[card_destaque(input, session, destaques, projeto["id"]) for projeto in destaques],
            col_widths={"sm": 12, "md": 6, "lg": 4},
            gap="1.75rem",
            fill=False,
        ),
        ui.card(
            ui.h5(fa.icon_svg("clock"), " Próximos projetos", class_="mb-1"),
            ui.p(proximos, class_="mb-0"),
            class_="callout-card callout-warning mt-3",
        ),
        class_="container py-4",
    )
