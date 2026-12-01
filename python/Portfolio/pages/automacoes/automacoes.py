from shiny import ui

from core.card_projeto import card_projeto, grade_projetos


def automacoes(input, output, session):

    # DADOS ------------------------------------------------------------------

    # Etapas do processo (faixa antes dos cards)
    etapas = [
        {"titulo": "Gatilho", "descricao": "Agenda ou evento.", "icone": "clock", "cor": "primary"},
        {"titulo": "Coleta", "descricao": "Banco, planilha ou API.", "icone": "database", "cor": "purple"},
        {"titulo": "Processamento", "descricao": "R e Python.", "icone": "gears", "cor": "teal"},
        {"titulo": "Entrega", "descricao": "E-mail, PDF e assinatura.", "icone": "paper-plane", "cor": "orange"},
    ]

    github = "https://github.com/biuspoly/"

    # Um dicionário por projeto; valores de cada versão em listas, na mesma ordem
    projetos = [
        # Contrato de comodato (CEV) --------------------------------------------
        {
            "id": "comodato_cev",
            "titulo": "Contrato de comodato (CEV)",
            "descricao": "Gera o contrato de comodato em PDF e envia para assinatura digital, com telas de reenvio.",
            "detalhes": "A automação em R lê o comodato, monta o contrato em R Markdown, extrai dados dos documentos do cliente, consulta o CNPJ e envia para assinatura na Clicksign. Para reenviar um contrato há duas telas de desktop: uma em R (tcltk) e outra em Python (tkinter), feitas com ajuda do Claude. Funciona junto com a tela de Comodatos do Acompanhamento Logístico.",
            "logo": ["r.svg", "python.svg"],
            "cor": "primary",
            "print": "prints/repo_comodato_cev.png",
            "link": [
                github + "comodato-cev",
                github + "comodato-cev/blob/main/reenvio_cev.R",
                github + "comodato-cev/tree/main/app",
            ],
            "rotulo": ["Automação (R)", "Tela tcltk (R)", "Tela tkinter (Python)"],
            "modo": ["repo", "repo", "repo"],
        },
        # Verificador de painéis Power BI ---------------------------------------
        {
            "id": "verificador_powerbi",
            "titulo": "Verificador de painéis Power BI",
            "descricao": "Confere a última atualização de cada painel Power BI e dispara uma nova quando precisa.",
            "detalhes": "Junta o que eram três scripts (token, verificação e atualização) num módulo com funções. Usa a API REST do Power BI com service principal e tem modo demonstração com respostas fictícias.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/repo_verificador_paineis_powerbi.png",
            "link": [github + "verificador-paineis-powerbi"],
            "rotulo": [""],
            "modo": ["repo"],
        },
        # Consulta de veículos (Senatran) ---------------------------------------
        {
            "id": "senatran",
            "titulo": "Consulta de veículos (Senatran)",
            "descricao": "Robôs que consultam débitos, multas e restrições de veículos e o preço FIPE.",
            "detalhes": "Conjunto de robôs em Python (BUMBLEBEE, IRONHIDE, MEGATRON, OPTIMUS PRIME) que consultam os sistemas do Senatran/Detran com certificado digital e atualizam a FIPE da frota. Repositório só com o código: não roda sem os certificados.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/repo_automacao_senatran.png",
            "link": [github + "automacao-senatran"],
            "rotulo": [""],
            "modo": ["repo"],
        },
        # Power BI na TV (RSelenium) --------------------------------------------
        {
            "id": "powerbi_tv",
            "titulo": "Power BI na TV",
            "descricao": "Mostra painéis do Power BI em modo apresentação numa TV ou monitor, passando as páginas sozinho.",
            "detalhes": "Depois de testar vários programas e plugins de navegador, a solução foi o RSelenium, pacote de R para automação de navegador. A automação roda direto numa máquina com R: basta informar o link do painel, quantas páginas mostrar e quantos segundos cada uma fica na tela. A demonstração usa o painel de performance, com dados fictícios.",
            "logo": ["r.svg", "powerbi.svg"],
            "cor": "primary",
            "print": "prints/automacao_tv_powerbi.png",
            "link": [""],
            "rotulo": ["Ver demonstração"],
            "modo": ["sem_link"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    return ui.div(
        grade_projetos(
            "Automações",
            card_projeto(input, session, projetos, "comodato_cev"),
            card_projeto(input, session, projetos, "verificador_powerbi"),
            card_projeto(input, session, projetos, "senatran"),
            card_projeto(input, session, projetos, "powerbi_tv"),
        ),
    )
