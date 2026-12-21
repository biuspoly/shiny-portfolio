from shiny import ui

from core.card_projeto import card_projeto, grade_projetos


def dev_open_source(input, output, session, item):

    # DADOS ------------------------------------------------------------------

    # Etapas do processo (faixa antes dos cards)
    etapas = [
        {"titulo": "Especificação", "descricao": "Documentação oficial.", "icone": "book", "cor": "primary"},
        {"titulo": "Código", "descricao": "R, Python, C++ e Godot.", "icone": "code", "cor": "purple"},
        {"titulo": "Testes", "descricao": "Casos e exemplos.", "icone": "vial-circle-check", "cor": "teal"},
        {"titulo": "Publicação", "descricao": "Repositório no GitHub.", "icone": "github", "cor": "orange"},
    ]

    github = "https://github.com/biuspoly/"

    # Pacotes: um dicionário por projeto; valores de cada versão em listas, na mesma ordem
    pacotes = [
        # RNFe ------------------------------------------------------------------
        {
            "id": "rnfe",
            "titulo": "RNFe",
            "descricao": "Documentos fiscais eletrônicos brasileiros em R: XML, assinatura, SEFAZ e PDFs.",
            "detalhes": "NF-e, NFC-e, CT-e, GTV-e, MDF-e e NFS-e: montar o XML pelo schema, assinar, comunicar com a SEFAZ, ler os documentos em tabelas e gerar os PDFs (DANFE, DACTE, DAMDFE, DANFSe). Feito com ajuda do Claude.",
            "logo": ["r.svg"],
            "cor": "info",
            "print": "prints/repo_rnfe.png",
            "link": [github + "RNFe"],
            "rotulo": [""],
            "modo": ["repo"],
        },
        # veiculosbr ------------------------------------------------------------
        {
            "id": "veiculosbr",
            "titulo": "veiculosbr",
            "descricao": "Placa (antiga e Mercosul), RENAVAM e preço FIPE de veículos brasileiros, em R e Python.",
            "detalhes": "Valida e converte placas antigas e Mercosul, valida RENAVAM e consulta o preço FIPE, inclusive a partir da placa. O mesmo pacote existe em R e em Python. Feito com ajuda do Claude.",
            "logo": ["r.svg", "python.svg"],
            "cor": "info",
            "print": "prints/repo_veiculosbr.png",
            "link": [github + "veiculosbr/tree/main/r", github + "veiculosbr/tree/main/python"],
            "rotulo": ["Pacote R", "Pacote Python"],
            "modo": ["repo", "repo"],
        },
        # RJud ------------------------------------------------------------------
        {
            "id": "rjud",
            "titulo": "RJud",
            "descricao": "Processos judiciais brasileiros por fontes públicas em R: DataJud, DJEN, teor das decisões e monitoramento.",
            "detalhes": "Acompanha a tramitação de processos judiciais usando só fontes públicas e oficiais, sem certificado e sem autenticação em dois fatores: a API Pública do DataJud (classe, órgão e os movimentos de todas as instâncias) e o DJEN (comunicações com o texto da decisão e a certidão em PDF). Descobre processos pelo nome da parte ou pela OAB, baixa o teor das decisões e monitora novidades. Não baixa autos. Feito com ajuda do Claude.",
            "logo": ["r.svg"],
            "cor": "info",
            "print": "prints/repo_rjud.png",
            "link": [github + "RJud"],
            "rotulo": [""],
            "modo": ["repo"],
        },
        # empresasbr ------------------------------------------------------------
        {
            "id": "empresasbr",
            "titulo": "empresasbr",
            "descricao": "Tudo o que se acha de graça pelo CNPJ, em R e Python: cadastro, sócios, inscrições estaduais, vendas ao governo e sanções.",
            "detalhes": "Valida e formata o CNPJ (inclusive o novo, com letras) e junta numa consulta só o que é público e sem login: o cadastro da Receita (situação, endereço, código IBGE, sócios, atividades, Simples e MEI), as inscrições estaduais, as vendas ao governo (Compras.gov.br) e as sanções (TCU, CEIS, CNEP, improbidade e a lista suja do trabalho escravo). No R, também a dívida ativa da União (PGFN). O mesmo pacote existe em R e em Python. Feito com ajuda do Claude.",
            "logo": ["r.svg", "python.svg"],
            "cor": "info",
            "print": "prints/repo_empresasbr.png",
            "link": [github + "empresasbr/tree/main/r", github + "empresasbr/tree/main/python"],
            "rotulo": ["Pacote R", "Pacote Python"],
            "modo": ["repo", "repo"],
        },
    ]

    # Jogos: um dicionário por projeto
    jogos = [
        # Pekka Kana 2 para Nintendo Switch -------------------------------------
        {
            "id": "pekka_kana",
            "titulo": "Pekka Kana 2 para Nintendo Switch",
            "descricao": "Port nativo (homebrew) de Pekka Kana 2 para Nintendo Switch.",
            "detalhes": "Port do jogo Pekka Kana 2 em C++ para rodar nativamente no Nintendo Switch (homebrew). Feito com ajuda do Claude.",
            "logo": ["cpp.svg"],
            "cor": "primary",
            "print": "prints/cpp_pekka_kana.png",
            "link": [github + "pekka-kana-2-switch"],
            "rotulo": [""],
            "modo": ["repo"],
        },
        # Rivals Avenue ---------------------------------------------------------
        {
            "id": "rivals_avenue",
            "titulo": "Rivals Avenue",
            "descricao": "Jogo em desenvolvimento na Godot Engine.",
            "detalhes": "A ideia nasceu no meu trabalho final do curso de jogos, feito em Game Maker 8. Depois virou um protótipo em GameMaker Studio, que ficou só em desenvolvimento. Agora está sendo refeito do zero na Godot Engine (GDScript), com ajuda do Claude. Repositório ainda privado.",
            "logo": ["godot.svg", "gamemaker.svg"],
            "cor": "primary",
            "print": "prints/godot_rivals_avenue.png",
            "link": ["#"],
            "rotulo": [""],
            "modo": ["em_breve"],
        },
        # Yume em PT-BR no Switch -----------------------------------------------
        {
            "id": "yume",
            "titulo": "Yume em PT-BR no Switch",
            "descricao": "Tradução para português e guia para jogar Yume no Nintendo Switch.",
            "detalhes": "Tradução PT-BR do jogo Yume e o passo a passo para rodá-lo no Nintendo Switch. Feito com ajuda do Claude.",
            "logo": ["python.svg"],
            "cor": "primary",
            "print": "prints/repo_yume_switch_ptbr.png",
            "link": [github + "yume-switch-ptbr"],
            "rotulo": [""],
            "modo": ["repo"],
        },
    ]

    # SERVER ------------------------------------------------------------------

    # UI ----------------------------------------------------------------------
    # TODO: faixa de etapas (etapas)

    if item == "pacotes":
        return ui.div(
            grade_projetos(
                "Pacotes",
                card_projeto(input, session, pacotes, "rnfe"),
                card_projeto(input, session, pacotes, "veiculosbr"),
                card_projeto(input, session, pacotes, "rjud"),
                card_projeto(input, session, pacotes, "empresasbr"),
            ),
        )

    elif item == "jogos":
        return ui.div(
            grade_projetos(
                "Jogos",
                card_projeto(input, session, jogos, "pekka_kana"),
                card_projeto(input, session, jogos, "rivals_avenue"),
                card_projeto(input, session, jogos, "yume"),
            ),
        )
