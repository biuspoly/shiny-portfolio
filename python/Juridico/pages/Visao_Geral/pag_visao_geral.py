from datetime import timedelta

import polars as pl
from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados, graficos
from core.filtros import grupo
from core.largura_tabela import ColunaLargura, gerar_css_larguras
from pages.Visao_Geral.Dados.dados_visao_geral import (
    bancos_do_recorte,
    mais_parados,
    parados,
    recortar,
    series_por_dia,
    tabela_bancos,
    tabela_parados,
    valores_mapa,
)

REF = dados.carregar().referencia
INICIO_PADRAO = REF - timedelta(days=29)
QTD_PARADOS = 8
# As larguras cabem no card numa tela de 1366px (385 e 473px): com mais, a última coluna (Parados,
# Dias) ficava escondida à direita.
LARGURAS_BANCOS = [
    ColunaLargura("Banco", 130),
    ColunaLargura("Processos", 76),
    ColunaLargura("Comunicações", 104),
    ColunaLargura("Parados", 70),
]
LARGURAS_PARADOS = [
    ColunaLargura("Banco", 52),
    ColunaLargura("Número", 170),
    ColunaLargura("TJ", 46),
    ColunaLargura("Classe", 143),
    ColunaLargura("Dias", 56),
]


def _cartao(titulo: str, dica: str, *conteudo, **atributos) -> ui.Tag:
    return ui.card(
        ui.card_header(
            ui.span(titulo),
            ui.tooltip(icon_svg("circle-info", a11y="deco"), dica, placement="left"),
            class_="cabecalho-cartao",
        ),
        *conteudo,
        **atributos,
    )


def _numero(titulo: str, valor: str, detalhe, alerta: bool = False) -> ui.Tag:
    return ui.value_box(
        titulo,
        valor,
        ui.p(detalhe),
        theme=ui.value_box_theme(bg="#fff", fg="#2b2523"),
        class_="numero-jur" + (" numero-jur-alerta" if alerta else ""),
    )


@module.ui
def pag_visao_geral_lateral() -> ui.Tag:
    return grupo(
        "Comunicações entre",
        ui.input_date_range(
            "periodo",
            None,
            start=INICIO_PADRAO,
            end=REF,
            format="dd/mm/yyyy",
            language="pt-BR",
            separator="a",
            width="100%",
        ),
    )


@module.ui
def pag_visao_geral_ui() -> ui.Tag:
    return ui.div(
        ui.output_ui("numeros"),
        ui.layout_columns(
            _cartao(
                "Comunicações por dia",
                "Data de disponibilização no DJEN, empilhada por banco.",
                ui.output_ui("graf_por_dia"),
            ),
            _cartao(
                "Por banco",
                "Processos de cada banco na carteira; a barra é proporcional ao maior. Um processo com dois bancos "
                "conta nos dois.",
                ui.output_data_frame("por_banco"),
            ),
            col_widths=(7, 5),
        ),
        ui.layout_columns(
            _cartao(
                "Carteira por banco e tribunal",
                "Quantos processos de cada banco há em cada TJ.",
                ui.output_ui("graf_mapa"),
            ),
            _cartao(
                "Há mais tempo sem movimento",
                "Os processos com o último movimento do DataJud mais antigo. Clique numa linha para abrir a ficha "
                "em Processos.",
                ui.output_data_frame("lista_parados"),
                ui.output_ui("css_parados"),
            ),
            col_widths=(6, 6),
        ),
        class_="jur-modulo",
    )


@module.server
def pag_visao_geral_server(input, output, session, base, bancos, tribunais, limpar, abrir_processo):
    @reactive.calc
    def periodo():
        inicio, fim = input.periodo() or (INICIO_PADRAO, REF)
        return inicio or INICIO_PADRAO, fim or REF

    @reactive.calc
    def recorte():
        inicio, fim = periodo()
        return recortar(base(), bancos(), tribunais(), inicio, fim)

    @reactive.effect
    @reactive.event(limpar, ignore_init=True)
    def _limpar():
        ui.update_date_range("periodo", start=INICIO_PADRAO, end=REF)

    @render.ui
    def numeros():
        r = recorte()
        inicio, fim = periodo()
        com_datajud = r.processos.filter(pl.col("situacao_datajud") == "ok").height
        intimacoes = r.comunicacoes.filter(pl.col("tipo").str.contains("(?i)intima")).height
        return ui.layout_columns(
            _numero(
                "Processos na carteira",
                dados.inteiro(r.processos.height),
                f"{dados.inteiro(com_datajud)} com cadastro no DataJud",
            ),
            _numero(
                "Comunicações",
                dados.inteiro(r.comunicacoes.height),
                f"de {dados.data_br(inicio)} a {dados.data_br(fim)}",
            ),
            _numero(
                "Intimações",
                dados.inteiro(intimacoes),
                "no mesmo período",
            ),
            _numero(
                f"Parados há {dados.DIAS_PARADO}+ dias",
                dados.inteiro(parados(r.processos).height),
                "sem movimento no DataJud",
                alerta=True,
            ),
            col_widths=(3, 3, 3, 3),
            class_="faixa-numeros",
        )

    @render.data_frame
    def por_banco():
        return render.DataTable(tabela_bancos(recorte()), height="auto", summary=False, selection_mode="none")

    @render.ui
    def graf_por_dia():
        r = recorte()
        if not r.comunicacoes.height:
            return graficos.vazio()
        dias, series = series_por_dia(r.comunicacoes, *periodo())
        cores = dados.cores_dos_bancos(list(series))
        return graficos.renderizar(graficos.barras_empilhadas_por_dia(dias, series, cores), "300px")

    @render.ui
    def graf_mapa():
        r = recorte()
        if not r.processos.height:
            return graficos.vazio()
        bancos_vistos = [b for b in bancos_do_recorte(r.processos) if not bancos() or b in bancos()]
        tribunais_vistos = [t for t in dados.TRIBUNAIS if not tribunais() or t in tribunais()]
        return graficos.renderizar(
            graficos.mapa_calor(bancos_vistos, tribunais_vistos, valores_mapa(r.processos)), "300px"
        )

    @reactive.calc
    def parados_mais_antigos() -> list[dict]:
        return mais_parados(recorte().processos, QTD_PARADOS)

    @render.data_frame
    def lista_parados():
        estilos = [
            {"cols": ["Classe"], "class": "texto-esq"},
            {"cols": ["Dias"], "style": {"color": "#8a6424", "font-weight": "bold"}},
        ]
        return render.DataTable(
            tabela_parados(parados_mais_antigos()),
            styles=estilos,
            height="auto",
            summary=False,
            selection_mode="row",
        )

    @render.ui
    def css_parados():
        return ui.tags.style(
            gerar_css_larguras(f"#{session.ns('lista_parados')}", LARGURAS_PARADOS),
            gerar_css_larguras(f"#{session.ns('por_banco')}", LARGURAS_BANCOS),
        )

    @reactive.effect
    @reactive.event(lista_parados.cell_selection)
    async def _abrir():
        linhas = (lista_parados.cell_selection() or {}).get("rows") or []
        lista = parados_mais_antigos()
        if linhas and linhas[0] < len(lista):
            await abrir_processo(lista[linhas[0]]["numero"])
