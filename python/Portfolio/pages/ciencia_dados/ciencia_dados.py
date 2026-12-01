from shiny import ui

from core.card_projeto import card_projeto, grade_projetos


def ciencia_dados(input, output, session):

    # DADOS ------------------------------------------------------------------

    # Etapas do processo (faixa antes dos cards)
    etapas = [
        {"titulo": "Pergunta", "descricao": "Problema a responder.", "icone": "circle-question", "cor": "primary"},
        {"titulo": "Dados", "descricao": "Coleta e limpeza.", "icone": "database", "cor": "purple"},
        {"titulo": "Análise", "descricao": "Estatística e modelos.", "icone": "flask", "cor": "teal"},
        {"titulo": "Relatório", "descricao": "R Markdown e gráficos.", "icone": "file-lines", "cor": "orange"},
    ]

    # Um dicionário por projeto
    projetos = [
        # Congestionamento no TRF5 ----------------------------------------------
        {
            "id": "rmd_trf5",
            "titulo": "Taxa de congestionamento e força de trabalho no TRF5",
            "descricao": "Um breve estudo sobre taxa de congestionamento e força de trabalho no TRF5 até 2021, em R Markdown.",
            "detalhes": "Trabalho acadêmico da UFPE publicado no RPubs (rpubs.com/marlonama/1018240).",
            "logo": ["r.svg"],
            "cor": "info",
            "print": "prints/ufpe.png",
            # endereço do documento que o RPubs mostra por dentro da página dele
            "link": ["https://rstudio-pubs-static.s3.amazonaws.com/1018240_6c09a7b337324a8cbedadc9ffd9bc670.html"],
            "rotulo": [""],
            "modo": ["externo"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    return ui.div(
        ui.h2("Ciência de Dados"),
        grade_projetos(
            card_projeto(input, session, projetos, "rmd_trf5"),
        ),
    )
