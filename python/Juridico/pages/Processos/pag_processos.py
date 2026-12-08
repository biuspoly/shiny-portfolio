import io
from datetime import date

from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados, graficos, linha_tempo
from core.filtros import grupo
from core.largura_tabela import gerar_css_larguras
from core.selo_banco import selo_banco
from core.tabela_paginada import TabelaPaginada
from pages.Processos.Dados.dados_processos import (
    COLUNAS,
    movimentos_por_mes,
    processo,
    recortar,
    tabela_exibicao,
    tabela_exportar,
)

SITUACAO_DATAJUD = {
    "ok": ("DataJud ok", "selo-ok"),
    "sem registro": ("Sem registro no DataJud", "selo-aviso"),
    "erro": ("DataJud: tentar de novo", "selo-aviso"),
}


TEMA_FICHA = ui.value_box_theme(bg="#fff", fg="#2b2523")


def _campo(rotulo: str, valor, detalhe, icone: str) -> ui.Tag:
    return ui.value_box(
        rotulo,
        valor or "-",
        ui.p(detalhe),
        theme=TEMA_FICHA,
        class_="campo-ficha",
    )


@module.ui
def pag_processos_lateral() -> ui.Tag:
    return ui.TagList(
        grupo(
            "Buscar",
            ui.input_text("busca", None, placeholder="Número, classe ou órgão", width="100%"),
        ),
        grupo(
            "Situação",
            ui.input_switch("so_parados", f"Só parados há {dados.DIAS_PARADO}+ dias"),
        ),
    )


@module.ui
def pag_processos_ui() -> ui.Tag:
    return ui.div(
        ui.layout_columns(
            ui.card(
                ui.card_header(
                    ui.span("Carteira ", ui.output_text("qtd", inline=True)),
                    ui.download_button(
                        "exportar",
                        None,
                        icon=icon_svg("download", a11y="deco"),
                        class_="btn-exportar-jur",
                        title="Exportar a carteira filtrada (Excel)",
                    ),
                    class_="cabecalho-cartao",
                ),
                ui.div(ui.output_data_frame("tabela"), class_="tabela-resize"),
                ui.output_ui("controles_tabela"),
                ui.output_ui("css_largura_tabela"),
                ui.p(
                    f"Clique numa linha para abrir a ficha. Em destaque: parados há {dados.DIAS_PARADO}+ dias.",
                    class_="text-muted small mb-0 mt-2",
                ),
            ),
            ui.card(
                ui.card_header(ui.output_ui("titulo_processo"), class_="cabecalho-ficha"),
                ui.output_ui("cadastro"),
                ui.accordion(
                    ui.accordion_panel(
                        ui.output_text("titulo_linha_do_tempo"),
                        ui.output_data_frame("linha_do_tempo"),
                        ui.output_ui("css_linha_do_tempo"),
                        value="tempo",
                        icon=icon_svg("timeline", a11y="deco"),
                    ),
                    ui.accordion_panel(
                        "Movimentos por mês",
                        ui.output_ui("graf_mensal"),
                        value="meses",
                        icon=icon_svg("chart-column", a11y="deco"),
                    ),
                    open="tempo",
                    class_="acordeao-ficha",
                ),
                class_="ficha-processo",
            ),
            col_widths=(7, 5),
        ),
        class_="jur-modulo",
    )


@module.server
def pag_processos_server(input, output, session, base, bancos, tribunais, limpar, pedido_processo, ir_consulta):
    @reactive.calc
    def lista():
        return recortar(base(), bancos(), tribunais(), input.busca(), input.so_parados())

    paginador = TabelaPaginada("pag_processos", input, session)
    fixado = reactive.value(None)  # processo aberto de fora (Visão Geral), até clicarem na tabela

    @reactive.effect
    @reactive.event(bancos, tribunais, input.busca, input.so_parados)
    def _volta_pagina():
        paginador.reiniciar()
        fixado.set(None)

    @reactive.effect
    @reactive.event(limpar, ignore_init=True)
    def _limpar():
        ui.update_text("busca", value="")
        ui.update_switch("so_parados", value=False)

    @reactive.effect
    @reactive.event(pedido_processo)
    def _pedido():
        numero, _vez = pedido_processo()
        fixado.set(numero)

    @render.text
    def qtd():
        return f"({dados.inteiro(lista().height)})"

    @render.data_frame
    def tabela():
        exibir, estilos = tabela_exibicao(lista())
        fatia, estilos_fatia = paginador.fatiar_com_estilos(exibir, estilos)
        return render.DataTable(
            fatia, styles=estilos_fatia, height="62vh", summary=False, filters=False, selection_mode="row"
        )

    @reactive.effect
    @reactive.event(tabela.cell_selection)
    def _clicou():
        if (tabela.cell_selection() or {}).get("rows"):
            fixado.set(None)

    @render.ui
    def controles_tabela():
        return paginador.controles(lista().height)

    @render.ui
    def css_largura_tabela():
        return ui.tags.style(gerar_css_larguras(f"#{session.ns('tabela')}", COLUNAS))

    @render.download_button(filename=lambda: f"carteira-juridico-{date.today().isoformat()}.xlsx")
    def exportar():
        buffer = io.BytesIO()
        tabela_exportar(lista()).to_excel(buffer, index=False, engine="openpyxl")
        yield buffer.getvalue()

    @reactive.calc
    def numero_escolhido() -> str | None:
        if fixado():
            return fixado()
        selecionadas = tabela.data_view(selected=True)
        if len(selecionadas):
            return selecionadas["Número"].iloc[0]
        return lista()["numero"][0] if lista().height else None

    @reactive.calc
    def escolhido() -> dict | None:
        return processo(base(), numero_escolhido())

    @render.ui
    def titulo_processo():
        p = escolhido()
        if not p:
            return ui.span("Nenhum processo nos filtros")
        situacao, classe = SITUACAO_DATAJUD.get(p["situacao_datajud"], ("DataJud", "selo-aviso"))
        return ui.div(
            ui.div(
                *[selo_banco(b) for b in p["bancos"].split(", ")],
                ui.tags.strong(p["numero"], class_="numero-cnj"),
                class_="ficha-numero",
            ),
            ui.div(
                ui.span(p["bancos"], class_="selo selo-assunto"),
                ui.span(p["tribunal"], class_="selo"),
                ui.span(situacao, class_=f"selo {classe}"),
                ui.input_action_link(
                    "ir_consulta",
                    ui.span(icon_svg("rotate", a11y="deco"), " Atualizar ao vivo"),
                    class_="btn-link-jur ms-auto",
                ),
                class_="selos",
            ),
        )

    @render.ui
    def cadastro():
        p = escolhido()
        if not p:
            return ui.div()
        dias = p["dias_sem_movimento"]
        parado = dias is not None and dias >= dados.DIAS_PARADO
        comunicacoes = "comunicação" if p["comunicacoes"] == 1 else "comunicações"
        return ui.layout_columns(
            _campo("Classe", p["classe"], f"{p['comunicacoes']} {comunicacoes} · última: {p['ultimo_tipo']}", "tag"),
            _campo(
                "Órgão julgador", p["orgao_julgador"] or p["orgao"], f"Grau: {p['grau'] or '-'}", "building-columns"
            ),
            _campo(
                "Ajuizamento",
                dados.data_br(p["data_ajuizamento"]),
                f"DJEN de {dados.data_br(p['primeira_comunicacao'])} a {dados.data_br(p['ultima_comunicacao'])}",
                "calendar-days",
            ),
            _campo(
                "Último movimento",
                p["ultimo_movimento"] or "Sem movimento",
                ui.span(
                    dados.data_br(p["ultimo_movimento_dia"]),
                    ui.span(f" · há {dias} dias", class_="parado-jur" if parado else None) if dias is not None else "",
                ),
                "hourglass-half" if parado else "clock",
            ),
            col_widths=(6, 6, 6, 6),
            class_="campos-ficha",
        )

    @reactive.calc
    def eventos() -> list[dict]:
        numero = numero_escolhido()
        return dados.linha_do_tempo(base(), numero) if numero else []

    @render.text
    def titulo_linha_do_tempo():
        return f"Linha do tempo ({dados.inteiro(len(eventos()))} eventos)"

    @render.data_frame
    def linha_do_tempo():
        return linha_tempo.tabela_eventos(eventos(), altura="40vh", com_detalhe=False)

    @render.ui
    def css_linha_do_tempo():
        return ui.tags.style(linha_tempo.css_larguras(f"#{session.ns('linha_do_tempo')}", com_detalhe=False))

    @render.ui
    def graf_mensal():
        numero = numero_escolhido()
        meses, valores = movimentos_por_mes(base(), numero) if numero else ([], [])
        if not meses:
            return graficos.vazio("Sem movimentos no DataJud.")
        return graficos.renderizar(graficos.barras_mensais(meses, valores, "Movimentos"), "220px")

    @reactive.effect
    @reactive.event(input.ir_consulta)
    async def _ir_para_consulta():
        if numero_escolhido():
            await ir_consulta(numero_escolhido())
