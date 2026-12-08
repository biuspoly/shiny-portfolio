"""Os filtros da lateral: bancos e tribunais valem para todas as abas; o resto vem de cada tela."""

from faicons import icon_svg
from shiny import ui

from core import dados
from core.selo_banco import selo_banco

OPCOES_SELECT = {
    "hideSelected": False,
    "dropdownParent": "body",
    "dropdownClass": "jur-selectize-dropdown",
    "placeholder": "Todos",
}


def grupo(titulo: str, *conteudo) -> ui.Tag:
    """Um bloco da lateral, com o título em versalete."""
    return ui.div(ui.div(titulo, class_="lateral-grupo-titulo"), *conteudo, class_="lateral-grupo")


def escolhas_bancos(nomes: list[str]) -> dict:
    return {banco: ui.span(selo_banco(banco), ui.span(banco)) for banco in nomes}


def filtro_bancos() -> ui.Tag:
    # Nenhum marcado = todos, como o "Todos" dos selectize das irmãs. Começa com os bancos da coleta;
    # o servidor junta os que entraram pela Consulta ao Vivo (atualizar_filtro_bancos).
    return grupo("Bancos", ui.input_checkbox_group("bancos", None, escolhas_bancos(dados.BANCOS), width="100%"))


def atualizar_filtro_bancos(nomes: list[str], marcados: list[str]) -> None:
    ui.update_checkbox_group("bancos", choices=escolhas_bancos(nomes), selected=[b for b in marcados if b in nomes])


def filtro_tribunais() -> ui.Tag:
    escolhas = {t: ui.span(t, title=f"Tribunal de Justiça ({uf})") for t, uf in dados.UF_TRIBUNAL.items()}
    return grupo("Tribunais", ui.input_checkbox_group("tribunais", None, escolhas, inline=True, width="100%"))


def botao_limpar() -> ui.Tag:
    return ui.input_action_button(
        "bt_limpar",
        "Limpar filtros",
        icon=icon_svg("eraser", a11y="deco"),
        class_="btn-limpar-jur w-100",
    )


def limpar_bancos_tribunais() -> None:
    ui.update_checkbox_group("bancos", selected=[])
    ui.update_checkbox_group("tribunais", selected=[])
