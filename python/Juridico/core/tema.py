"""Tema do Jurídico: o Flatly do Shiny com as cores da casa, como o tema do app em R (bslib + bslibdash).

Com o primário vinho, os componentes do Shiny (caixas de marcar, selectize, botões, abas) já saem na cor
certa, sem CSS por cima deles.
"""

from shiny import ui

from core.cores import DESTAQUE, DOURADO, SIDEBAR_BG

tema = ui.Theme(preset="flatly").add_defaults(
    primary=SIDEBAR_BG,  # vinho: botões, caixas marcadas, item ativo
    warning=DOURADO,
    link_color=DESTAQUE,
)
