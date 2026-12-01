import faicons as fa
from shiny import ui


def item_menu(titulo, descricao, icone, value, conteudo):
    """Item do dropdown, no estilo do menu lateral do vitrine_r.

    `icone`: nome do Font Awesome ("gauge-high") ou logo do www ("powerbi.svg").
    O menu é escuro, então o logo usa a versão branca (powerbi_white.svg), como no R.
    """
    if icone.endswith(".svg"):
        simbolo = ui.img(src=icone.replace(".svg", "_white.svg"))
    else:
        simbolo = fa.icon_svg(icone)

    rotulo = ui.div(
        ui.span(simbolo, class_="mm-icone"),
        ui.div(
            ui.span(titulo, class_="mm-titulo"),
            ui.div(descricao, class_="mm-desc") if descricao else None,
        ),
        class_="mm-item",
    )
    return ui.nav_panel(rotulo, conteudo, value=value)
