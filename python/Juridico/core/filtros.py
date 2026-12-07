"""Os filtros das telas, no molde das irmãs: grade de 12 colunas no primeiro card."""

from faicons import icon_svg
from shiny import ui

from core import dados

OPCOES_SELECT = {
    "hideSelected": False,
    "dropdownParent": "body",
    "dropdownClass": "jur-selectize-dropdown",
    "placeholder": "Todos",
}


def filtro(conteudo, colunas: int) -> ui.Tag:
    return ui.div(conteudo, class_="filtro-jur", style=f"grid-column: span {colunas}")


def filtro_bancos(colunas: int = 4) -> ui.Tag:
    escolhas = {banco: banco for banco in dados.BANCOS}
    return filtro(ui.input_selectize("bancos", "Bancos", escolhas, multiple=True, options=OPCOES_SELECT), colunas)


def filtro_tribunais(colunas: int = 3) -> ui.Tag:
    escolhas = {t: f"{t} ({uf})" for t, uf in dados.UF_TRIBUNAL.items()}
    return filtro(ui.input_selectize("tribunais", "Tribunais", escolhas, multiple=True, options=OPCOES_SELECT), colunas)


def botao_limpar() -> ui.Tag:
    return ui.input_action_button(
        "bt_limpar",
        None,
        icon=icon_svg("eraser", a11y="deco"),
        class_="btn-info btn-limpar-jur",
        title="Limpar filtros",
    )


def limpar_bancos_tribunais() -> None:
    ui.update_selectize("bancos", selected=[])
    ui.update_selectize("tribunais", selected=[])
