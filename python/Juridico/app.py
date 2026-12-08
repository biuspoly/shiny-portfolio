"""Jurídico: processos em que bancos são parte nos TJs do Nordeste (RN, CE, PI, MA).

Dados reais e públicos, só metadados: o coletor (coleta/juridico/coletar_juridico.R, com a biblioteca
RJud) busca as comunicações no DJEN e o cadastro e os movimentos no DataJud (CNJ), e grava em parquet.
A tela "Consulta ao Vivo" faz a mesma consulta na hora, para um número, e pode juntá-la à carteira.

Diferente das irmãs: as telas são abas no topo e a lateral é o painel de filtros. Bancos e tribunais
valem para todas as abas; o que é de uma tela só (período, busca, número CNJ) aparece só nela.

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
from core.cores import BTN_CONFIRMAR, BTN_CONFIRMAR_HOVER, CREME, DESTAQUE, DOURADO, SIDEBAR_BG  # noqa: E402
from core.djen_navegador import djen_navegador_ui  # noqa: E402
from core.filtros import (  # noqa: E402
    atualizar_filtro_bancos,
    botao_limpar,
    filtro_bancos,
    filtro_tribunais,
    limpar_bancos_tribunais,
)
from core.forca_style import forca_style  # noqa: E402
from core.tema import tema  # noqa: E402
from pages.Coletas import pag_coletas_server, pag_coletas_ui  # noqa: E402
from pages.Consulta import pag_consulta_lateral, pag_consulta_server, pag_consulta_ui  # noqa: E402
from pages.Processos import pag_processos_lateral, pag_processos_server, pag_processos_ui  # noqa: E402
from pages.Visao_Geral import pag_visao_geral_lateral, pag_visao_geral_server, pag_visao_geral_ui  # noqa: E402

PASTA_APP = Path(__file__).parent

# CSS embutido na página (não por <link>), como nas irmãs.
CSS_INICIAL = (PASTA_APP / "www" / "css" / "inicial.css").read_text(encoding="utf-8")
CSS_JURIDICO = (PASTA_APP / "www" / "css" / "juridico.css").read_text(encoding="utf-8")

PRIMEIRA = "vgeral"


def _so_na_aba(*abas: str):
    lista = ", ".join(f"'{a}'" for a in abas)
    return lambda *conteudo: ui.panel_conditional(f"[{lista}].includes(input.abas)", *conteudo)


lateral = ui.sidebar(
    ui.div("Filtros", class_="lateral-titulo"),
    _so_na_aba("vgeral", "proc", "coletas")(filtro_bancos(), filtro_tribunais()),
    _so_na_aba("vgeral")(pag_visao_geral_lateral("vgeral")),
    _so_na_aba("proc")(pag_processos_lateral("proc")),
    _so_na_aba("vgeral", "proc", "coletas")(botao_limpar()),
    _so_na_aba("consulta")(pag_consulta_lateral("consulta")),
    width=272,
    open={"desktop": "open", "mobile": "closed"},
    # Sem o puxador de redimensionar do bslib: na borda da lateral ele parecia uma barra de rolagem.
    resizable=False,
    class_="lateral-jur",
)

app_ui = ui.page_navbar(
    ui.nav_panel(
        "Visão Geral",
        com_carregamento(pag_visao_geral_ui("vgeral")),
        value="vgeral",
        icon=icon_svg("chart-pie", a11y="deco"),
    ),
    ui.nav_panel(
        "Processos",
        com_carregamento(pag_processos_ui("proc")),
        value="proc",
        icon=icon_svg("scale-balanced", a11y="deco"),
    ),
    ui.nav_panel(
        "Consulta ao Vivo",
        com_carregamento(pag_consulta_ui("consulta")),
        value="consulta",
        icon=icon_svg("magnifying-glass", a11y="deco"),
    ),
    ui.nav_panel(
        "Coletas",
        com_carregamento(pag_coletas_ui("coletas")),
        value="coletas",
        icon=icon_svg("clock-rotate-left", a11y="deco"),
    ),
    ui.nav_spacer(),
    ui.nav_control(ui.output_ui("valuebox_atualizacao")),
    title=ui.tags.img(src="img/logo_ficticia.svg", class_="logo-jur", alt=NOME_APP),
    id="abas",
    selected=PRIMEIRA,
    sidebar=lateral,
    fillable=False,
    header=ui.TagList(
        ui.head_content(ui.tags.style(CSS_INICIAL)),
        ui.tags.style(f"""
            :root {{
                --cor-sidebar: {SIDEBAR_BG};
                --cor-destaque: {DESTAQUE};
                --cor-dourado: {DOURADO};
                --cor-creme: {CREME};
                --bs-primary: {SIDEBAR_BG};
                --btn-confirmar: {BTN_CONFIRMAR};
                --btn-confirmar-escuro: {BTN_CONFIRMAR_HOVER};
            }}
        """),
        ui.tags.style(CSS_JURIDICO),
        ui.busy_indicators.options(spinner_color=DESTAQUE),
        ui.tags.script(src=forca_style("js/custom.js")),
        # Os gráficos (ECharts + a ponte que troca os "fmt:" pelos formatadores).
        ui.tags.script(src=forca_style("js/echarts.min.js")),
        ui.tags.script(src=forca_style("js/graficos.js")),
        # A Consulta ao Vivo busca o DJEN pelo navegador (limitação do DJEN, que só atende no Brasil).
        djen_navegador_ui(),
    ),
    navbar_options=ui.navbar_options(bg=SIDEBAR_BG, theme="dark"),
    # O Flatly do Shiny com o vinho de primário (core/tema.py): os componentes já vêm na cor da casa.
    theme=tema,
    window_title=NOME_APP,
)


def server(input, output, session):
    versao = reactive.value(0)  # sobe quando a consulta ao vivo grava na carteira
    pedido_consulta = reactive.value(None)  # (número, vez): "Atualizar ao vivo" vindo de Processos
    pedido_processo = reactive.value(None)  # (número, vez): processo clicado na Visão Geral
    vezes = count()

    @reactive.calc
    def base() -> dados.Base:
        versao()
        return dados.carregar()

    @reactive.calc
    def bancos() -> list[str]:
        return list(input.bancos() or [])

    # O filtro de bancos ganha os bancos de fora da coleta que a Consulta ao Vivo salvou na carteira.
    lista_bancos = reactive.value(list(dados.BANCOS))

    @reactive.effect
    def _bancos_da_carteira():
        nomes = dados.bancos_da_base(base())
        if nomes != lista_bancos():
            lista_bancos.set(nomes)
            with reactive.isolate():
                atualizar_filtro_bancos(nomes, bancos())

    @reactive.calc
    def tribunais() -> list[str]:
        return list(input.tribunais() or [])

    @reactive.effect
    @reactive.event(input.bt_limpar)
    def _limpar():
        limpar_bancos_tribunais()

    async def ir_consulta(numero: str) -> None:
        pedido_consulta.set((numero, next(vezes)))
        ui.update_navset("abas", selected="consulta", session=session)

    async def abrir_processo(numero: str) -> None:
        pedido_processo.set((numero, next(vezes)))
        ui.update_navset("abas", selected="proc", session=session)

    filtros = {"base": base, "bancos": bancos, "tribunais": tribunais}
    pag_visao_geral_server("vgeral", **filtros, limpar=input.bt_limpar, abrir_processo=abrir_processo)
    pag_processos_server(
        "proc", **filtros, limpar=input.bt_limpar, pedido_processo=pedido_processo, ir_consulta=ir_consulta
    )
    pag_consulta_server("consulta", base=base, versao=versao, pedido=pedido_consulta)
    pag_coletas_server("coletas", **filtros)

    @render.ui
    def valuebox_atualizacao():
        texto = base().atualizado_em
        try:
            momento = datetime.fromisoformat(texto[:19]) if texto else None
        except ValueError:
            momento = None
        return cartao_atualizacao(momento, DESTAQUE, DIAS_TOLERANCIA_COLETA, detalhe="Última coleta do DJEN e DataJud")


app = App(app_ui, server, static_assets=PASTA_APP / "www")
