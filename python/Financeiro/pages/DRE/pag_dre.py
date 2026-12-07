"""DRE gerencial: o resultado do período por grupo e conta, com análise vertical e horizontal,
comparação com o orçado ou com outro período, a cascata do resultado e a evolução mensal."""

from __future__ import annotations

import io
from datetime import datetime

import polars as pl
from faicons import icon_svg
from shiny import module, reactive, render, ui

from core.compat import para_pandas
from core.cores import (
    DESTAQUE,
    ROXO_CLARO,
    SIDEBAR_BG,
    VALOR_NEGATIVO,
    VALOR_POSITIVO,
    VALOR_PREVISTO,
)
from core.graficos import renderizar
from core.secao import titulo_secao
from pages.PPF.Dados import dados_ppf as dp

from .Dados import dados_dre as dd

VALOR_NAVSET = "dre"
ICONE_EXCEL = "img/ppf/excel-verde.svg"

# Os cartões do topo: (código, título, ícone, base da margem).
KPIS = [
    ("RL", "Receita Líquida", "sack-dollar", "1"),
    ("LB", "Lucro Bruto", "scale-balanced", "RL"),
    ("EBITDA", "EBITDA", "chart-line", "RL"),
    ("LL", "Lucro Líquido", "trophy", "RL"),
]
# A cascata: (código, rótulo curto, é total?).
CASCATA = [
    ("1", "Receita Bruta", True),
    ("2", "Deduções", False),
    ("RL", "Receita Líquida", True),
    ("3", "CMV", False),
    ("LB", "Lucro Bruto", True),
    ("4", "Comerciais", False),
    ("5", "Logísticas", False),
    ("6", "Administrativas", False),
    ("EBITDA", "EBITDA", True),
    ("7", "D&A", False),
    ("8", "Financeiro", False),
    ("9", "IR/CSLL", False),
    ("LL", "Lucro Líquido", True),
]
MARGENS = [
    ("LB", "Margem Bruta", SIDEBAR_BG),
    ("EBITDA", "Margem EBITDA", DESTAQUE),
    ("LL", "Margem Líquida", VALOR_POSITIVO),
]
GRUPOS_DESPESA = ("4", "5", "6")


# --- peças de apresentação ----------------------------------------------------------------------
def _estilos_da_linha(posicao: int, linha: dd.LinhaDRE) -> list[dict]:
    """O desenho de cada tipo de linha nas grades (render.data_frame), igual ao da tabela da DRE."""
    if linha.codigo == "LL":
        estilo = {"background-color": SIDEBAR_BG, "color": "#fff", "font-weight": "700"}
    elif linha.tipo == "subtotal":
        estilo = {"background-color": "#F2EBF9", "color": SIDEBAR_BG, "font-weight": "700"}
    elif linha.tipo == "grupo":
        estilo = {"background-color": "#faf8fc", "font-weight": "700"}
    else:
        estilo = {"color": "#444"}
    return [{"rows": [posicao], "style": estilo}]


def _classe_valor(valor: float, tipo: str) -> str:
    return "dre-negativo" if tipo != "conta" and tipo != "grupo" and valor < -0.5 else ""


def _variacao(delta: float, delta_pct: float | None, milhares: bool):
    if abs(delta) < 0.5:
        return ui.tags.td("-", class_="dre-num dre-neutro"), ui.tags.td("-", class_="dre-num dre-neutro")
    classe = "dre-favoravel" if delta > 0 else "dre-desfavoravel"
    return (
        ui.tags.td(dd.reais(delta, milhares, sinal=True), class_=f"dre-num {classe}"),
        ui.tags.td(dd.pct(delta_pct, sinal=True), class_=f"dre-num {classe}"),
    )


def _barra_variacao(delta_pct: float | None, delta: float):
    """Barra centrada: para a direita (verde) melhora o resultado, para a esquerda (vermelho) piora."""
    if delta_pct is None or abs(delta) < 0.5:
        return ui.tags.td(class_="dre-barra-cel")
    largura = min(abs(delta_pct), 0.25) / 0.25 * 50
    lado = "dre-barra-pos" if delta > 0 else "dre-barra-neg"
    return ui.tags.td(
        ui.div(ui.div(class_=f"dre-barra {lado}", style=f"width:{largura:.1f}%"), class_="dre-barra-trilho"),
        class_="dre-barra-cel",
    )


def _sparkline(serie: list[float], tipo: str) -> ui.Tag:
    """Tendência dos 12 meses em SVG. Contas e grupos de despesa em módulo (a altura é o tamanho do gasto)."""
    if not serie or all(abs(v) < 0.5 for v in serie):
        return ui.span()
    valores = [abs(v) for v in serie] if tipo in ("grupo", "conta") and max(serie) <= 0 else serie
    largura, altura = 70, 20
    menor, maior = min(valores), max(valores)
    faixa = (maior - menor) or 1.0
    passo = largura / max(len(valores) - 1, 1)
    pontos = [(i * passo, altura - 2 - (v - menor) / faixa * (altura - 4)) for i, v in enumerate(valores)]
    caminho = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
    ultimo_x, ultimo_y = pontos[-1]
    cor = VALOR_NEGATIVO if tipo == "subtotal" and serie[-1] < 0 else SIDEBAR_BG
    return ui.HTML(
        f'<svg class="dre-spark" width="{largura}" height="{altura}" viewBox="-2 0 {largura + 4} {altura}">'
        f'<polyline points="{caminho}" fill="none" stroke="{cor}" stroke-width="1.5" stroke-linejoin="round"/>'
        f'<circle cx="{ultimo_x:.1f}" cy="{ultimo_y:.1f}" r="2.2" fill="{cor}"/></svg>'
    )


def _detalhe_da_conta(codigo: str, rotulo: str, detalhe: list[tuple[str, float]], titulo_detalhe: str, milhares: bool):
    total = sum(v for _n, v in detalhe) or 0.0
    corpo = [
        ui.tags.tr(
            ui.tags.td(nome),
            ui.tags.td(dd.reais(valor, milhares), class_="dre-num"),
            ui.tags.td(dd.pct(valor / total) if abs(total) > 0.5 else "-", class_="dre-num"),
        )
        for nome, valor in detalhe
    ]
    conteudo = ui.div(
        ui.div(titulo_detalhe, class_="dre-pop-secao"),
        ui.tags.table(
            ui.tags.thead(
                ui.tags.tr(ui.tags.th(""), ui.tags.th("Valor", class_="dre-num"), ui.tags.th("%", class_="dre-num"))
            ),
            ui.tags.tbody(*corpo),
            class_="dre-pop-tabela",
        ),
    )
    return ui.popover(
        ui.span(rotulo, class_="dre-conta-nome", tabindex="0"),
        conteudo,
        title=f"{codigo} · {rotulo}",
        placement="right",
    )


def _kpi(codigo, titulo, icone, base_margem, atual, comparado, serie, rotulo_comp):
    valor = atual.get(codigo, 0.0)
    base = atual.get(base_margem, 0.0)
    margem = valor / base if abs(base) > 0.5 else None
    delta_pct = dd.variacao(valor, comparado.get(codigo, 0.0))
    if delta_pct is None:
        selo = ui.span("sem comparativo", class_="dre-kpi-selo")
    else:
        seta = "▲" if delta_pct > 0 else "▼"
        selo = ui.span(
            f"{seta} {dd.pct(abs(delta_pct))} vs {rotulo_comp}",
            class_="dre-kpi-selo " + ("dre-kpi-bom" if delta_pct > 0 else "dre-kpi-ruim"),
        )
    rotulo_margem = "Margem bruta" if codigo == "LB" else "Margem" if codigo != "RL" else "da receita bruta"
    linha_margem = (
        ui.span(f"{dd.pct(margem)} {rotulo_margem}" if codigo == "RL" else f"{rotulo_margem} {dd.pct(margem)}")
        if margem is not None
        else None
    )
    cor = "rgba(255,255,255,0.9)"
    grafico = renderizar(
        {
            "animation": False,
            "grid": {"left": 0, "right": 0, "top": 4, "bottom": 0},
            "xAxis": {"type": "category", "show": False, "boundaryGap": False, "data": list(range(len(serie)))},
            "yAxis": {"type": "value", "show": False, "scale": True},
            "tooltip": {"show": False},
            "series": [
                {
                    "type": "line",
                    "data": [round(v, 2) for v in serie],
                    "smooth": True,
                    "symbol": "none",
                    "lineStyle": {"color": cor, "width": 1.6},
                    "areaStyle": {"color": "rgba(255,255,255,0.18)"},
                }
            ],
        },
        altura="44px",
    )
    return ui.value_box(
        ui.span(icon_svg(icone, a11y="deco"), titulo, class_="dre-kpi-titulo"),
        dd.reais_compacto(valor),
        ui.div(linha_margem, selo, class_="dre-kpi-rodape"),
        showcase=grafico,
        showcase_layout="bottom",
        theme=ui.value_box_theme(bg=VALOR_NEGATIVO if valor < 0 and codigo != "RL" else SIDEBAR_BG, fg="#fff"),
        class_="dre-kpi" + (" dre-kpi-prejuizo" if valor < 0 and codigo != "RL" else ""),
        full_screen=False,
        fill=False,
    )


# --- gráficos -----------------------------------------------------------------------------------
def _eixo_reais():
    return {
        "type": "value",
        "axisLabel": {"formatter": "fmt:eixoCompacto", "fontSize": 10},
        "splitLine": {"lineStyle": {"color": "#eee"}},
    }


def _grafico_cascata(valores: dict[str, float]):
    nomes, base, positivo, negativo = [], [], [], []
    nivel = 0.0
    for codigo, rotulo, total in CASCATA:
        valor = valores.get(codigo, 0.0)
        nomes.append(rotulo)
        if total:
            cor = SIDEBAR_BG if valor >= 0 else VALOR_NEGATIVO
            inicio, fim = 0.0, valor
            texto = dd.reais_compacto(valor)
            nivel = valor
        else:
            cor = VALOR_POSITIVO if valor >= 0 else VALOR_NEGATIVO
            inicio, fim = nivel, nivel + valor
            texto = ("+" if valor >= 0 else "") + dd.reais_compacto(valor)
            nivel = fim
        baixo, alto = min(inicio, fim), max(inicio, fim)
        item = {
            "itemStyle": {"color": cor, "borderRadius": 2},
            "texto": texto,
            "rotulo": dd.reais_compacto(valor).replace("R$ ", ""),
        }
        # Pilhas separadas por sinal (padrão do ECharts): uma base transparente até o começo da
        # barra e a barra visível; quando a etapa cruza o zero, uma parte vai para cada lado.
        if baixo >= 0:
            base.append(round(baixo, 2))
            positivo.append({"value": round(alto - baixo, 2), **item})
            negativo.append({"value": 0, "texto": texto})
        elif alto <= 0:
            base.append(round(alto, 2))
            positivo.append({"value": 0, "texto": texto})
            negativo.append({"value": round(baixo - alto, 2), **item})
        else:
            base.append(0)
            positivo.append({"value": round(alto, 2), **item})
            negativo.append({"value": round(baixo, 2), **{k: v for k, v in item.items() if k != "rotulo"}})
    rotulo = {"show": True, "position": "top", "fontSize": 9, "color": "#555", "formatter": "fmt:rotuloCascata"}
    return renderizar(
        {
            "grid": {"left": 8, "right": 8, "top": 24, "bottom": 8, "containLabel": True},
            "tooltip": {"trigger": "item", "formatter": "fmt:cascata"},
            "xAxis": {
                "type": "category",
                "data": nomes,
                "axisLabel": {"interval": 0, "rotate": 35, "fontSize": 10},
                "axisTick": {"show": False},
            },
            "yAxis": _eixo_reais(),
            "series": [
                {
                    "type": "bar",
                    "stack": "c",
                    "data": base,
                    "itemStyle": {"color": "transparent"},
                    "tooltip": {"show": False},
                    "emphasis": {"disabled": True},
                },
                {"type": "bar", "stack": "c", "data": positivo, "barWidth": "62%", "label": rotulo},
                {"type": "bar", "stack": "c", "data": negativo, "barWidth": "62%"},
            ],
        },
        altura="360px",
    )


def _grafico_margens(meses: tuple[int, ...], serie: list[dict[str, float]]):
    series = []
    for codigo, nome, cor in MARGENS:
        dados = [round(m.get(codigo, 0.0) / m["RL"] * 100, 2) if abs(m.get("RL", 0.0)) > 0.5 else None for m in serie]
        series.append(
            {
                "name": nome,
                "type": "line",
                "data": dados,
                "smooth": True,
                "symbolSize": 5,
                "lineStyle": {"width": 2, "color": cor},
                "itemStyle": {"color": cor},
                **(
                    {
                        "markLine": {
                            "silent": True,
                            "symbol": "none",
                            "data": [{"yAxis": 0}],
                            "lineStyle": {"color": "#999", "type": "dashed"},
                            "label": {"show": False},
                        }
                    }
                    if codigo == "LL"
                    else {}
                ),
            }
        )
    return renderizar(
        {
            "grid": {"left": 8, "right": 12, "top": 36, "bottom": 8, "containLabel": True},
            "legend": {"top": 0, "textStyle": {"fontSize": 11}},
            "tooltip": {"trigger": "axis", "valueFormatter": "fmt:pct"},
            "xAxis": {"type": "category", "data": [dd.rotulo_mes(m) for m in meses], "axisLabel": {"fontSize": 10}},
            "yAxis": {
                "type": "value",
                "axisLabel": {"formatter": "fmt:eixoPct", "fontSize": 10},
                "splitLine": {"lineStyle": {"color": "#eee"}},
            },
            "series": series,
        },
        altura="360px",
    )


def _grafico_despesas(linhas: list[dd.LinhaDRE], rotulo_atual: str, rotulo_comp: str):
    contas = sorted(
        (linha for linha in linhas if linha.tipo == "conta" and linha.grupo in GRUPOS_DESPESA),
        key=lambda linha: abs(linha.atual),
    )

    def _item(conta: dd.LinhaDRE) -> dict:
        """A barra do período com a variação do gasto ao lado: vermelho subiu, verde caiu."""
        item = {"value": round(abs(conta.atual), 2)}
        if abs(conta.comparado) > 0.5:
            gasto = abs(conta.atual) / abs(conta.comparado) - 1
            item["label"] = {
                "show": True,
                "position": "right",
                "fontSize": 9,
                "formatter": dd.pct(gasto, sinal=True),
                "color": VALOR_NEGATIVO if gasto > 0.005 else VALOR_POSITIVO if gasto < -0.005 else "#888",
            }
        return item

    return renderizar(
        {
            "grid": {"left": 8, "right": 16, "top": 30, "bottom": 8, "containLabel": True},
            "legend": {"top": 0, "textStyle": {"fontSize": 11}, "data": [rotulo_atual, rotulo_comp]},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "fmt:reais"},
            "xAxis": _eixo_reais(),
            "yAxis": {"type": "category", "data": [c.rotulo for c in contas], "axisLabel": {"fontSize": 10}},
            "series": [
                {
                    "name": rotulo_atual,
                    "type": "bar",
                    "data": [_item(c) for c in contas],
                    "itemStyle": {"color": SIDEBAR_BG},
                    "barGap": "10%",
                },
                {
                    "name": rotulo_comp,
                    "type": "bar",
                    "data": [round(abs(c.comparado), 2) for c in contas],
                    "itemStyle": {"color": ROXO_CLARO},
                },
            ],
        },
        altura=f"{max(360, 26 * len(contas) + 60)}px",
    )


def _grafico_evolucao(meses: tuple[int, ...], serie: list[dict[str, float]], orcado: list[dict[str, float]]):
    return renderizar(
        {
            "grid": {"left": 8, "right": 8, "top": 36, "bottom": 8, "containLabel": True},
            "legend": {"top": 0, "textStyle": {"fontSize": 11}},
            "tooltip": {"trigger": "axis", "valueFormatter": "fmt:reais"},
            "xAxis": {"type": "category", "data": [dd.rotulo_mes(m) for m in meses], "axisLabel": {"fontSize": 10}},
            "yAxis": [_eixo_reais(), {**_eixo_reais(), "splitLine": {"show": False}}],
            "series": [
                {
                    "name": "Receita Líquida",
                    "type": "bar",
                    "data": [round(m.get("RL", 0.0), 2) for m in serie],
                    "itemStyle": {"color": ROXO_CLARO, "borderRadius": [3, 3, 0, 0]},
                    "barWidth": "55%",
                },
                {
                    "name": "Receita Líquida orçada",
                    "type": "line",
                    "data": [round(m.get("RL", 0.0), 2) for m in orcado],
                    "symbol": "none",
                    "lineStyle": {"type": "dashed", "color": VALOR_PREVISTO, "width": 1.6},
                    "itemStyle": {"color": VALOR_PREVISTO},
                },
                {
                    "name": "Lucro Líquido",
                    "type": "line",
                    "yAxisIndex": 1,
                    "data": [round(m.get("LL", 0.0), 2) for m in serie],
                    "smooth": True,
                    "lineStyle": {"color": SIDEBAR_BG, "width": 2.2},
                    "itemStyle": {"color": SIDEBAR_BG},
                },
            ],
        },
        altura="340px",
    )


# --- UI -----------------------------------------------------------------------------------------
def _escolhas_de_competencia() -> tuple[dict[str, str], str | None]:
    try:
        meses = dd.meses_disponiveis()
    except Exception:
        meses = []
    escolhas = {str(m): dd.rotulo_mes(m, longo=True) for m in reversed(meses)}
    return escolhas, (str(meses[-1]) if meses else None)


@module.ui
def dre_ui(revenda: str | None = None):
    escolhas, ultima = _escolhas_de_competencia()
    filtros = ui.card(
        ui.card_header(
            titulo_secao(
                "Demonstração do Resultado do Exercício",
                emoji="\U0001f4ca",
                extras=[ui.output_ui("resumo_filtro", class_="ms-auto dre-resumo-filtro")],
            )
        ),
        ui.layout_columns(
            ui.input_select("competencia", "Competência", escolhas, selected=ultima),
            ui.input_radio_buttons("periodo", "Período", dd.PERIODOS, selected="mes", inline=True),
            ui.input_radio_buttons("comparar", "Comparar com", dd.COMPARACOES, selected="orcado", inline=True),
            ui.div(
                ui.input_switch("analiticas", "Contas analíticas", value=True),
                ui.input_switch("milhares", "Valores em R$ mil", value=False),
                class_="dre-chaves",
            ),
            col_widths={"sm": (12, 12, 12, 12), "lg": (2, 4, 3, 3)},
            class_="dre-filtros px-3 pt-2",
        ),
        class_="dre-cartao-filtros",
    )
    tabela = ui.card(
        ui.card_header(
            titulo_secao(
                "Resultado por conta",
                emoji="\U0001f9fe",
                extras=[
                    ui.div(
                        ui.tooltip(
                            ui.span(icon_svg("circle-info", a11y="deco"), class_="dre-ajuda"),
                            "AV% = participação sobre a Receita Líquida. Δ = efeito no resultado: verde melhora, "
                            "vermelho piora (uma despesa que cresce aparece em vermelho). Clique num grupo para "
                            "abrir ou fechar as contas, e no nome de uma conta para ver de onde vem o valor.",
                            placement="left",
                        ),
                        ui.download_button(
                            "baixar",
                            "Excel",
                            icon=ui.tags.img(src=ICONE_EXCEL, class_="ppf-arquivo-icone", alt=""),
                            class_="ppf-arquivo-botao btn-sm",
                        ),
                        class_="ms-auto d-flex align-items-center gap-2",
                    )
                ],
            )
        ),
        ui.output_ui("tabela"),
        full_screen=True,
    )
    graficos = ui.navset_card_underline(
        ui.nav_panel("Cascata", ui.output_ui("g_cascata")),
        ui.nav_panel("Margens", ui.output_ui("g_margens")),
        ui.nav_panel("Despesas", ui.output_ui("g_despesas")),
        id="aba_grafico",
        title=titulo_secao("Do faturamento ao lucro", emoji="\U0001f4c9"),
        full_screen=True,
    )
    evolucao = ui.navset_card_underline(
        ui.nav_panel("Mês a mês", ui.div(ui.output_data_frame("mensal"), class_="dre-grade")),
        ui.nav_panel("Receita × Resultado", ui.output_ui("g_evolucao")),
        ui.nav_panel(
            "Por revenda",
            ui.div(ui.output_data_frame("revendas"), class_="dre-grade"),
            ui.output_ui("nota_revendas"),
        ),
        id="aba_evolucao",
        title=titulo_secao("Evolução: últimos 12 meses", emoji="\U0001f4c5"),
        full_screen=True,
    )
    return ui.div(
        filtros,
        ui.output_ui("kpis"),
        ui.layout_columns(tabela, graficos, col_widths={"sm": (12, 12), "xl": (7, 5)}, class_="dre-linha"),
        evolucao,
        class_="fin-modulo dre-modulo",
    )


# --- servidor -----------------------------------------------------------------------------------
@module.server
def dre_server(input, output, session, revenda_atual=None):
    def _revenda():
        return revenda_atual() if callable(revenda_atual) else revenda_atual

    @reactive.calc
    def base_total():
        return dd.lancamentos()

    @reactive.calc
    def base():
        return dp.filtrar_por_revenda(base_total(), _revenda())

    @reactive.calc
    def referencia() -> int | None:
        escolhida = input.competencia()
        if escolhida:
            return int(escolhida)
        meses = dd.meses_disponiveis(base_total())
        return meses[-1] if meses else None

    @reactive.calc
    def janelas():
        ref = referencia()
        if ref is None:
            return None
        atual = dd.janela_atual(ref, input.periodo())
        return atual, dd.janela_comparativa(atual, input.periodo(), input.comparar())

    @reactive.calc
    def meses_serie() -> tuple[int, ...]:
        ref = referencia()
        return tuple(range(ref - 11, ref + 1)) if ref is not None else ()

    @reactive.calc
    def linhas() -> list[dd.LinhaDRE]:
        if janelas() is None:
            return []
        atual, comp = janelas()
        return dd.linhas(base(), atual, comp, meses_serie())

    @reactive.calc
    def valores():
        por_codigo = {linha.codigo: linha for linha in linhas()}
        return {c: v.atual for c, v in por_codigo.items()}, {c: v.comparado for c, v in por_codigo.items()}

    @reactive.calc
    def serie():
        return dd.serie_mensal(base(), meses_serie())

    def _sem_dados():
        return ui.p("Sem lançamentos da DRE para esta revenda.", class_="text-muted small px-3 py-2")

    @render.ui
    def resumo_filtro():
        if janelas() is None:
            return None
        atual, comp = janelas()
        revenda = _revenda() or ""
        nome = "Todas as revendas" if revenda.upper().startswith("TODAS") else revenda
        return ui.span(
            ui.span(nome, class_="dre-chip"),
            ui.span(atual.rotulo, class_="dre-chip dre-chip-forte"),
            ui.span(f"vs {comp.rotulo}", class_="dre-chip"),
        )

    @render.ui
    def kpis():
        if not linhas():
            return None
        atual, comparado = valores()
        _janela, comp = janelas()
        rotulo_comp = "orçado" if comp.coluna == "orcado" else comp.rotulo
        caixas = [
            _kpi(
                codigo, titulo, icone, base_margem, atual, comparado, [m.get(codigo, 0.0) for m in serie()], rotulo_comp
            )
            for codigo, titulo, icone, base_margem in KPIS
        ]
        return ui.layout_column_wrap(*caixas, width="220px", fill=False, class_="dre-kpis")

    @render.ui
    def tabela():
        todas = linhas()
        if not todas:
            return _sem_dados()
        atual, comp = janelas()
        milhares = input.milhares()
        aberto = input.analiticas()
        detalhes = _detalhes_por_conta(atual)
        cabecalho = ui.tags.thead(
            ui.tags.tr(
                ui.tags.th("Conta"),
                ui.tags.th(atual.rotulo, class_="dre-num"),
                ui.tags.th("AV%", class_="dre-num"),
                ui.tags.th(comp.rotulo, class_="dre-num"),
                ui.tags.th("Δ R$", class_="dre-num"),
                ui.tags.th("Δ %", class_="dre-num"),
                ui.tags.th("", class_="dre-barra-cel"),
                ui.tags.th("12 meses", class_="dre-spark-cel"),
            )
        )
        blocos, bloco = [], []

        def fechar():
            if bloco:
                blocos.append(ui.tags.tbody(*bloco, class_="dre-bloco" + ("" if aberto else " fechado")))
                bloco.clear()

        for linha in todas:
            delta_rs, delta_pc = _variacao(linha.delta, linha.delta_pct, milhares)
            if linha.tipo == "conta":
                nome = (
                    _detalhe_da_conta(
                        linha.codigo, linha.rotulo, detalhes[0].get(linha.codigo, []), detalhes[1], milhares
                    )
                    if detalhes[0].get(linha.codigo)
                    else ui.span(linha.rotulo, class_="dre-conta-nome")
                )
                rotulo = ui.tags.td(ui.span(linha.codigo, class_="dre-codigo"), nome, class_="dre-rotulo")
            elif linha.tipo == "grupo":
                fechar()
                rotulo = ui.tags.td(
                    ui.span(icon_svg("chevron-down", a11y="deco"), class_="dre-seta"), linha.rotulo, class_="dre-rotulo"
                )
            else:
                fechar()
                rotulo = ui.tags.td(f"= {linha.rotulo}", class_="dre-rotulo")
            tr = ui.tags.tr(
                rotulo,
                ui.tags.td(dd.reais(linha.atual, milhares), class_=f"dre-num {_classe_valor(linha.atual, linha.tipo)}"),
                ui.tags.td(dd.pct(linha.av), class_="dre-num dre-av"),
                ui.tags.td(dd.reais(linha.comparado, milhares), class_="dre-num dre-comp"),
                delta_rs,
                delta_pc,
                _barra_variacao(linha.delta_pct, linha.delta),
                ui.tags.td(_sparkline(linha.serie, linha.tipo), class_="dre-spark-cel"),
                class_=f"dre-{linha.tipo}" + (" dre-final" if linha.codigo == "LL" else ""),
                **({"onclick": "this.closest('tbody').classList.toggle('fechado')"} if linha.tipo == "grupo" else {}),
            )
            if linha.tipo == "subtotal":
                blocos.append(ui.tags.tbody(tr, class_="dre-bloco-subtotal"))
            else:
                bloco.append(tr)
        fechar()
        unidade = "Valores em R$ mil" if milhares else "Valores em R$"
        return ui.div(
            ui.tags.table(cabecalho, *blocos, class_="dre-tabela"),
            ui.div(unidade, class_="dre-unidade"),
            class_="dre-tabela-caixa",
        )

    def _detalhes_por_conta(janela: dd.Janela) -> tuple[dict[str, list[tuple[str, float]]], str]:
        """O que abre no nome da conta: a divisão por revenda; com uma revenda só, os meses do período."""
        recorte = base()
        if recorte.is_empty():
            return {}, ""
        revendas = recorte["REVENDA"].unique().to_list()
        if len(revendas) > 1:
            saida: dict[str, list[tuple[str, float]]] = {}
            for nome, valores_rev in dd.por_revenda(recorte, janela):
                for codigo, valor in valores_rev.items():
                    saida.setdefault(codigo, []).append((nome, valor))
            return saida, "Por revenda"
        meses = janela.meses[-6:]
        por_mes = dd.serie_mensal(recorte, meses, janela.coluna)
        saida = {}
        for mes, valores_mes in zip(meses, por_mes):
            for codigo, valor in valores_mes.items():
                saida.setdefault(codigo, []).append((dd.rotulo_mes(mes), valor))
        if len(janela.meses) > len(meses):
            return saida, f"Últimos {len(meses)} meses do período"
        return saida, "Por mês" if len(meses) > 1 else "No mês"

    @render.ui
    def g_cascata():
        if not linhas():
            return _sem_dados()
        return _grafico_cascata(valores()[0])

    @render.ui
    def g_margens():
        if not linhas():
            return _sem_dados()
        return _grafico_margens(meses_serie(), serie())

    @render.ui
    def g_despesas():
        if not linhas():
            return _sem_dados()
        atual, comp = janelas()
        return _grafico_despesas(linhas(), atual.rotulo, comp.rotulo)

    @render.ui
    def g_evolucao():
        if not linhas():
            return _sem_dados()
        orcado = dd.serie_mensal(base(), meses_serie(), "orcado")
        return _grafico_evolucao(meses_serie(), serie(), orcado)

    def _grade(tabela: pl.DataFrame, estilos: list[dict]):
        return render.DataTable(
            para_pandas(tabela),
            styles=estilos,
            width="100%",
            height="auto",
            summary=False,
            filters=False,
            selection_mode="none",
        )

    @render.data_frame
    def mensal():
        if not linhas():
            return None
        meses = meses_serie()
        por_mes = serie()
        milhares = input.milhares()
        analiticas = input.analiticas()
        total: dict[str, float] = {}
        for valores_mes in por_mes:
            for codigo, valor in valores_mes.items():
                total[codigo] = total.get(codigo, 0.0) + valor
        rl_total = total.get("RL") or 0.0
        nomes_meses = [dd.rotulo_mes(m) for m in meses]
        colunas: dict[str, list[str]] = {"Conta": [], **{n: [] for n in nomes_meses}, "Total 12m": [], "AV%": []}
        estilos: list[dict] = [{"cols": list(range(1, len(colunas))), "style": {"text-align": "right"}}]
        posicao = 0
        for linha in linhas():
            if linha.tipo == "conta" and not analiticas:
                continue
            # Espaço inquebrável: o recuo das contas sobrevive ao HTML da grade.
            prefixo = "= " if linha.tipo == "subtotal" else ("\u00a0" * 5 if linha.tipo == "conta" else "")
            colunas["Conta"].append(prefixo + linha.rotulo)
            for nome, valores_mes in zip(nomes_meses, por_mes):
                valor = valores_mes.get(linha.codigo, 0.0)
                colunas[nome].append(dd.reais(valor, milhares))
                if linha.tipo == "subtotal" and valor < -0.5 and linha.codigo != "LL":
                    estilos.append({"rows": [posicao], "cols": [nome], "style": {"color": VALOR_NEGATIVO}})
            valor_total = total.get(linha.codigo, 0.0)
            colunas["Total 12m"].append(dd.reais(valor_total, milhares))
            colunas["AV%"].append(dd.pct(valor_total / rl_total) if abs(rl_total) > 0.5 else "-")
            estilos.extend(_estilos_da_linha(posicao, linha))
            posicao += 1
        estilos.append(
            {"cols": ["Total 12m"], "style": {"font-weight": "700", "border-left": f"2px solid {ROXO_CLARO}"}}
        )
        return _grade(pl.DataFrame(colunas), estilos)

    @render.ui
    def nota_revendas():
        if janelas() is None:
            return None
        return ui.div(
            f"Todas as revendas em {janelas()[0].rotulo}, independentemente da revenda escolhida no topo.",
            class_="dre-unidade px-2",
        )

    @render.data_frame
    def revendas():
        if janelas() is None:
            return None
        atual, _comp = janelas()
        dados = dd.por_revenda(base_total(), atual)
        if not dados:
            return None
        escolhida = (_revenda() or "").upper()
        rl_total = sum(v.get("RL", 0.0) for _n, v in dados) or 1.0

        def margem(v, codigo):
            return v.get(codigo, 0.0) / v["RL"] if abs(v.get("RL", 0.0)) > 0.5 else None

        colunas: dict[str, list[str]] = {
            "Revenda": [],
            "Receita Líquida": [],
            "Participação": [],
            "Lucro Bruto": [],
            "Mg. Bruta": [],
            "EBITDA": [],
            "Mg. EBITDA": [],
            "Lucro Líquido": [],
            "Mg. Líquida": [],
        }
        estilos: list[dict] = [{"cols": list(range(1, len(colunas))), "style": {"text-align": "right"}}]
        for posicao, (nome, v) in enumerate(dados):
            colunas["Revenda"].append(nome)
            colunas["Receita Líquida"].append(dd.reais_compacto(v.get("RL", 0.0)))
            colunas["Participação"].append(dd.pct(v.get("RL", 0.0) / rl_total))
            for coluna_valor, coluna_margem, codigo in (
                ("Lucro Bruto", "Mg. Bruta", "LB"),
                ("EBITDA", "Mg. EBITDA", "EBITDA"),
                ("Lucro Líquido", "Mg. Líquida", "LL"),
            ):
                valor = v.get(codigo, 0.0)
                colunas[coluna_valor].append(dd.reais_compacto(valor))
                colunas[coluna_margem].append(dd.pct(margem(v, codigo)))
                if valor < -0.5:
                    estilos.append(
                        {"rows": [posicao], "cols": [coluna_valor, coluna_margem], "style": {"color": VALOR_NEGATIVO}}
                    )
            if nome.upper() == escolhida:
                estilos.append({"rows": [posicao], "style": {"background-color": "#F2EBF9", "font-weight": "700"}})
        return _grade(pl.DataFrame(colunas), estilos)

    @render.download(filename=lambda: f"DRE_{datetime.now():%Y%m%d_%H%M}.xlsx")
    def baixar():
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill

        atual, comp = janelas()
        livro = Workbook()
        folha = livro.active
        folha.title = "DRE"
        revenda = _revenda() or ""
        folha.append([f"DRE gerencial · {revenda.title() if revenda.upper().startswith('TODAS') else revenda}"])
        folha.append([f"Período: {atual.rotulo} · Comparativo: {comp.rotulo}"])
        folha.append([])
        folha.append(["Código", "Conta", atual.rotulo, "AV%", comp.rotulo, "Δ R$", "Δ %"])
        roxo = PatternFill("solid", fgColor=SIDEBAR_BG.lstrip("#"))
        claro = PatternFill("solid", fgColor="F2EBF9")
        for celula in folha[4]:
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = roxo
        folha["A1"].font = Font(bold=True, size=13)
        for linha in linhas():
            folha.append(
                [
                    linha.codigo if linha.tipo != "subtotal" else "",
                    ("    " if linha.tipo == "conta" else "") + linha.rotulo,
                    round(linha.atual, 2),
                    linha.av,
                    round(linha.comparado, 2),
                    round(linha.delta, 2),
                    linha.delta_pct,
                ]
            )
            numero = folha.max_row
            for coluna in ("C", "E", "F"):
                folha[f"{coluna}{numero}"].number_format = "#,##0.00;[Red]-#,##0.00"
            for coluna in ("D", "G"):
                folha[f"{coluna}{numero}"].number_format = "0.0%;[Red]-0.0%"
            if linha.tipo != "conta":
                for celula in folha[numero]:
                    celula.font = Font(bold=True)
                    if linha.tipo == "subtotal":
                        celula.fill = claro
        folha.column_dimensions["A"].width = 9
        folha.column_dimensions["B"].width = 44
        for coluna in "CDEFG":
            folha.column_dimensions[coluna].width = 18
        for celula in folha[4]:
            celula.alignment = Alignment(horizontal="center")
        buffer = io.BytesIO()
        livro.save(buffer)
        yield buffer.getvalue()


def pag_dre_ui(revenda: str | None = None):
    return dre_ui("dre", revenda)


def pag_dre_server(revenda_atual=None):
    return dre_server("dre", revenda_atual=revenda_atual)
