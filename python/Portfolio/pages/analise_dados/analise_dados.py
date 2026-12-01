from shiny import ui

from core.card_projeto import card_projeto, grade_projetos


def analise_dados(input, output, session, item):

    # DADOS ------------------------------------------------------------------

    # Etapas do processo (faixa antes dos cards)
    etapas = [
        {"titulo": "Fontes", "descricao": "ERP e bancos de dados.", "icone": "database", "cor": "primary"},
        {"titulo": "Preparação", "descricao": "Parquet e regras de negócio.", "icone": "gears", "cor": "purple"},
        {"titulo": "Painel", "descricao": "Shiny, Power BI e Excel.", "icone": "chart-column", "cor": "teal"},
        {"titulo": "Decisão", "descricao": "Gestores e equipes.", "icone": "users", "cor": "orange"},
    ]

    site_portfolio = "https://biuspoly.github.io/Shiny-Python-Portifolio/"
    powerbi = "https://app.powerbi.com/view?r="

    # Painéis de gestão: o sistema da distribuidora, com as versões de cada painel
    # (Power BI, Shiny R e Shiny Python). Um dicionário por projeto; os valores de cada
    # versão (logo, link, rotulo, modo) ficam em listas, na mesma ordem.
    paineis_gestao = [
        # Acompanhamento Logístico ----------------------------------------------
        {
            "id": "logistico",
            "titulo": "Acompanhamento Logístico",
            "descricao": "Frota, comodatos, planilha de entregas e devoluções.",
            "detalhes": "Começou em Power BI (Frotas, Custos de frota e Devoluções, com dados fictícios), passou para Shiny R (bs4Dash, reactable, DuckDB) e hoje está em Shiny for Python. Frota: débitos, multas, restrições, combustível e mapa; comodatos: solicitação, travas do cliente, pedido ao ERP, documentos, recolha e distrato.",
            "logo": ["powerbi.svg", "r.svg", "python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_logistico.webp",
            "link": [
                powerbi
                + "eyJrIjoiMDg4YzVmMjctY2Q0YS00NDBlLTg3YzgtOTFjY2UzMGEyMDk4IiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9",
                powerbi
                + "eyJrIjoiZjAxNzM5MjEtODY1MS00ZWU3LWFmODctZThmNWMxYzc5YTA2IiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9",
                powerbi
                + "eyJrIjoiODEwYjBmMGYtYzQ1OC00ZTA3LTg0YzMtMTNkNDYzNzJkZjQzIiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9",
                site_portfolio + "r/logistico/",
                site_portfolio + "logistico/",
            ],
            "rotulo": ["Frotas (Power BI)", "Custos (Power BI)", "Devoluções (Power BI)", "Shiny R", "Shiny Python"],
            "modo": ["externo", "externo", "externo", "app", "app"],
        },
        # Acompanhamento Comercial ----------------------------------------------
        {
            "id": "comercial",
            "titulo": "Acompanhamento Comercial",
            "descricao": "Diário de vendas, curva ABC de clientes e mapa comercial.",
            "detalhes": "Primeiro em Shiny R e hoje em Shiny for Python. Meta, tendência, cobertura e histórico por categoria e produto; curva ABC de clientes; potencial e cobertura por município sobre a malha e a população do IBGE.",
            "logo": ["r.svg", "python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_comercial.webp",
            "link": [site_portfolio + "r/comercial/", site_portfolio + "comercial/"],
            "rotulo": ["Shiny R", "Shiny Python"],
            "modo": ["app", "app"],
        },
        # Acompanhamento Financeiro ---------------------------------------------
        {
            "id": "financeiro",
            "titulo": "Acompanhamento Financeiro",
            "descricao": "Diário financeiro, pagamentos, fluxo, empréstimos, juros e extratos.",
            "detalhes": "Saldos dos bancos, composição financeira do dia, contas a pagar com auditoria, posição com a fábrica, empréstimos entre revendas, juros e extratos bancários.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_financeiro.webp",
            "link": [site_portfolio + "financeiro/"],
            "rotulo": ["Shiny Python"],
            "modo": ["app"],
        },
        # Acompanhamento Fiscal -------------------------------------------------
        {
            "id": "fiscal",
            "titulo": "Acompanhamento Fiscal",
            "descricao": "Apuração de ICMS e PIS/COFINS e demonstrativo de faturamento em PDF.",
            "detalhes": "Apuração de ICMS com livro fiscal item a item, PIS/COFINS e demonstrativo de faturamento gerado em PDF.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_fiscal.webp",
            "link": [site_portfolio + "fiscal/"],
            "rotulo": ["Shiny Python"],
            "modo": ["app"],
        },
        # Monitoramento ---------------------------------------------------------
        {
            "id": "monitoramento",
            "titulo": "Monitoramento",
            "descricao": "Usuários conectados, erros, desempenho e rotinas, a partir da telemetria.",
            "detalhes": "Painel lido dos logs de telemetria do próprio sistema: quem está conectado, erros, tempo de resposta e execução das rotinas.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_monitoramento.webp",
            "link": [site_portfolio + "monitoramento/"],
            "rotulo": ["Shiny Python"],
            "modo": ["app"],
        },
        # Acessos ---------------------------------------------------------------
        {
            "id": "acessos",
            "titulo": "Acessos",
            "descricao": "Acesso por painel, visão geral de uso e histórico de acessos.",
            "detalhes": "Primeiro em Shiny R e hoje em Shiny for Python. Controle de acesso aos painéis: quem acessou, quando e com que frequência.",
            "logo": ["r.svg", "python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_acessos.webp",
            "link": [site_portfolio + "r/acessos/", site_portfolio + "acessos/"],
            "rotulo": ["Shiny R", "Shiny Python"],
            "modo": ["app", "app"],
        },
    ]

    # Painéis em Power BI (publicados na web; abrem em nova aba)
    paineis_powerbi = [
        # Vacinação COVID-19 (SECOGE) -------------------------------------------
        {
            "id": "pbi_secoge",
            "titulo": "Vacinação COVID-19 (SECOGE)",
            "descricao": "Doses aplicadas, reforços e cobertura vacinal contra a COVID-19.",
            "detalhes": "Dados públicos. O painel não está atualizado porque o Power BI não permite atualizar esse tipo de publicação pela API.",
            "logo": ["powerbi.svg"],
            "cor": "warning",
            "print": "prints/pbi_secoge.png",
            "link": [
                powerbi
                + "eyJrIjoiZTc3ZTc0MjItZDVjMy00MTg5LTgyMDQtZGE4NDM1Yjk5YWNhIiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9"
            ],
            "rotulo": [""],
            "modo": ["externo"],
        },
        # Dengue e Chikungunya no Recife ----------------------------------------
        {
            "id": "pbi_dengue",
            "titulo": "Dengue e Chikungunya no Recife",
            "descricao": "Notificações de dengue e chikungunya na cidade do Recife entre 2020 e 2021.",
            "detalhes": "Dados públicos. O painel não está atualizado porque o Power BI não permite atualizar esse tipo de publicação pela API.",
            "logo": ["powerbi.svg"],
            "cor": "warning",
            "print": "prints/pbi_dengue.png",
            "link": [
                powerbi
                + "eyJrIjoiY2QyMTBkMjgtZmIxZS00ZWJjLWI1NzgtNmJkOTE4YjMxNDY5IiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9"
            ],
            "rotulo": [""],
            "modo": ["externo"],
        },
        # Painel de performance -------------------------------------------------
        {
            "id": "pbi_performance",
            "titulo": "Painel de performance",
            "descricao": "Tempo das fases do pedido, faturamento, ticket médio e pedidos ao longo do tempo.",
            "detalhes": "Dados fictícios.",
            "logo": ["powerbi.svg"],
            "cor": "warning",
            "print": "prints/pbi_performance.png",
            "link": [
                powerbi
                + "eyJrIjoiZDJkYzJiMGQtNDQ1ZS00ZmIxLWEzYjMtMDliMjZjYTdkMDM2IiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9"
            ],
            "rotulo": [""],
            "modo": ["externo"],
        },
        # Dashboard de vendas ---------------------------------------------------
        {
            "id": "pbi_vendas",
            "titulo": "Dashboard de vendas",
            "descricao": "Lucro, faturamento e quantidade de vendas por ano, produto, fabricante e canal.",
            "detalhes": "Dados fictícios.",
            "logo": ["powerbi.svg"],
            "cor": "warning",
            "print": "prints/pbi_vendas.png",
            "link": [
                powerbi
                + "eyJrIjoiMzg4NGIyNDMtODQ1Ny00YmY3LTkwZTUtNmU3YmY0ODZjNTE3IiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9"
            ],
            "rotulo": [""],
            "modo": ["externo"],
        },
        # Mercado de ações ------------------------------------------------------
        {
            "id": "pbi_acoes",
            "titulo": "Mercado de ações",
            "descricao": "Volume e preço de ações ao longo do tempo, com narrativa inteligente.",
            "detalhes": "Dados fictícios. O primeiro painel que fiz em Power BI.",
            "logo": ["powerbi.svg"],
            "cor": "warning",
            "print": "prints/pbi_acoes.png",
            "link": [
                powerbi
                + "eyJrIjoiMDYwODRmZDctYmU4NS00M2Y4LThiZGUtZjhhOThjNGVmNWFhIiwidCI6ImUyZjc3ZDAwLTAxNjMtNGNmNi05MmIwLTQ4NGJhZmY5ZGY3ZCJ9"
            ],
            "rotulo": [""],
            "modo": ["externo"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    if item == "gestao":
        return ui.div(
            ui.h2("Painéis de gestão"),
            grade_projetos(
                card_projeto(input, session, paineis_gestao, "logistico"),
                card_projeto(input, session, paineis_gestao, "comercial"),
                card_projeto(input, session, paineis_gestao, "financeiro"),
                card_projeto(input, session, paineis_gestao, "fiscal"),
                card_projeto(input, session, paineis_gestao, "monitoramento"),
                card_projeto(input, session, paineis_gestao, "acessos"),
            ),
        )

    elif item == "powerbi":
        return ui.div(
            ui.h2("Painéis em Power BI"),
            grade_projetos(
                card_projeto(input, session, paineis_powerbi, "pbi_secoge"),
                card_projeto(input, session, paineis_powerbi, "pbi_dengue"),
                card_projeto(input, session, paineis_powerbi, "pbi_performance"),
                card_projeto(input, session, paineis_powerbi, "pbi_vendas"),
                card_projeto(input, session, paineis_powerbi, "pbi_acoes"),
            ),
        )

    elif item == "excel":
        return ui.div(
            ui.h2("Análise de Dados com Excel"),
            ui.p("Em breve."),
        )
