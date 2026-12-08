from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados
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


def _numero(titulo: str, valor: str, detalhe: str, alerta: bool = False) -> ui.Tag:
    return ui.value_box(
        titulo,
        valor,
        ui.p(detalhe),
        theme=ui.value_box_theme(bg="#fff", fg="#2b2523"),
        class_="numero-jur" + (" numero-jur-alerta" if alerta else ""),
    )


def _dia_e_hora(quando: str, janela: str) -> tuple[str, str]:
    # "07/12/2026 13:37" numa linha só não cabe no número grande: a hora desce para o detalhe.
    dia, _, hora = quando.partition(" ")
    return dia, f"às {hora} · {janela}" if hora else janela


@module.ui
def pag_coletas_ui() -> ui.Tag:
    return ui.div(
        ui.output_ui("numeros"),
        ui.card(
            ui.card_header(
                ui.span("Registro das coletas"),
                ui.popover(
                    ui.span(
                        icon_svg("circle-info", a11y="deco"), " Como a carteira é atualizada", class_="btn-link-jur"
                    ),
                    ui.markdown(COMO_ATUALIZA),
                    placement="left",
                    options={"customClass": "popover-largo"},
                ),
                class_="cabecalho-cartao",
            ),
            ui.div(ui.output_data_frame("tabela"), class_="tabela-resize"),
            ui.output_ui("controles_tabela"),
            ui.output_ui("css_largura_tabela"),
        ),
        class_="jur-modulo",
    )


@module.server
def pag_coletas_server(input, output, session, base, bancos, tribunais):
    @reactive.calc
    def coletas():
        return recortar(base(), bancos(), tribunais())

    paginador = TabelaPaginada("pag_coletas", input, session)

    @reactive.effect
    @reactive.event(bancos, tribunais)
    def _volta_pagina():
        paginador.reiniciar()

    @render.ui
    def numeros():
        r = resumo(ultima(coletas()), base())
        consultas = "1 consulta" if r["consultas"] == 1 else f"{r['consultas']} consultas"
        return ui.layout_columns(
            _numero("Última coleta", *_dia_e_hora(r["quando"], r["janela"])),
            _numero(
                "Comunicações lidas",
                dados.inteiro(r["registros"]),
                f"{dados.inteiro(r['processos'])} processos · {r['no_teto']} no teto de {TETO_DJEN}",
            ),
            _numero("Tempo no DJEN", r["minutos"], f"{consultas} · média de {r['media']:.0f} s"),
            _numero(
                "Consultas com erro",
                dados.inteiro(r["erros"]),
                f"{r['esperando']} processos esperando nova consulta no DataJud",
                alerta=bool(r["erros"]),
            ),
            col_widths=(3, 3, 3, 3),
            class_="faixa-numeros",
        )

    @render.data_frame
    def tabela():
        exibir, estilos = tabela_exibicao(coletas())
        fatia, estilos_fatia = paginador.fatiar_com_estilos(exibir, estilos)
        return render.DataTable(
            fatia, styles=estilos_fatia, height="58vh", summary=False, filters=False, selection_mode="none"
        )

    @render.ui
    def controles_tabela():
        return paginador.controles(coletas().height)

    @render.ui
    def css_largura_tabela():
        return ui.tags.style(gerar_css_larguras(f"#{session.ns('tabela')}", COLUNAS))
