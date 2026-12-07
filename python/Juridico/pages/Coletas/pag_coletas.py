from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados
from core.cores import DESTAQUE, DOURADO
from core.filtros import botao_limpar, filtro_bancos, filtro_tribunais, limpar_bancos_tribunais
from core.largura_tabela import gerar_css_larguras
from core.tabela_paginada import TabelaPaginada
from pages.Coletas.Dados.dados_coletas import (
    COLUNAS,
    COMO_ATUALIZA,
    TETO_DJEN,
    recortar,
    resumo,
    tabela_exibicao,
    ultima,
)

TEMA = ui.value_box_theme(bg=DESTAQUE, fg="#fff")


@module.ui
def pag_coletas_ui() -> ui.Tag:
    return ui.div(
        ui.card(
            ui.div(filtro_bancos(5), filtro_tribunais(4), botao_limpar(), class_="filtros-jur"),
            class_="my-4",
        ),
        ui.output_ui("kpis"),
        ui.layout_columns(
            ui.card(
                ui.card_header("Registro das coletas"),
                ui.div(ui.output_data_frame("tabela"), class_="tabela-resize"),
                ui.output_ui("controles_tabela"),
                ui.output_ui("css_largura_tabela"),
            ),
            ui.card(ui.card_header("Como a carteira é atualizada"), ui.markdown(COMO_ATUALIZA)),
            col_widths=(8, 4),
            class_="my-4",
        ),
        class_="jur-modulo",
    )


@module.server
def pag_coletas_server(input, output, session, base):
    @reactive.calc
    def coletas():
        return recortar(base(), list(input.bancos()), list(input.tribunais()))

    paginador = TabelaPaginada("pag_coletas", input, session)

    @reactive.effect
    @reactive.event(input.bt_limpar)
    def _limpar():
        limpar_bancos_tribunais()

    @reactive.effect
    @reactive.event(input.bancos, input.tribunais)
    def _volta_pagina():
        paginador.reiniciar()

    @render.ui
    def kpis():
        r = resumo(ultima(coletas()), base())
        consultas = "1 consulta" if r["consultas"] == 1 else f"{r['consultas']} consultas"
        return ui.layout_columns(
            ui.value_box(
                "Última coleta", r["quando"], ui.p(r["janela"]), showcase=icon_svg("calendar-check"), theme=TEMA
            ),
            ui.value_box(
                "Comunicações lidas",
                dados.inteiro(r["registros"]),
                ui.p(f"{dados.inteiro(r['processos'])} processos · {r['no_teto']} no teto de {TETO_DJEN}"),
                showcase=icon_svg("inbox"),
                theme=TEMA,
            ),
            ui.value_box(
                "Tempo no DJEN",
                r["minutos"],
                ui.p(f"{consultas} · média de {r['media']:.0f} s"),
                showcase=icon_svg("stopwatch"),
                theme=TEMA,
            ),
            ui.value_box(
                "Consultas com erro",
                dados.inteiro(r["erros"]),
                ui.p(f"{r['esperando']} processos esperando nova consulta no DataJud"),
                showcase=icon_svg("triangle-exclamation"),
                theme=ui.value_box_theme(bg=DOURADO, fg="#fff"),
            ),
        )

    @render.data_frame
    def tabela():
        exibir, estilos = tabela_exibicao(coletas())
        fatia, estilos_fatia = paginador.fatiar_com_estilos(exibir, estilos)
        return render.DataTable(
            fatia, styles=estilos_fatia, height="50vh", summary=False, filters=False, selection_mode="none"
        )

    @render.ui
    def controles_tabela():
        return paginador.controles(coletas().height)

    @render.ui
    def css_largura_tabela():
        return ui.tags.style(gerar_css_larguras(f"#{session.ns('tabela')}", COLUNAS))
