"""Jurídico: processos em que bancos são parte nos TJs do Nordeste (RN, CE, PI, MA).

Dados reais e públicos, só metadados: o coletor (coleta/juridico/coletar_juridico.R, com a biblioteca
RJud) busca as comunicações no DJEN e o cadastro e os movimentos no DataJud (CNJ), e grava em parquet.
A tela "Consulta ao Vivo" faz a mesma consulta na hora, para um número, e pode juntá-la à carteira.

Rodar (da raiz do repositório): shiny run python/Juridico/app.py
"""

import sys
from datetime import datetime
from itertools import count
from pathlib import Path

from faicons import icon_svg
from shiny import App, reactive, render, ui

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:  # no Shinylive a saída é a do navegador, sem reconfigure
    pass

from core import dados  # noqa: E402
from core.atualizacao import cartao_atualizacao  # noqa: E402
from core.carregamento import com_carregamento  # noqa: E402
from core.config import DIAS_TOLERANCIA_COLETA, NOME_APP  # noqa: E402
from core.cores import (  # noqa: E402
    BTN_CONFIRMAR,
    BTN_CONFIRMAR_HOVER,
    CREME,
    DESTAQUE,
    DOURADO,
    INPUTS_BG,
    SIDEBAR_BG,
    TEXTO,
    TEXTO_ESCURO,
    TEXTO_INPUTS,
)
from core.forca_style import forca_style  # noqa: E402
from pages.Coletas import pag_coletas_server, pag_coletas_ui  # noqa: E402
from pages.Consulta import pag_consulta_server, pag_consulta_ui  # noqa: E402
from pages.Processos import pag_processos_server, pag_processos_ui  # noqa: E402
from pages.Visao_Geral import pag_visao_geral_server, pag_visao_geral_ui  # noqa: E402

PASTA_APP = Path(__file__).parent

# CSS embutido na página (não por <link>), como nas irmãs.
CSS_ESTILO = (PASTA_APP / "www" / "css" / "style.css").read_text(encoding="utf-8")
CSS_INICIAL = (PASTA_APP / "www" / "css" / "inicial.css").read_text(encoding="utf-8")
CSS_JURIDICO = (PASTA_APP / "www" / "css" / "juridico.css").read_text(encoding="utf-8")

# (código, rótulo, ícone). A ordem é a do menu.
MENU = [
    ("vgeral", "Visão Geral", "chart-pie"),
    ("proc", "Processos", "scale-balanced"),
    ("consulta", "Consulta ao Vivo", "magnifying-glass"),
    ("coletas", "Coletas", "clock-rotate-left"),
]
PRIMEIRA = MENU[0][0]

PAINEIS = {
    "vgeral": lambda: com_carregamento(pag_visao_geral_ui("vgeral")),
    "proc": lambda: com_carregamento(pag_processos_ui("proc")),
    "consulta": lambda: com_carregamento(pag_consulta_ui("consulta")),
    "coletas": lambda: com_carregamento(pag_coletas_ui("coletas")),
}


def _menu() -> list:
    return [
        ui.input_action_button(
            f"link_{codigo}",
            rotulo,
            icon=icon_svg(icone, a11y="deco"),
            class_="selecionado" if codigo == PRIMEIRA else None,
        )
        for codigo, rotulo, icone in MENU
    ]


app_ui = ui.page_sidebar(
    ui.sidebar(
        _menu(),
        gap="12px",
        padding="50px 10px 0 10px",
        width="240px",
        open={"desktop": "open", "mobile": "closed"},
    ),
    ui.navset_hidden(
        *[ui.nav_panel(None, PAINEIS[codigo](), value=codigo) for codigo, *_ in MENU],
        id="conteudo_tabs",
        selected=PRIMEIRA,
    ),
    ui.head_content(ui.tags.style(CSS_INICIAL)),
    ui.tags.style(f"""
        :root {{
            --cor-sidebar: {SIDEBAR_BG};
            --cor-destaque: {DESTAQUE};
            --cor-texto-sidebar: {TEXTO};
            --cor-dourado: {DOURADO};
            --cor-creme: {CREME};
            --bs-primary: {SIDEBAR_BG};
            --bs-body-color: {TEXTO_INPUTS};
            --bs-body-bg: {INPUTS_BG};
            --bs-card-bg: {INPUTS_BG};
            --tabela-fundo-claro: {INPUTS_BG};
            --tabela-texto-escuro: {TEXTO_INPUTS};
            --jur-texto-escuro: {TEXTO_ESCURO};
            --btn-confirmar: {BTN_CONFIRMAR};
            --btn-confirmar-escuro: {BTN_CONFIRMAR_HOVER};
        }}
    """),
    ui.tags.style(CSS_ESTILO),
    ui.tags.style(CSS_JURIDICO),
    ui.busy_indicators.options(spinner_color=DESTAQUE),
    ui.tags.script(src=forca_style("js/sidebar.js")),
    ui.tags.script(src=forca_style("js/custom.js")),
    ui.tags.script(src=forca_style("js/juridico.js")),
    # Os gráficos (ECharts + a ponte que troca os "fmt:" pelos formatadores).
    ui.tags.script(src=forca_style("js/echarts.min.js")),
    ui.tags.script(src=forca_style("js/graficos.js")),
    title=ui.div(
        ui.tags.img(src="img/logo_ficticia.svg", height="40vh"),
        # O nome da tela ao lado do título, num navset que troca junto com o conteúdo.
        ui.navset_hidden(
            *[
                ui.nav_panel(None, ui.span(rotulo, class_="cabecalho-app-titulo"), value=codigo)
                for codigo, rotulo, _ in MENU
            ],
            id="titulo_tabs",
            selected=PRIMEIRA,
        ),
        ui.div(ui.output_ui("valuebox_atualizacao"), class_="cabecalho-app-direita"),
        class_="cabecalho-app",
    ),
    # Flatly já compilado: o Shinylive não tem o libsass que o tema usaria na hora.
    theme=PASTA_APP / "www" / "css" / "flatly.min.css",
    window_title=NOME_APP,
)


def server(input, output, session):
    versao = reactive.value(0)  # sobe quando a consulta ao vivo grava na carteira
    pedido_consulta = reactive.value(None)  # (número, vez): "Atualizar ao vivo" vindo de Processos
    vezes = count()

    @reactive.calc
    def base() -> dados.Base:
        versao()
        return dados.carregar()

    def _ir_para(codigo: str) -> None:
        # A sessão raiz, explícita: chamado de dentro de um módulo, o id ganharia o prefixo dele.
        for navset in ("conteudo_tabs", "titulo_tabs"):
            ui.update_navset(navset, selected=codigo, session=session)

    async def ir_consulta(numero: str) -> None:
        pedido_consulta.set((numero, next(vezes)))
        _ir_para("consulta")
        # O sidebar.js só marca o item do menu no clique; aqui a troca vem do servidor.
        await session.send_custom_message("marcarMenu", {"id": "link_consulta"})

    pag_visao_geral_server("vgeral", base=base)
    pag_processos_server("proc", base=base, ir_consulta=ir_consulta)
    pag_consulta_server("consulta", base=base, versao=versao, pedido=pedido_consulta)
    pag_coletas_server("coletas", base=base)

    @render.ui
    def valuebox_atualizacao():
        texto = base().atualizado_em
        try:
            momento = datetime.fromisoformat(texto[:19]) if texto else None
        except ValueError:
            momento = None
        return cartao_atualizacao(momento, DESTAQUE, DIAS_TOLERANCIA_COLETA, detalhe="Última coleta do DJEN e DataJud")

    def _ligar_botao(codigo: str) -> None:
        @reactive.effect
        @reactive.event(input[f"link_{codigo}"])
        def _():
            _ir_para(codigo)

    for codigo, *_ in MENU:
        _ligar_botao(codigo)


app = App(app_ui, server, static_assets=PASTA_APP / "www")
