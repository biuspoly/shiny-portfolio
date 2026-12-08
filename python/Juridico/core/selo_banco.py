from shiny import ui

from core.cores import BANCOS, ICONES_BANCO


def selo_banco(banco: str, com_nome: bool = False, tamanho: str = "") -> ui.Tag:
    """O ícone do banco (o do Financeiro original); sem ícone, a sigla num círculo da cor dele."""
    cor, sigla = BANCOS.get(banco, ("#777", banco[:3].upper()))
    classe = f"selo-banco {tamanho}".strip()
    if banco in ICONES_BANCO:
        icone = ui.img(src=ICONES_BANCO[banco], alt=sigla, title=banco, class_=f"{classe} selo-banco-icone")
    else:
        icone = ui.span(sigla, class_=classe, style=f"--cor-banco:{cor}", title=banco)
    if not com_nome:
        return icone
    return ui.span(icone, ui.span(banco, class_="selo-banco-nome"), class_="selo-banco-com-nome")


def selo_banco_html(banco: str, com_nome: bool = True) -> str:
    """O mesmo selo em texto HTML, para célula de tabela."""
    return str(selo_banco(banco, com_nome=com_nome))
