import polars as pl

from core import dados, fontes

O_QUE_E_GUARDADO = (
    "Só **metadados**: número, tribunal, classe, órgão, datas, tipo da comunicação e os movimentos (tabela "
    "processual do CNJ). O **texto** das decisões, os **advogados** e os **links** do DJEN ficam de fora: este "
    "portfólio é público e esses campos trazem nomes de pessoas físicas."
)


def banco_na_carteira(base: dados.Base, numero: str) -> str | None:
    linha = base.processos.filter(pl.col("numero") == numero)
    return linha["banco"][0] if linha.height else None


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
