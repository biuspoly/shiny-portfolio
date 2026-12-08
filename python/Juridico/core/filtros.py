"""Os filtros da lateral: bancos e tribunais valem para todas as abas; o resto vem de cada tela.

Bancos e tribunais são ui.input_selectize(multiple=True), o equivalente do pickerInput do app em R:
nenhum escolhido = todos.
"""

from faicons import icon_svg
from shiny import ui

from core import dados
from core.selo_banco import render_selectize_bancos

OPCOES_SELECT = {
    "hideSelected": False,
    "dropdownParent": "body",
    "dropdownClass": "jur-selectize-dropdown",
    "placeholder": "Todos",
}


def grupo(titulo: str, *conteudo) -> ui.Tag:
    """Um bloco da lateral, com o título em versalete."""
    return ui.div(ui.div(titulo, class_="lateral-grupo-titulo"), *conteudo, class_="lateral-grupo")


def filtro_bancos() -> ui.Tag:
    # Começa com os bancos da coleta; o servidor junta os que entraram pela Consulta ao Vivo
    # (atualizar_filtro_bancos).
    return grupo(
        "Bancos",
        ui.input_selectize(
            "bancos",
            None,
            dados.BANCOS,
            multiple=True,
            remove_button=True,
            options={
                **OPCOES_SELECT,
                "dropdownClass": "jur-selectize-dropdown jur-selectize-bancos",
                "placeholder": "Todos os bancos",
                "render": render_selectize_bancos(),
            },
            width="100%",
        ),
    )


def atualizar_filtro_bancos(nomes: list[str], marcados: list[str]) -> None:
    ui.update_selectize("bancos", choices=nomes, selected=[b for b in marcados if b in nomes])


def filtro_tribunais() -> ui.Tag:
    escolhas = {t: f"{t} ({uf})" for t, uf in dados.UF_TRIBUNAL.items()}
    return grupo(
        "Tribunais",
        ui.input_selectize(
            "tribunais",
            None,
            escolhas,
            multiple=True,
            remove_button=True,
            options={**OPCOES_SELECT, "placeholder": "Todos os tribunais"},
            width="100%",
        ),
    )


def botao_limpar() -> ui.Tag:
    return ui.input_action_button(
        "bt_limpar",
        "Limpar filtros",
        icon=icon_svg("eraser", a11y="deco"),
        class_="btn-limpar-jur w-100",
    )


def limpar_bancos_tribunais() -> None:
    ui.update_selectize("bancos", selected=[])
    ui.update_selectize("tribunais", selected=[])
