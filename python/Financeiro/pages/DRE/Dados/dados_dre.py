"""DRE gerencial: período, comparativo, linhas (grupos, contas e subtotais) e séries mensais.

A origem é uma só função, lancamentos(): hoje o parquet do gerador; trocar por uma API ou banco
é mudar só ela, mantendo as colunas REVENDA, competencia, grupo, codigo_conta, descricao_conta,
realizado e orcado (receitas positivas; deduções, custos e despesas negativas).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import polars as pl

from core.config_arquivo import carregar_json
from pages.PPF.Dados import dados_ppf as dp

MESES_ABREV = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
MESES_NOME = (
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
)

PERIODOS = {"mes": "Mês", "tri": "Trimestre", "ytd": "Acumulado no ano", "12m": "Últimos 12 meses"}
COMPARACOES = {"orcado": "Orçado", "ano_anterior": "Ano anterior", "anterior": "Período anterior"}


# --- origem -------------------------------------------------------------------------------------
def lancamentos() -> pl.DataFrame:
    base = dp.dre_lancamentos()
    if base.is_empty():
        return base
    return base.with_columns(
        (
            pl.col("competencia").dt.year().cast(pl.Int32) * 12 + pl.col("competencia").dt.month().cast(pl.Int32) - 1
        ).alias("mes")
    )


def plano() -> list[dict]:
    return (carregar_json("plano_dre") or {}).get("linhas") or []


def base_analise_vertical() -> str:
    return (carregar_json("plano_dre") or {}).get("base_analise_vertical") or "RL"


# --- meses --------------------------------------------------------------------------------------
def mes_de(d: date) -> int:
    return d.year * 12 + d.month - 1


def data_do_mes(mes: int) -> date:
    return date(mes // 12, mes % 12 + 1, 1)


def rotulo_mes(mes: int, longo: bool = False) -> str:
    ano, m = divmod(mes, 12)
    return f"{MESES_NOME[m]}/{ano}" if longo else f"{MESES_ABREV[m]}/{str(ano)[2:]}"


def meses_disponiveis(base: pl.DataFrame | None = None) -> list[int]:
    base = lancamentos() if base is None else base
    if base.is_empty():
        return []
    return sorted(base["mes"].unique().to_list())


@dataclass(frozen=True)
class Janela:
    meses: tuple[int, ...]
    coluna: str  # "realizado" ou "orcado"
    rotulo: str


def janela_atual(referencia: int, periodo: str) -> Janela:
    if periodo == "tri":
        inicio = referencia - referencia % 12 % 3
        meses = tuple(range(inicio, referencia + 1))
        rotulo = f"{(referencia % 12) // 3 + 1}º tri/{referencia // 12}"
        if len(meses) < 3:
            rotulo += f" (até {rotulo_mes(referencia)})"
    elif periodo == "ytd":
        meses = tuple(range(referencia - referencia % 12, referencia + 1))
        rotulo = f"jan a {rotulo_mes(referencia)}"
    elif periodo == "12m":
        meses = tuple(range(referencia - 11, referencia + 1))
        rotulo = f"{rotulo_mes(meses[0])} a {rotulo_mes(referencia)}"
    else:
        meses = (referencia,)
        rotulo = rotulo_mes(referencia, longo=True)
    return Janela(meses, "realizado", rotulo)


def janela_comparativa(atual: Janela, periodo: str, comparar: str) -> Janela:
    if comparar == "orcado":
        return Janela(atual.meses, "orcado", "Orçado")
    if comparar == "ano_anterior" or periodo == "ytd":
        meses = tuple(m - 12 for m in atual.meses)
        return Janela(meses, "realizado", _rotulo_intervalo(meses))
    passo = len(atual.meses) if periodo != "tri" else 3
    meses = tuple(m - passo for m in atual.meses)
    return Janela(meses, "realizado", _rotulo_intervalo(meses))


def _rotulo_intervalo(meses: tuple[int, ...]) -> str:
    if len(meses) == 1:
        return rotulo_mes(meses[0])
    return f"{rotulo_mes(meses[0])} a {rotulo_mes(meses[-1])}"


# --- cálculo ------------------------------------------------------------------------------------
def somar(base: pl.DataFrame, janela: Janela) -> dict[str, float]:
    """Valor por conta, por grupo e por subtotal (o subtotal acumula tudo o que vem antes)."""
    if base.is_empty():
        por_conta = {}
    else:
        recorte = base.filter(pl.col("mes").is_in(list(janela.meses)))
        por_conta = {
            linha["codigo_conta"]: linha["valor"]
            for linha in recorte.group_by("codigo_conta").agg(pl.col(janela.coluna).sum().alias("valor")).to_dicts()
        }
    return totalizar(por_conta)


def totalizar(por_conta: dict[str, float]) -> dict[str, float]:
    valores = dict(por_conta)
    acumulado = 0.0
    for linha in plano():
        if linha["tipo"] == "grupo":
            total = sum(valores.get(c["codigo"], 0.0) for c in linha["contas"])
            valores[linha["codigo"]] = total
            acumulado += total
        else:
            valores[linha["codigo"]] = acumulado
    return valores


def variacao(atual: float, comparado: float) -> float | None:
    if abs(comparado) < 0.005:
        return None
    return (atual - comparado) / abs(comparado)


@dataclass
class LinhaDRE:
    codigo: str
    tipo: str  # grupo, conta, subtotal
    rotulo: str
    grupo: str
    atual: float
    comparado: float
    av: float | None
    delta: float
    delta_pct: float | None
    serie: list[float]


def linhas(base: pl.DataFrame, atual: Janela, comparada: Janela, serie_meses: tuple[int, ...]) -> list[LinhaDRE]:
    valores_atual = somar(base, atual)
    valores_comp = somar(base, comparada)
    serie = serie_mensal(base, serie_meses)
    referencia = valores_atual.get(base_analise_vertical()) or 0.0
    saida = []

    def _linha(codigo, tipo, rotulo, grupo):
        a, c = valores_atual.get(codigo, 0.0), valores_comp.get(codigo, 0.0)
        saida.append(
            LinhaDRE(
                codigo=codigo,
                tipo=tipo,
                rotulo=rotulo,
                grupo=grupo,
                atual=a,
                comparado=c,
                av=a / referencia if abs(referencia) > 0.005 else None,
                delta=a - c,
                delta_pct=variacao(a, c),
                serie=[mes.get(codigo, 0.0) for mes in serie],
            )
        )

    for item in plano():
        _linha(item["codigo"], item["tipo"], item["rotulo"], item["codigo"])
        for conta in item.get("contas") or []:
            _linha(conta["codigo"], "conta", conta["rotulo"], item["codigo"])
    return saida


def serie_mensal(base: pl.DataFrame, meses: tuple[int, ...], coluna: str = "realizado") -> list[dict[str, float]]:
    """Um dicionário de valores (contas, grupos e subtotais) por mês, na ordem de meses."""
    if base.is_empty() or not meses:
        return [totalizar({}) for _ in meses]
    recorte = base.filter(pl.col("mes").is_in(list(meses)))
    por_mes: dict[int, dict[str, float]] = {m: {} for m in meses}
    for linha in recorte.group_by("mes", "codigo_conta").agg(pl.col(coluna).sum().alias("valor")).to_dicts():
        por_mes[linha["mes"]][linha["codigo_conta"]] = linha["valor"]
    return [totalizar(por_mes[m]) for m in meses]


def por_revenda(base: pl.DataFrame, janela: Janela) -> list[tuple[str, dict[str, float]]]:
    if base.is_empty():
        return []
    recorte = base.filter(pl.col("mes").is_in(list(janela.meses)))
    agrupado = recorte.group_by("REVENDA", "codigo_conta").agg(pl.col(janela.coluna).sum().alias("valor"))
    revendas: dict[str, dict[str, float]] = {}
    for linha in agrupado.to_dicts():
        revendas.setdefault(linha["REVENDA"], {})[linha["codigo_conta"]] = linha["valor"]
    return sorted(((nome, totalizar(v)) for nome, v in revendas.items()), key=lambda par: -par[1].get("RL", 0.0))


# --- formatação ---------------------------------------------------------------------------------
def reais(valor: float | None, milhares: bool = False, sinal: bool = False) -> str:
    if valor is None:
        return "-"
    if milhares:
        texto = f"{abs(valor) / 1000:,.1f}".replace(",", "#").replace(".", ",").replace("#", ".")
    else:
        texto = f"{abs(valor):,.0f}".replace(",", ".")
    prefixo = "-" if valor < -0.5 else ("+" if sinal and valor > 0.5 else "")
    return f"{prefixo}{texto}"


def reais_compacto(valor: float) -> str:
    absoluto = abs(valor)
    if absoluto >= 1e6:
        texto = f"{absoluto / 1e6:,.2f}".replace(".", ",") + " mi"
    elif absoluto >= 1e3:
        texto = f"{absoluto / 1e3:,.0f}".replace(",", ".") + " mil"
    else:
        texto = f"{absoluto:,.0f}"
    return ("-" if valor < 0 else "") + "R$ " + texto


def pct(valor: float | None, sinal: bool = False, casas: int = 1) -> str:
    if valor is None:
        return "-"
    texto = f"{abs(valor) * 100:.{casas}f}".replace(".", ",") + "%"
    prefixo = "-" if valor < 0 and round(abs(valor) * 100, casas) > 0 else ("+" if sinal and valor > 0 else "")
    return prefixo + texto
