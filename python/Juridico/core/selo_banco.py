import json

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


def render_selectize_bancos():
    """O `render` do ui.input_selectize: cada banco com o seu ícone, na lista e no escolhido.

    A classe "option"/"item" tem de vir no HTML: sem ela o selectize perde o espaçamento das linhas.
    No escolhido o ícone vai por CSS (--icone) e o nome fica como texto: o Shiny só mostra o "x" de
    remover (remove_button) quando ele é o primeiro elemento do item."""
    icones = json.dumps({nome: b.icone for nome, b in bancos.CATALOGO.items() if b.icone}, ensure_ascii=False)
    return ui.js_eval(
        "(function () {"
        f"  var icones = {icones};"
        "  return {"
        "    option: function (item, escape) {"
        "      var src = icones[item.value];"
        "      var img = src ? '<img src=\"' + src + '\" class=\"selo-banco selo-banco-icone\" alt=\"\">' : '';"
        "      return '<div class=\"option opcao-banco\">' + img + '<span>' + escape(item.label) + '</span></div>';"
        "    },"
        "    item: function (item, escape) {"
        "      var src = icones[item.value];"
        "      var estilo = src ? ' style=\"--icone:url(' + src + ')\"' : '';"
        "      return '<div class=\"item item-banco' + (src ? ' com-icone' : '') + '\"' + estilo + '>' + escape(item.label) + '</div>';"
        "    }"
        "  };"
        "})()"
    )
