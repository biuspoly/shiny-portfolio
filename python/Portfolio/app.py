from pathlib import Path

import faicons as fa
from shiny import App, render, ui

from core.menu import item_menu
from core.tema import tema
from pages.analise_dados.analise_dados import analise_dados
from pages.apps_mobile.apps_mobile import apps_mobile
from pages.automacoes.automacoes import automacoes
from pages.ciencia_dados.ciencia_dados import ciencia_dados
from pages.dev_open_source.dev_open_source import dev_open_source
from pages.engenharia_dados.engenharia_dados import engenharia_dados
from pages.sobre_mim.sobre_mim import sobre_mim
from pages.visao_geral.visao_geral import visao_geral

WWW = Path(__file__).parent / "www"

link_github = "https://github.com/biuspoly"
link_linkedin = "https://www.linkedin.com/in/marlon-hesly/"


def icone(nome):
    """Ícone da barra superior, com espaço até o texto."""
    return fa.icon_svg(nome, margin_right="0.4em")


app_ui = ui.page_navbar(
    ui.nav_panel("Visão Geral", ui.output_ui("conteudo_visao_geral"), value="id_visao_geral", icon=icone("house")),
    ui.nav_menu(
        "Dados",
        "Análise de Dados",  # título de seção
        item_menu(
            titulo="Painéis de gestão",
            descricao="",
            icone="gauge-high",
            value="id_analise_dados_gestao",
            conteudo=ui.output_ui("conteudo_analise_dados_gestao"),
        ),
        item_menu(
            titulo="Power BI",
            descricao="",
            icone="powerbi.svg",
            value="id_analise_dados_powerbi",
            conteudo=ui.output_ui("conteudo_analise_dados_powerbi"),
        ),
        item_menu(
            titulo="Excel",
            descricao="",
            icone="excel.svg",
            value="id_analise_dados_excel",
            conteudo=ui.output_ui("conteudo_analise_dados_excel"),
        ),
        "---",  # separador
        "Ciência e Engenharia",
        item_menu(
            titulo="Ciência de Dados",
            descricao="",
            icone="flask",
            value="id_ciencia_dados",
            conteudo=ui.output_ui("conteudo_ciencia_dados"),
        ),
        item_menu(
            titulo="Engenharia de Dados",
            descricao="",
            icone="diagram-project",
            value="id_engenharia_dados",
            conteudo=ui.output_ui("conteudo_engenharia_dados"),
        ),
        icon=icone("chart-column"),
    ),
    ui.nav_panel("Automações", ui.output_ui("conteudo_automacoes"), value="id_automacoes", icon=icone("gears")),
    ui.nav_panel("Mobile", ui.output_ui("conteudo_apps_mobile"), value="id_apps_mobile", icon=icone("mobile-screen")),
    ui.nav_menu(
        "Dev & Open Source",
        item_menu(
            titulo="Pacotes",
            descricao="",
            icone="box-open",
            value="id_dev_open_source_pacotes",
            conteudo=ui.output_ui("conteudo_dev_open_source_pacotes"),
        ),
        item_menu(
            titulo="Jogos",
            descricao="",
            icone="gamepad",
            value="id_dev_open_source_jogos",
            conteudo=ui.output_ui("conteudo_dev_open_source_jogos"),
        ),
        icon=icone("code"),
    ),
    ui.nav_spacer(),  # empurra os links para a direita
    ui.nav_control(ui.a(fa.icon_svg("github"), href=link_github, target="_blank", class_="nav-link")),
    ui.nav_control(ui.a(fa.icon_svg("linkedin"), href=link_linkedin, target="_blank", class_="nav-link")),
    ui.nav_panel("", ui.output_ui("conteudo_sobre_mim"), value="id_sobre_mim", icon=icone("user")),
    id="tabs",
    title="Portfólio",
    theme=tema,
    navbar_options=ui.navbar_options(theme="dark", bg="#2a6496"),  # barra azul, texto branco
    header=ui.TagList(
        ui.include_css(WWW / "estilo.css"),
        ui.include_js(WWW / "popover.js"),  # popovers dos cards fecham ao clicar fora
    ),
)


def server(input, output, session):

    # Renderizar conteúdo com base na aba ------------------------------------

    @render.ui
    def conteudo_visao_geral():
        return visao_geral(input, output, session)

    @render.ui
    def conteudo_analise_dados_gestao():
        return analise_dados(input, output, session, "gestao")

    @render.ui
    def conteudo_analise_dados_powerbi():
        return analise_dados(input, output, session, "powerbi")

    @render.ui
    def conteudo_analise_dados_excel():
        return analise_dados(input, output, session, "excel")

    @render.ui
    def conteudo_ciencia_dados():
        return ciencia_dados(input, output, session)

    @render.ui
    def conteudo_engenharia_dados():
        return engenharia_dados(input, output, session)

    @render.ui
    def conteudo_automacoes():
        return automacoes(input, output, session)

    @render.ui
    def conteudo_apps_mobile():
        return apps_mobile(input, output, session)

    @render.ui
    def conteudo_dev_open_source_pacotes():
        return dev_open_source(input, output, session, "pacotes")

    @render.ui
    def conteudo_dev_open_source_jogos():
        return dev_open_source(input, output, session, "jogos")

    @render.ui
    def conteudo_sobre_mim():
        return sobre_mim(input, output, session)


app = App(app_ui, server, static_assets=WWW)
