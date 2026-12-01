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
        # TCC: gráficos de controle no TRF5 -------------------------------------
        {
            "id": "rmd_tcc",
            "titulo": "Aplicação de gráficos de controle para o monitoramento de indicadores de eficiência do Tribunal Regional Federal da 5ª Região",
            "descricao": "Meu trabalho de conclusão de curso na UFPE: gráficos de controle estatístico aplicados aos indicadores de eficiência do TRF5.",
            "detalhes": "Aplica gráficos de controle aos principais indicadores do TRF5 em tempos de pandemia e discute a leitura analítica de cada indicador e a sua importância para o tribunal. Feito inteiramente em R, das imagens ao PDF, com LaTeX dentro do R Markdown. Publicado no Repositório Institucional da UFPE.",
            "logo": ["r.svg"],
            "cor": "info",
            "print": "prints/ufpe.png",
            "link": ["docs/tcc_marlon_amaral.pdf"],  # a cópia do PDF do Repositório da UFPE
            "rotulo": ["Ver no repositório"],
            "modo": ["pdf"],
        },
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
            "modo": ["app"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    return ui.div(
        grade_projetos(
            "Ciência de Dados",
            card_projeto(input, session, projetos, "rmd_tcc"),
            card_projeto(input, session, projetos, "rmd_trf5"),
        ),
    )
