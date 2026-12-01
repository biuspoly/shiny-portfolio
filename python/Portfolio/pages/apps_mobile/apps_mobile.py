from shiny import ui

from core.card_projeto import card_projeto, grade_projetos


def apps_mobile(input, output, session):

    # DADOS ------------------------------------------------------------------

    # Etapas do processo (faixa antes dos cards)
    etapas = [
        {"titulo": "Dados", "descricao": "Banco ou planilha.", "icone": "database", "cor": "primary"},
        {"titulo": "App", "descricao": "AppSheet, shinyMobile e Flet.", "icone": "mobile-screen", "cor": "purple"},
        {"titulo": "Uso em campo", "descricao": "Motorista na entrega.", "icone": "truck", "cor": "teal"},
        {"titulo": "Retorno", "descricao": "Status atualizado.", "icone": "rotate", "cor": "orange"},
    ]

    github = "https://github.com/biuspoly/"

    # Um dicionário por projeto; valores de cada versão em listas, na mesma ordem
    # ("#" = versão ainda sem endereço)
    projetos = [
        # Comodato do motorista -------------------------------------------------
        {
            "id": "comodato_motorista",
            "titulo": "Comodato do motorista",
            "descricao": "App para o motorista consultar, na entrega, os comodatos pendentes de assinatura.",
            "detalhes": "Três versões do mesmo app. Primeiro em AppSheet, sobre uma planilha Google que uma automação em R mantinha atualizada. Depois em R com shinyMobile (descontinuado; o código fica no repositório, com dados fictícios). A próxima é em Python com Flet, feita com ajuda do Claude.",
            "logo": ["appsheet.svg", "r.svg", "python.svg"],
            "cor": "info",
            "print": "prints/mobile_comodato_r.png",
            "link": [github + "comodato-appsheet", github + "comodato-mobile", "#"],
            "rotulo": ["AppSheet", "shinyMobile", "Flet"],
            "modo": ["repo", "repo", "em_breve"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    return ui.div(
        ui.h2("Apps e Mobile"),
        grade_projetos(
            card_projeto(input, session, projetos, "comodato_motorista"),
        ),
    )
