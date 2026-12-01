from shiny import ui

from core.card_projeto import card_projeto, grade_projetos


def engenharia_dados(input, output, session):

    # DADOS ------------------------------------------------------------------

    # Etapas do processo (faixa antes dos cards)
    etapas = [
        {"titulo": "Fontes", "descricao": "ERP, MySQL e APIs.", "icone": "database", "cor": "primary"},
        {"titulo": "Extração", "descricao": "Camada bruta.", "icone": "download", "cor": "purple"},
        {"titulo": "Transformação", "descricao": "Tabelas dos apps.", "icone": "gears", "cor": "teal"},
        {"titulo": "Entrega", "descricao": "Parquet para os painéis.", "icone": "table", "cor": "orange"},
    ]

    github = "https://github.com/biuspoly/"

    # Um dicionário por projeto; valores de cada versão em listas, na mesma ordem
    projetos = [
        # Pipeline de dados -----------------------------------------------------
        {
            "id": "pipeline",
            "titulo": "Pipeline de dados",
            "descricao": "Rotina da madrugada que extrai do ERP, monta a camada bruta e atualiza as tabelas dos painéis.",
            "detalhes": "Duas versões. Em R (escrita sem IA): camada bruta, tabelas dos apps Shiny em R e consultas diretas ao ERP. Em Python (com ajuda do Claude): orquestração com Prefect, camada bruta, camada intermediária e os Parquet dos apps Shiny for Python, com o aviso de prazo de comodato ao meio-dia. As duas rodam aqui sobre Parquet fictício no lugar do ERP e do MySQL.",
            "logo": ["r.svg", "python.svg"],
            "cor": "info",
            "print": "prints/repo_pipeline_dados_python.png",
            "link": [github + "pipeline-dados-r", github + "pipeline-dados-python"],
            "rotulo": ["Versão R", "Versão Python"],
            "modo": ["repo", "repo"],
        },
        # Webhooks e APIs com plumber -------------------------------------------
        {
            "id": "webhooks",
            "titulo": "Webhooks e APIs com plumber",
            "descricao": "API em R que recebe webhooks (Clicksign, GitHub) e expõe consultas de veículos.",
            "detalhes": "Rotas plumber: webhook da Clicksign (contrato assinado atualiza o status do comodato), webhook do GitHub, consulta FIPE e rastreio de veículos.",
            "logo": ["r.svg"],
            "cor": "info",
            "print": "prints/repo_webhooks_plumber.png",
            "link": [github + "webhooks-plumber"],
            "rotulo": [""],
            "modo": ["repo"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    return ui.div(
        ui.h2("Engenharia de Dados"),
        grade_projetos(
            card_projeto(input, session, projetos, "pipeline"),
            card_projeto(input, session, projetos, "webhooks"),
        ),
    )
