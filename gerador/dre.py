"""DRE gerencial do Financeiro: realizado e orçado por revenda, conta e mês de competência.

O plano de contas vem do próprio app (Financeiro/config/plano_dre.json), o mesmo que a tela lê.
Os valores seguem o perfil de uma distribuidora de bebidas: receita sazonal (verão, Carnaval,
São João e fim de ano), deduções e custos proporcionais à venda, despesas fixas que sobem com o
dissídio e o reajuste anual, e IRPJ/CSLL sobre o resultado positivo. Receitas positivas;
deduções, custos e despesas negativos.

Uso isolado (da raiz do repositório): python -m gerador.gerar_tudo dre
"""

import json
from datetime import date, datetime

import polars as pl

from gerador import base as b

PASTA = b.PY / "Financeiro" / "data" / "bd_financeiro"
PLANO = b.PY / "Financeiro" / "config" / "plano_dre.json"
MESES = 36
# Competências fechadas: os MESES meses até o mês passado.
INICIO = b.meses_atras(b.HOJE, MESES)

# (nome, CNPJ, venda bruta mensal de partida, crescimento ao ano, aperto na margem)
REVENDAS = [
    ("Natal", "00000000000100", 8_500_000, 0.07, 0.0),
    ("Fortaleza", "00000000000280", 11_000_000, 0.08, 0.0),
    ("Teresina", "00000000000360", 6_200_000, -0.01, 0.55),
    ("São Luís", "00000000000440", 6_800_000, 0.03, 0.2),
]
# Sazonalidade da venda de bebidas no Nordeste (jan..dez).
SAZONAL = [1.12, 1.10, 1.01, 0.95, 0.93, 1.05, 0.96, 0.92, 0.95, 1.00, 1.03, 1.22]
INFLACAO = 0.045
DISSIDIO_MES = 5  # pessoal reajusta em maio

# Conta -> (tipo, parâmetro). "venda": fração da venda bruta do mês (faixa sorteada);
# "fixo": fração da venda de partida, corrigida pela inflação; "pessoal": fixo com dissídio.
CONTAS = {
    "1.01": ("venda", (0.94, 0.94)),
    "1.02": ("venda", (0.055, 0.065)),
    "1.03": ("venda", (0.012, 0.022)),
    "2.01": ("venda", (-0.124, -0.118)),
    "2.02": ("venda", (-0.034, -0.031)),
    "2.03": ("venda", (-0.026, -0.012)),
    "2.04": ("venda", (-0.030, -0.018)),
    "3.01": ("venda", (-0.551, -0.540)),
    "3.02": ("venda", (-0.044, -0.040)),
    "3.03": ("venda", (-0.014, -0.010)),
    "3.04": ("venda", (-0.006, -0.002)),
    "4.01": ("venda", (-0.021, -0.019)),
    "4.02": ("pessoal", -0.026),
    "4.03": ("venda", (-0.011, -0.006)),
    "5.01": ("venda", (-0.020, -0.016)),
    "5.02": ("venda", (-0.010, -0.006)),
    "5.03": ("pessoal", -0.024),
    "5.04": ("venda", (-0.007, -0.003)),
    "6.01": ("pessoal", -0.022),
    "6.02": ("fixo", -0.011),
    "6.03": ("venda", (-0.0045, -0.0035)),
    "6.04": ("fixo", -0.008),
    "6.05": ("fixo", -0.0012),
    "7.01": ("fixo", -0.006),
    "7.02": ("fixo", -0.004),
    "8.01": ("venda", (0.0008, 0.0016)),
    "8.02": ("fixo", -0.006),
    "8.03": ("venda", (-0.0009, -0.0007)),
    "8.04": ("venda", (-0.0008, 0.0)),
}
# O aperto na margem (Teresina, São Luís): custo e logística mais caros.
APERTO = {"3.01": 0.035, "3.03": 0.004, "5.01": 0.006, "5.02": 0.004, "5.04": 0.004, "2.03": 0.006}
IRPJ, CSLL = 0.25, 0.09


def _plano() -> list[tuple[str, str, str, str]]:
    """(código da conta, nome da conta, código do grupo, nome do grupo) na ordem do plano."""
    plano = json.loads(PLANO.read_text(encoding="utf-8"))
    return [
        (conta["codigo"], conta["rotulo"], linha["codigo"], linha["rotulo"])
        for linha in plano["linhas"]
        if linha["tipo"] == "grupo"
        for conta in linha["contas"]
    ]


def _meio(faixa: tuple[float, float]) -> float:
    return (faixa[0] + faixa[1]) / 2


def _valores(r, mes: date, indice: int, venda_partida: float, crescimento: float, aperto: float, orcado: bool):
    """Os valores das contas de um mês. No orçado, sem ruído e com o viés de quem orça."""
    anos = indice / 12
    tendencia = (1 + crescimento) ** anos
    ruido = 1.0 if orcado else r.gauss(1.0, 0.045)
    venda = venda_partida * tendencia * SAZONAL[mes.month - 1] * ruido
    correcao = (1 + INFLACAO) ** (mes.year - INICIO.year)
    meses_dissidio = (mes.year - INICIO.year) + (1 if mes.month >= DISSIDIO_MES else 0)
    dissidio = (1 + INFLACAO + 0.01) ** meses_dissidio
    valores = {}
    for conta, (tipo, parametro) in CONTAS.items():
        if tipo == "venda":
            fracao = _meio(parametro) if orcado else r.uniform(*parametro)
            fracao -= aperto * APERTO.get(conta, 0.0) * (1 if fracao < 0 else 0)
            # Energia pesa mais no verão (câmaras frias).
            if conta == "6.03":
                fracao *= 1.15 if mes.month in (12, 1, 2, 3) else 0.95
            valores[conta] = venda * fracao
        else:
            fator = dissidio if tipo == "pessoal" else correcao
            oscila = 1.0 if orcado else r.uniform(0.97, 1.04)
            valores[conta] = venda_partida * parametro * fator * oscila
            if conta == "8.02":
                # A dívida amortiza: os juros caem ao longo do tempo.
                valores[conta] *= max(0.45, 1 - indice * 0.015)
    lair = sum(valores.values())
    valores["9.01"] = -IRPJ * lair if lair > 0 else 0.0
    valores["9.02"] = -CSLL * lair if lair > 0 else 0.0
    return valores


def tabela() -> pl.DataFrame:
    r = b.rng("financeiro-dre")
    plano = _plano()
    linhas = []
    for nome, cnpj, venda_partida, crescimento, aperto in REVENDAS:
        # O viés do orçado é anual: quem orça é otimista na receita e enxuto na despesa.
        vies = {ano: (r.uniform(1.01, 1.05), r.uniform(0.95, 0.99)) for ano in range(INICIO.year, b.HOJE.year + 1)}
        for indice in range(MESES):
            mes = b.meses_atras(INICIO, -indice)
            realizado = _valores(r, mes, indice, venda_partida, crescimento, aperto, orcado=False)
            orcado = _valores(r, mes, indice, venda_partida, crescimento, aperto, orcado=True)
            receita, despesa = vies[mes.year]
            for conta in CONTAS:
                orcado[conta] *= receita if orcado[conta] > 0 else despesa
            lair_orcado = sum(v for c, v in orcado.items() if not c.startswith("9."))
            orcado["9.01"] = -IRPJ * lair_orcado if lair_orcado > 0 else 0.0
            orcado["9.02"] = -CSLL * lair_orcado if lair_orcado > 0 else 0.0
            for conta, rotulo, grupo, rotulo_grupo in plano:
                linhas.append(
                    {
                        "REVENDA": nome,
                        "CNPJ_REV": cnpj,
                        "competencia": mes,
                        "grupo": grupo,
                        "descricao_grupo": rotulo_grupo,
                        "codigo_conta": conta,
                        "descricao_conta": rotulo,
                        "realizado": round(realizado.get(conta, 0.0), 2),
                        "orcado": round(orcado.get(conta, 0.0), 2),
                    }
                )
    return pl.DataFrame(linhas, infer_schema_length=None)


def gerar() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    df = tabela()
    df.write_parquet(PASTA / "dre_lancamentos.parquet", compression="zstd")
    print(f"  bd_financeiro/dre_lancamentos.parquet: {df.height:,} linhas".replace(",", "."))
    # O "Atualizado em" da tela vem daqui: junta a DRE às datas que já estão no arquivo.
    carimbos = PASTA / "_atualizacoes.json"
    atuais = json.loads(carimbos.read_text(encoding="utf-8")) if carimbos.is_file() else {}
    atuais["dre_lancamentos"] = (
        datetime.combine(b.HOJE, datetime.min.time()).replace(hour=7, minute=48).isoformat(timespec="seconds")
    )
    carimbos.write_text(json.dumps(atuais, ensure_ascii=False, indent=2), encoding="utf-8")
