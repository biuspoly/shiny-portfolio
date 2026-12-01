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
        # App de entregas -------------------------------------------------------
        {
            "id": "app_entregas",
            "titulo": "App de entregas",
            "descricao": "O motorista confirma a entrega pelo celular e o status chega ao banco de dados na hora.",
            "detalhes": "Feito para encurtar o tempo entre a confirmação da entrega e o banco de dados. O app monta cards com as entregas do motorista: distância, clima no local, rota pelo Google Maps ou Waze e contato com o vendedor (telefone ou WhatsApp). O motorista marca entregue, entregue com ocorrência ou não entregue, e o app grava a data, a hora e o motivo. Primeiro em Shiny R (um dos meus primeiros apps Shiny), depois em AppSheet sobre uma planilha Google, com scripts de automação em R levando os dados ao banco da empresa. Dados fictícios. Para entrar: motor1 ou motor3 (no Shiny, a senha é igual ao login).",
            "logo": ["r.svg", "appsheet.svg"],
            "cor": "info",
            "print": "prints/mobile_entregas.png",
            "link": [
                "https://marlonufpe.shinyapps.io/entregas/",
                "https://www.appsheet.com/start/d9697071-b7a0-4d71-ae9f-a4e324abf156",
            ],
            "rotulo": ["Shiny R", "AppSheet"],
            "modo": ["app", "app"],
        },
        # Portfólio antigo ------------------------------------------------------
        {
            "id": "portfolio_antigo",
            "titulo": "Portfólio antigo",
            "descricao": "Meu portfólio anterior, como site no Wix e como app no AppSheet.",
            "detalhes": "O site no Wix renovou um portfólio mais antigo e organizou os projetos por categoria. Junto dele nasceu uma versão em app no AppSheet: um texto de apresentação leva ao menu de projetos, com os detalhes de cada um separados por categoria, e os cards são gerados a partir de uma planilha Google atualizada.",
            "logo": ["appsheet.svg"],
            "cor": "info",
            "print": "prints/mobile_portfolio_appsheet.png",
            "link": [
                "https://marlonheslypro.wixsite.com/portfolio/inicio",
                "https://www.appsheet.com/start/a5cc10cd-9090-4c3c-9883-788712d4da13",
            ],
            "rotulo": ["Site (Wix)", "App (AppSheet)"],
            "modo": ["app", "app"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    return ui.div(
        grade_projetos(
            "Apps e Mobile",
            card_projeto(input, session, projetos, "comodato_motorista"),
            card_projeto(input, session, projetos, "app_entregas"),
            card_projeto(input, session, projetos, "portfolio_antigo"),
        ),
    )
