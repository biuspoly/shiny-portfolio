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

    powerbi = "https://app.powerbi.com/view?r="

    # Apps no Posit Connect Cloud (um servidor por linguagem, com todos os painéis dentro).
    # R: o painel vem pela URL (?painel=comercial). Python: cada painel tem a sua rota (comercial/).
    posit_r = "https://01a2190a-f130-f119-72e4-d16f0322add0.share.connect.posit.cloud/"
    posit_py = "https://01a2190b-b942-a96c-d03c-a67adef5d830.share.connect.posit.cloud/"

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
                posit_r + "?painel=logistico",
                posit_py + "logistico/",
            ],
            "rotulo": ["Frotas (Power BI)", "Custos (Power BI)", "Devoluções (Power BI)", "Shiny R", "Shiny Python"],
            "modo": ["app", "app", "app", "app", "app"],
        },
        # Acompanhamento Comercial ----------------------------------------------
        {
            "id": "comercial",
            "titulo": "Acompanhamento Comercial",
            "descricao": "Diário de vendas, clientes, markup, curva ABC e mapa comercial.",
            "detalhes": "Primeiro em Shiny R e hoje em Shiny for Python. Meta, tendência, cobertura e histórico por categoria e produto; carteira de clientes; markup real contra o sugerido; curva ABC de clientes; potencial e cobertura por município sobre a malha e a população do IBGE.",
            "logo": ["r.svg", "python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_comercial.webp",
            "link": [posit_r + "?painel=comercial", posit_py + "comercial/"],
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
            "link": [posit_py + "financeiro/"],
            "rotulo": ["Shiny Python"],
            "modo": ["app"],
        },
        # Apuração Fiscal -------------------------------------------------------
        {
            "id": "apuracao",
            "titulo": "Apuração Fiscal",
            "descricao": "Apuração de ICMS e PIS/COFINS e demonstrativo de faturamento em PDF.",
            "detalhes": "A parte de análise do fiscal: apuração de ICMS com livro fiscal item a item, PIS/COFINS e demonstrativo de faturamento gerado em PDF.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_apuracao.webp",
            "link": [posit_py + "apuracao/"],
            "rotulo": ["Shiny Python"],
            "modo": ["app"],
        },
        # Fiscal (o substituto do Qive) ------------------------------------------
        {
            "id": "fiscal",
            "titulo": "Fiscal",
            "descricao": "As notas que chegam, do XML ao livro de entradas: NF-e e CT-e recebidos, manifestação e escrituração.",
            "detalhes": "No sistema real, este app substituiu o Qive (antigo Arquivei): a coleta das NF-e e CT-e na Receita, a manifestação, a conferência e a escrituração passaram a ser feitas em casa. Foi essa troca o pontapé do RNFe, o pacote de R para NF-e. No portfólio, a versão enxuta: painel do que chegou e do que está pendente, NF-e com itens e XML, CT-e ligados às notas que transportam e o livro de entradas por CFOP. Documentos fictícios, com chave de acesso no formato oficial.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_fiscal.webp",
            "link": [posit_py + "fiscal/"],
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
            "link": [posit_py + "monitoramento/"],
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
            "link": [posit_r + "?painel=acessos", posit_py + "acessos/"],
            "rotulo": ["Shiny R", "Shiny Python"],
            "modo": ["app", "app"],
        },
        # Acompanhamento Jurídico -----------------------------------------------
        {
            "id": "juridico",
            "titulo": "Acompanhamento Jurídico",
            "descricao": "Processos reais e públicos de bancos nos TJs do Nordeste, com consulta ao vivo no DataJud e no DJEN.",
            "detalhes": "Em Shiny R e em Shiny for Python, com dados reais e públicos: processos em que Banco do Brasil, Caixa, Bradesco, Itaú e Santander são parte nos TJs do RN, CE, PI e MA. O coletor em R usa a biblioteca RJud para buscar as comunicações no DJEN e o cadastro e os movimentos no DataJud (API pública do CNJ), e grava em parquet. O painel mostra a carteira por banco e tribunal, os processos parados, a linha do tempo de cada processo e faz a consulta ao vivo de um número, que pode ser gravada na carteira. Só metadados: sem texto de decisão, advogado ou link.",
            "logo": ["r.svg", "python.svg"],
            "cor": "primary",
            "print": "prints/shiny_py_juridico.webp",
            "link": [posit_r + "?painel=juridico", posit_py + "juridico/"],
            "rotulo": ["Shiny R", "Shiny Python"],
            "modo": ["app", "app"],
        },
        # Primeiros painéis em Shiny --------------------------------------------
        {
            "id": "primeiros_shiny",
            "titulo": "Primeiros painéis em Shiny",
            "descricao": "Painel de vendas e painel de demandas: os primeiros passos com Shiny, em flexdashboard.",
            "detalhes": "Feitos para aprender os recursos do Shiny em R. O de vendas usa flexdashboard em R Markdown com Shiny por dentro, sobre dados fictícios de uma empresa. O de demandas adapta um painel de Power BI: filtra as tarefas por responsável e status e permite baixar os dados. Hospedados no shinyapps.io (podem levar alguns segundos para acordar).",
            "logo": ["r.svg"],
            "cor": "primary",
            "print": "prints/shiny_r_primeiros_paineis.png",
            "link": ["https://marlonufpe.shinyapps.io/VENDAS/", "https://marlonufpe.shinyapps.io/demanda/"],
            "rotulo": ["Vendas", "Demandas"],
            "modo": ["app", "app"],
        },
    ]

    # Painéis em Power BI (publicados na web)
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
            "modo": ["app"],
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
            "modo": ["app"],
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
            "modo": ["app"],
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
            "modo": ["app"],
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
            "modo": ["app"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    if item == "gestao":
        return ui.div(
            grade_projetos(
                "Painéis de gestão",
                card_projeto(input, session, paineis_gestao, "logistico"),
                card_projeto(input, session, paineis_gestao, "comercial"),
                card_projeto(input, session, paineis_gestao, "financeiro"),
                card_projeto(input, session, paineis_gestao, "apuracao"),
                card_projeto(input, session, paineis_gestao, "fiscal"),
                card_projeto(input, session, paineis_gestao, "monitoramento"),
                card_projeto(input, session, paineis_gestao, "acessos"),
                card_projeto(input, session, paineis_gestao, "juridico"),
                card_projeto(input, session, paineis_gestao, "primeiros_shiny"),
            ),
        )

    elif item == "powerbi":
        return ui.div(
            grade_projetos(
                "Painéis em Power BI",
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
            class_="container py-4",
        )
