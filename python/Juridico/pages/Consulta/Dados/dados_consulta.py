import json

import polars as pl

from core import bancos as catalogo
from core import dados, fontes

O_QUE_E_GUARDADO = (
    "Só **metadados**: número, tribunal, classe, órgão, datas, tipo da comunicação e os movimentos (tabela "
    "processual do CNJ). O **texto** das decisões, os **advogados** e os **links** do DJEN ficam de fora: este "
    "portfólio é público e esses campos trazem nomes de pessoas físicas.\n\n"
    "O **banco** do processo é reconhecido nas partes e no texto das comunicações do DJEN, pelo catálogo "
    "de bancos do app; desse texto só o nome do banco é aproveitado."
)


def banco_na_carteira(base: dados.Base, numero: str) -> str | None:
    linha = base.processos.filter(pl.col("numero") == numero)
    return linha["banco"][0] if linha.height else None


def banco_sugerido(base: dados.Base, c: fontes.Consulta) -> str | None:
    """O banco da carteira, se o processo já está nela; senão, o mais provável entre os achados no DJEN."""
    return banco_na_carteira(base, c.numero) or (c.bancos[0] if c.bancos else None)


def escolhas_banco(base: dados.Base, c: fontes.Consulta) -> dict:
    """Os bancos para o "Banco do processo": os achados no DJEN primeiro, depois o catálogo inteiro
    (os da coleta à frente) e os que já estão na carteira sem estar no catálogo."""
    todos = catalogo.TODOS + [b for b in dados.bancos_da_base(base) if b not in catalogo.TODOS]
    if not c.bancos:
        return {b: b for b in todos}
    return {
        "Achados nas comunicações": {b: b for b in c.bancos},
        "Outros bancos": {b: b for b in todos if b not in c.bancos},
    }


def render_opcao_banco() -> str:
    """O render do selectize: cada banco com o seu ícone (o mesmo do selo)."""
    icones = json.dumps({nome: b.icone for nome, b in catalogo.CATALOGO.items() if b.icone}, ensure_ascii=False)
    return (
        "(function () {"
        f"  var icones = {icones};"
        "  var desenhar = function (item, escape) {"
        "    var src = icones[item.value];"
        "    var img = src ? '<img src=\"' + src + '\" class=\"selo-banco selo-banco-icone\" alt=\"\">' : '';"
        "    return '<div class=\"opcao-banco\">' + img + '<span>' + escape(item.label) + '</span></div>';"
        "  };"
        "  return {option: desenhar, item: desenhar};"
        "})()"
    )


def resumo(c: fontes.Consulta) -> dict:
    d = c.dados
    primeira = c.comunicacoes[0] if c.comunicacoes else {}
    return {
        "classe": d.get("classe") or primeira.get("classe") or "-",
        "orgao": d.get("orgao_julgador") or primeira.get("orgao") or "-",
        # Só o dia, como o DataJud grava (e como a carteira mostra), sem passar para o fuso.
        "ajuizamento": dados.data_br(ajuizado.date())
        if (ajuizado := dados.para_utc(d.get("data_ajuizamento")))
        else "-",
        "grau": d.get("grau") or "-",
        "assuntos": (d.get("assuntos") or [])[:6],
    }
