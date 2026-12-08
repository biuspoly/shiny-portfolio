from shiny import ui

from core import bancos


def selo_banco(banco: str, com_nome: bool = False, tamanho: str = "") -> ui.Tag:
    """O ícone do banco (core/bancos.csv); fora do catálogo, a sigla num círculo cinza."""
    classe = f"selo-banco {tamanho}".strip()
    if icone := bancos.icone(banco):
        selo = ui.img(src=icone, alt=bancos.sigla(banco), title=banco, class_=f"{classe} selo-banco-icone")
    else:
        selo = ui.span(bancos.sigla(banco), class_=classe, style=f"--cor-banco:{bancos.cor(banco)}", title=banco)
    if not com_nome:
        return selo
    return ui.span(selo, ui.span(banco, class_="selo-banco-nome"), class_="selo-banco-com-nome")


def selo_banco_html(banco: str, com_nome: bool = True) -> str:
    """O mesmo selo em texto HTML, para célula de tabela."""
    return str(selo_banco(banco, com_nome=com_nome))
