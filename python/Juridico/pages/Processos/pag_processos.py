import io
from datetime import date

from faicons import icon_svg
from shiny import module, reactive, render, ui
from shiny.module import resolve_id

from core import dados, graficos, linha_tempo
from core.cores import CREME, TEXTO_ESCURO
from core.filtros import botao_limpar, filtro, filtro_bancos, filtro_tribunais, limpar_bancos_tribunais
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

TEMA_CADASTRO = ui.value_box_theme(bg=CREME, fg=TEXTO_ESCURO)
SITUACAO_DATAJUD = {
    "ok": ("DataJud ok", "selo-ok"),
    "sem registro": ("Sem registro no DataJud", "selo-aviso"),
    "erro": ("DataJud: tentar de novo", "selo-aviso"),
}


@module.ui
def pag_processos_ui() -> ui.Tag:
    return ui.div(
        ui.card(
            ui.div(
                filtro_bancos(3),
                filtro_tribunais(3),
                filtro(ui.input_text("busca", "Buscar", placeholder="Número, classe ou órgão"), 3),
                filtro(ui.input_switch("so_parados", f"Só parados há {dados.DIAS_PARADO}+ dias"), 2),
                botao_limpar(),
                class_="filtros-jur",
            ),
            class_="my-4",
        ),
        ui.card(
            ui.card_header(
                ui.div(
                    ui.span("Carteira ", ui.output_text("qtd", inline=True)),
                    ui.download_button(
                        "exportar", None, icon=icon_svg("download", a11y="deco"), class_="btn-exportar-jur ms-auto"
                    ),
                    class_="d-flex justify-content-between align-items-center",
                ),
            ),
            ui.div(ui.output_data_frame("tabela"), class_="tabela-resize"),
            ui.output_ui("controles_tabela"),
            ui.output_ui("css_largura_tabela"),
            ui.card_footer(
                f"Clique numa linha para ver o processo. Em destaque: parados há {dados.DIAS_PARADO}+ dias.",
                class_="text-muted small",
            ),
        ),
        ui.div(
            ui.card(
                ui.card_header(ui.output_ui("titulo_processo")),
                ui.output_ui("cadastro"),
                ui.navset_underline(
                    ui.nav_panel(
                        "Linha do tempo",
                        ui.output_data_frame("linha_do_tempo"),
                        ui.output_ui("css_linha_do_tempo"),
                    ),
                    ui.nav_panel("Movimentos por mês", ui.output_ui("graf_mensal")),
                    id="abas_processo",
                ),
                class_="my-4",
            ),
            id=resolve_id("detalhe"),
        ),
        class_="jur-modulo",
    )


@module.server
def pag_processos_server(input, output, session, base, ir_consulta):
    @reactive.calc
    def lista():
        return recortar(base(), list(input.bancos()), list(input.tribunais()), input.busca(), input.so_parados())

    paginador = TabelaPaginada("pag_processos", input, session)

    @reactive.effect
    @reactive.event(input.bancos, input.tribunais, input.busca, input.so_parados)
    def _volta_pagina():
        paginador.reiniciar()

    @reactive.effect
    @reactive.event(input.bt_limpar)
    def _limpar():
        limpar_bancos_tribunais()
        ui.update_text("busca", value="")
        ui.update_switch("so_parados", value=False)

    @render.text
    def qtd():
        return f"({dados.inteiro(lista().height)})"

    @render.data_frame
    def tabela():
        exibir, estilos = tabela_exibicao(lista())
        fatia, estilos_fatia = paginador.fatiar_com_estilos(exibir, estilos)
        return render.DataTable(
            fatia, styles=estilos_fatia, height="50vh", summary=False, filters=False, selection_mode="row"
        )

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
        selecionadas = tabela.data_view(selected=True)
        if len(selecionadas):
            return selecionadas["Número"].iloc[0]
        return lista()["numero"][0] if lista().height else None

    @reactive.calc
    def escolhido() -> dict | None:
        return processo(base(), numero_escolhido())

    @reactive.effect
    @reactive.event(tabela.cell_selection)
    async def _rolar_ate_o_processo():
        if (tabela.cell_selection() or {}).get("rows"):
            await session.send_custom_message("rolarAte", {"id": session.ns("detalhe")})

    @render.ui
    def titulo_processo():
        p = escolhido()
        if not p:
            return ui.span("Nenhum processo nos filtros")
        situacao, classe = SITUACAO_DATAJUD.get(p["situacao_datajud"], ("DataJud", "selo-aviso"))
        return ui.div(
            ui.div(
                *[selo_banco(b, com_nome=True) for b in p["bancos"].split(", ")],
                ui.tags.strong(p["numero"], class_="numero-cnj"),
                ui.span(p["tribunal"], class_="selo"),
                ui.span(situacao, class_=f"selo {classe}"),
                class_="cabecalho-processo-esq",
            ),
            ui.input_action_link(
                "ir_consulta", ui.span(icon_svg("rotate", a11y="deco"), " Atualizar ao vivo"), class_="btn-link-jur"
            ),
            class_="cabecalho-processo",
        )

    @render.ui
    def cadastro():
        p = escolhido()
        if not p:
            return ui.div()
        dias = p["dias_sem_movimento"]
        parado = dias is not None and dias >= dados.DIAS_PARADO
        return ui.layout_columns(
            ui.value_box(
                "Classe",
                p["classe"],
                ui.p(
                    f"{p['comunicacoes']} {'comunicação' if p['comunicacoes'] == 1 else 'comunicações'}"
                    f" · última: {p['ultimo_tipo']}"
                ),
                showcase=icon_svg("tag"),
                theme=TEMA_CADASTRO,
                class_="kpi-texto",
            ),
            ui.value_box(
                "Órgão julgador",
                p["orgao_julgador"] or p["orgao"],
                ui.p(f"Grau: {p['grau'] or '-'}"),
                showcase=icon_svg("building-columns"),
                theme=TEMA_CADASTRO,
                class_="kpi-texto",
            ),
            ui.value_box(
                "Ajuizamento",
                dados.data_br(p["data_ajuizamento"]),
                ui.p(f"DJEN de {dados.data_br(p['primeira_comunicacao'])} a {dados.data_br(p['ultima_comunicacao'])}"),
                showcase=icon_svg("calendar-days"),
                theme=TEMA_CADASTRO,
                class_="kpi-texto",
            ),
            ui.value_box(
                "Último movimento",
                p["ultimo_movimento"] or "Sem movimento",
                ui.p(
                    dados.data_br(p["ultimo_movimento_dia"]),
                    ui.span(f" · há {dias} dias", class_="parado-jur" if parado else None) if dias is not None else "",
                ),
                showcase=icon_svg("hourglass-half" if parado else "clock"),
                theme=TEMA_CADASTRO,
                class_="kpi-texto",
            ),
            col_widths=(3, 3, 3, 3),
        )

    @render.data_frame
    def linha_do_tempo():
        numero = numero_escolhido()
        return linha_tempo.tabela_eventos(dados.linha_do_tempo(base(), numero) if numero else [])

    @render.ui
    def css_linha_do_tempo():
        return ui.tags.style(linha_tempo.css_larguras(f"#{session.ns('linha_do_tempo')}"))

    @render.ui
    def graf_mensal():
        numero = numero_escolhido()
        meses, valores = movimentos_por_mes(base(), numero) if numero else ([], [])
        if not meses:
            return graficos.vazio("Sem movimentos no DataJud.")
        return graficos.renderizar(graficos.barras_mensais(meses, valores, "Movimentos"), "260px")

    @reactive.effect
    @reactive.event(input.ir_consulta)
    async def _ir_para_consulta():
        if numero_escolhido():
            await ir_consulta(numero_escolhido())
