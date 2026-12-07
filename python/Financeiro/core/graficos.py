"""Ponte para os gráficos ECharts (www/js/echarts.min.js + www/js/graficos.js).

As opções são um dicionário comum, em JSON; formatadores vão como "fmt:<nome>" (ver graficos.js).
"""

import json
import uuid

from shiny import ui


def renderizar(opcoes: dict, altura: str = "320px") -> ui.HTML:
    id_grafico = f"grafico-{uuid.uuid4().hex}"
    texto = json.dumps(opcoes, ensure_ascii=False).replace("</", "<\\/")
    return ui.HTML(
        f'<div id="{id_grafico}" class="grafico-fin" style="width:100%;height:{altura};"></div>'
        f'<script>window.graficoFin && window.graficoFin("{id_grafico}", {texto});</script>'
    )
