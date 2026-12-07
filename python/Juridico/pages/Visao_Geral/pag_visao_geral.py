from datetime import timedelta

import polars as pl
from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados, graficos
from core.cores import BANCOS, DESTAQUE, DOURADO, TEXTO_ESCURO
from core.filtros import botao_limpar, filtro, filtro_bancos, filtro_tribunais, limpar_bancos_tribunais
from core.selo_banco import selo_banco
from pages.Visao_Geral.Dados.dados_visao_geral import parados, recortar, resumo_por_banco, series_por_dia, valores_mapa

REF = dados.carregar().referencia
INICIO_PADRAO = REF - timedelta(days=29)
TEMA = ui.value_box_theme(bg=DESTAQUE, fg="#fff")


def _cartao_grafico(titulo: str, id_saida: str, dica: str) -> ui.Tag:
    return ui.card(
        ui.card_header(
            ui.div(
                ui.span(titulo),
                ui.tooltip(icon_svg("circle-info", a11y="deco"), dica, placement="left"),
                class_="d-flex justify-content-between align-items-center w-100",
            )
        ),
        ui.output_ui(id_saida),
    )


@module.ui
def pag_visao_geral_ui() -> ui.Tag:
    # A primeira tela é o resumo: três números, um cartão por banco e dois gráficos. O detalhe de
    # classe, documento e movimento fica em Processos.
    return ui.div(
        ui.card(
            ui.div(
                filtro_bancos(4),
                filtro_tribunais(3),
                filtro(
                    ui.input_date_range(
                        "periodo",
                        "Comunicações entre",
                        start=INICIO_PADRAO,
                        end=REF,
                        format="dd/mm/yyyy",
                        language="pt-BR",
                        separator="a",
                    ),
                    4,
                ),
                botao_limpar(),
                class_="filtros-jur",
            ),
            class_="my-4",
        ),
        ui.output_ui("kpis"),
        ui.output_ui("cards_bancos"),
        ui.layout_columns(
            _cartao_grafico(
                "Comunicações por dia", "graf_por_dia", "Data de disponibilização no DJEN, empilhada por banco."
            ),
            _cartao_grafico(
                "Carteira por banco e tribunal", "graf_mapa", "Quantos processos de cada banco há em cada TJ."
            ),
            col_widths=(7, 5),
            class_="mb-4",
        ),
        class_="jur-modulo",
    )


@module.server
def pag_visao_geral_server(input, output, session, base):
    @reactive.calc
    def periodo():
        inicio, fim = input.periodo() or (INICIO_PADRAO, REF)
        return inicio or INICIO_PADRAO, fim or REF

    @reactive.calc
    def recorte():
        inicio, fim = periodo()
        return recortar(base(), list(input.bancos()), list(input.tribunais()), inicio, fim)

    @reactive.calc
    def recorte_sem_banco():
        # Os cards por banco mostram todos os bancos: eles mesmos são o filtro de banco.
        inicio, fim = periodo()
        return recortar(base(), [], list(input.tribunais()), inicio, fim)

    @reactive.effect
    @reactive.event(input.bt_limpar)
    def _limpar():
        limpar_bancos_tribunais()
        ui.update_date_range("periodo", start=INICIO_PADRAO, end=REF)

    def _ligar_card(banco: str, sigla: str) -> None:
        @reactive.effect
        @reactive.event(input[f"so_{sigla}"])
        def _():
            escolhido = [] if list(input.bancos()) == [banco] else [banco]
            ui.update_selectize("bancos", selected=escolhido)

    for banco, (_cor, sigla) in BANCOS.items():
        _ligar_card(banco, sigla)

    @render.ui
    def kpis():
        r = recorte()
        inicio, fim = periodo()
        com_datajud = r.processos.filter(pl.col("situacao_datajud") == "ok").height
        intimacoes = r.comunicacoes.filter(pl.col("tipo").str.contains("(?i)intima")).height
        return ui.layout_columns(
            ui.value_box(
                "Processos na carteira",
                dados.inteiro(r.processos.height),
                ui.p(f"{dados.inteiro(com_datajud)} com cadastro no DataJud"),
                showcase=icon_svg("scale-balanced"),
                theme=TEMA,
            ),
            ui.value_box(
                "Comunicações no período",
                dados.inteiro(r.comunicacoes.height),
                ui.p(f"{dados.data_br(inicio)} a {dados.data_br(fim)} · {dados.inteiro(intimacoes)} intimações"),
                showcase=icon_svg("envelope-open-text"),
                theme=TEMA,
            ),
            ui.value_box(
                f"Parados há {dados.DIAS_PARADO}+ dias",
                dados.inteiro(parados(r.processos).height),
                ui.p("sem movimento no DataJud até a última coleta"),
                showcase=icon_svg("hourglass-half"),
                theme=ui.value_box_theme(bg=DOURADO, fg="#fff"),
            ),
            col_widths=(4, 4, 4),
        )

    @render.ui
    def cards_bancos():
        escolhidos = set(input.bancos())
        cards = []
        for linha in resumo_por_banco(recorte_sem_banco()):
            banco = linha["banco"]
            cor, sigla = BANCOS[banco]
            cards.append(
                ui.value_box(
                    banco,
                    dados.inteiro(linha["processos"]),
                    ui.p(
                        f"{dados.inteiro(linha['comunicacoes'])} comunicações · ",
                        ui.tags.b(f"{dados.inteiro(linha['parados'])} parados"),
                    ),
                    ui.input_action_link(
                        f"so_{sigla}",
                        "Mostrar todos" if escolhidos == {banco} else "Ver só este banco",
                        class_="link-banco",
                    ),
                    showcase=selo_banco(banco, tamanho="selo-grande"),
                    showcase_layout="left center",
                    theme=ui.value_box_theme(bg="#fff", fg=TEXTO_ESCURO),
                    class_="valuebox-banco" + (" valuebox-banco-ativo" if banco in escolhidos else ""),
                    style=f"--cor-banco:{cor}",
                )
            )
        return ui.layout_column_wrap(*cards, width="210px", fill=False, class_="cards-bancos-jur")

    @render.ui
    def graf_por_dia():
        r = recorte()
        if not r.comunicacoes.height:
            return graficos.vazio()
        dias, series = series_por_dia(r.comunicacoes, *periodo())
        return graficos.renderizar(graficos.barras_empilhadas_por_dia(dias, series, dados.CORES_BANCO), "320px")

    @render.ui
    def graf_mapa():
        r = recorte()
        if not r.processos.height:
            return graficos.vazio()
        bancos = [b for b in dados.BANCOS if not input.bancos() or b in input.bancos()]
        tribunais = [t for t in dados.TRIBUNAIS if not input.tribunais() or t in input.tribunais()]
        return graficos.renderizar(graficos.mapa_calor(bancos, tribunais, valores_mapa(r.processos)), "320px")
