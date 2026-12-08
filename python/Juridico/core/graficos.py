"""Gráficos em ECharts: as opções saem daqui em JSON e o www/js/graficos.js desenha.

Marcas finas, grade discreta e um eixo só; a cor de cada banco é fixa (dados.cores_dos_bancos).
"""

from __future__ import annotations

import json
import uuid

from shiny import ui

TEXTO = "#3b3b3b"
TEXTO_SUAVE = "#7a7470"
GRADE = "#ece6e1"
VINHO = "#6B1E2E"
DOURADO = "#B08D57"
CREME = "#F6EFE9"


def renderizar(opcoes: dict, altura: str = "300px") -> ui.HTML:
    id_grafico = f"grafico-{uuid.uuid4().hex}"
    texto = json.dumps(opcoes, ensure_ascii=False, default=str).replace("</", "<\\/")
    return ui.HTML(
        f'<div id="{id_grafico}" class="grafico-jur" style="width:100%;height:{altura};"></div>'
        f'<script>window.graficoJur && window.graficoJur("{id_grafico}", {texto});</script>'
    )


def vazio(texto: str = "Sem dados para os filtros escolhidos.") -> ui.Tag:
    return ui.div(texto, class_="grafico-vazio")


def _eixo_valor(**extra) -> dict:
    return {
        "type": "value",
        "axisLabel": {"color": TEXTO_SUAVE, "formatter": "fmt:inteiro"},
        "splitLine": {"lineStyle": {"color": GRADE}},
        "minInterval": 1,
        **extra,
    }


def _eixo_categoria(dados: list, **extra) -> dict:
    return {
        "type": "category",
        "data": dados,
        "axisTick": {"show": False},
        "axisLine": {"lineStyle": {"color": "#cfc6bf"}},
        "axisLabel": {"color": TEXTO_SUAVE},
        **extra,
    }


def barras_empilhadas_por_dia(dias: list[str], series: dict[str, list[int]], cores: dict[str, str]) -> dict:
    """Comunicações por dia, uma pilha por banco (2px de respiro entre os segmentos)."""
    return {
        "color": [cores[nome] for nome in series],
        "grid": {"left": 8, "right": 12, "top": 36, "bottom": 8, "containLabel": True},
        "legend": {
            "top": 0,
            "left": 0,
            "icon": "roundRect",
            "itemWidth": 10,
            "itemHeight": 10,
            "textStyle": {"color": TEXTO},
        },
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "fmt:inteiro"},
        "xAxis": _eixo_categoria(dias),
        "yAxis": _eixo_valor(),
        "series": [
            {
                "name": nome,
                "type": "bar",
                "stack": "total",
                "data": valores,
                "barMaxWidth": 22,
                "itemStyle": {"borderColor": "#fff", "borderWidth": 1},
                "emphasis": {"focus": "series"},
            }
            for nome, valores in series.items()
        ],
    }


def mapa_calor(bancos: list[str], tribunais: list[str], valores: dict[tuple[str, str], int]) -> dict:
    """Processos por banco e tribunal: uma cor só, do creme ao vinho (magnitude)."""
    pontos = [
        {"value": [j, i, valores.get((banco, tribunal), 0)], "banco": banco, "tribunal": tribunal}
        for i, banco in enumerate(bancos)
        for j, tribunal in enumerate(tribunais)
    ]
    maximo = max([p["value"][2] for p in pontos] + [1])
    for ponto in pontos:  # número claro sobre a célula escura
        ponto["label"] = {"color": "#fff" if ponto["value"][2] > maximo * 0.45 else TEXTO}
    return {
        "grid": {"left": 8, "right": 8, "top": 8, "bottom": 46, "containLabel": True},
        "tooltip": {"formatter": "fmt:dicaCelula"},
        "xAxis": _eixo_categoria(tribunais, position="top", splitArea={"show": False}),
        "yAxis": _eixo_categoria(bancos, inverse=True),
        "visualMap": {
            "min": 0,
            "max": maximo,
            "calculable": False,
            "orient": "horizontal",
            "left": "center",
            "bottom": 0,
            "itemHeight": 120,
            "itemWidth": 10,
            "inRange": {"color": [CREME, VINHO]},
            "textStyle": {"color": TEXTO_SUAVE},
            "text": ["mais", "menos"],
        },
        "series": [
            {
                "type": "heatmap",
                "data": pontos,
                "label": {"show": True, "formatter": "fmt:celula", "color": TEXTO},
                "itemStyle": {"borderColor": "#fff", "borderWidth": 2, "borderRadius": 4},
                "emphasis": {"itemStyle": {"borderColor": DOURADO, "borderWidth": 2}},
            }
        ],
    }


def barras_horizontais(rotulos: list[str], valores: list[int], cor: str = VINHO, nome: str = "") -> dict:
    """Ranking (maior em cima), com o valor na ponta da barra."""
    return {
        "grid": {"left": 8, "right": 36, "top": 4, "bottom": 4, "containLabel": True},
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "fmt:inteiro"},
        "xAxis": _eixo_valor(show=False),
        "yAxis": _eixo_categoria(
            rotulos, inverse=True, axisLabel={"color": TEXTO, "width": 190, "overflow": "truncate"}
        ),
        "series": [
            {
                "name": nome,
                "type": "bar",
                "data": valores,
                "barMaxWidth": 16,
                "itemStyle": {"color": cor, "borderRadius": [0, 4, 4, 0]},
                "label": {"show": True, "position": "right", "color": TEXTO, "formatter": "{c}"},
            }
        ],
    }


def barras_mensais(meses: list[str], valores: list[int], nome: str) -> dict:
    return {
        "grid": {"left": 8, "right": 8, "top": 12, "bottom": 8, "containLabel": True},
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "fmt:inteiro"},
        "xAxis": _eixo_categoria(meses),
        "yAxis": _eixo_valor(),
        "series": [
            {
                "name": nome,
                "type": "bar",
                "data": valores,
                "barMaxWidth": 18,
                "itemStyle": {"color": VINHO, "borderRadius": [4, 4, 0, 0]},
            }
        ],
    }
