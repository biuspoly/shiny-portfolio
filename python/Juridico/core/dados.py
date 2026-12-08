"""Dados do Jurídico: os parquets gravados pelo coletor (coleta/juridico/coletar_juridico.R).

Só metadados públicos do DataJud (CNJ) e do DJEN: número, tribunal, classe, órgão, datas, tipo de
comunicação e os movimentos da tabela processual do CNJ. Nada de texto de decisão, advogado ou link.

A leitura passa toda por `carregar()`: se a origem mudar (uma API, um banco), muda só ela.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import cache
from pathlib import Path

import polars as pl

from core import bancos as catalogo
from core import config, cores
from core.compat import gravar_parquet, ler_parquet

# JURIDICO_DADOS aponta outra pasta (um ensaio do coletor, por exemplo).
PASTA = Path(os.environ.get("JURIDICO_DADOS") or Path(__file__).resolve().parent.parent / "data")
FUSO = timezone(timedelta(hours=-3))  # Nordeste: sem horário de verão

BANCOS = list(cores.BANCOS)  # os que a coleta acompanha
CORES_BANCO = {banco: cor for banco, (cor, _sigla) in cores.BANCOS.items()}
TRIBUNAIS = list(config.TRIBUNAIS)
UF_TRIBUNAL = config.TRIBUNAIS
DIAS_PARADO = config.DIAS_PARADO


@cache
def esquemas() -> dict:
    """Esquemas dos parquets, iguais aos do coletor em R (o app R lê os mesmos arquivos).

    Montados só na hora de gravar (ou de ler um arquivo que falta): o pyarrow pesa na abertura do app.
    """
    import pyarrow as pa

    processos = pa.schema(
        [
            ("numero", pa.string()),
            ("banco", pa.string()),
            ("bancos", pa.string()),
            ("tribunal", pa.string()),
            ("classe_djen", pa.string()),
            ("orgao", pa.string()),
            ("comunicacoes", pa.int32()),
            ("primeira_comunicacao", pa.date32()),
            ("ultima_comunicacao", pa.date32()),
            ("ultimo_tipo", pa.string()),
            ("ultimo_documento", pa.string()),
            ("classe_datajud", pa.string()),
            ("orgao_julgador", pa.string()),
            ("grau", pa.string()),
            ("data_ajuizamento", pa.date32()),
            ("datajud_em", pa.string()),
            ("situacao_datajud", pa.string()),
            ("ultimo_movimento_em", pa.timestamp("us", tz="UTC")),
            ("ultimo_movimento", pa.string()),
            ("movimentos", pa.int32()),
            ("classe", pa.string()),
        ]
    )
    comunicacoes = pa.schema(
        [(coluna, pa.date32() if coluna == "data" else pa.string()) for coluna in COLUNAS_COMUNICACOES]
    )
    movimentos = pa.schema(
        [
            ("numero", pa.string()),
            ("data_hora", pa.timestamp("us", tz="UTC")),
            ("codigo", pa.string()),
            ("descricao", pa.string()),
            ("grau", pa.string()),
        ]
    )
    return {"processos": processos, "comunicacoes": comunicacoes, "movimentos": movimentos}


COLUNAS_COMUNICACOES = ["id", "numero", "banco", "tribunal", "data", "tipo", "documento", "classe", "orgao"]


@dataclass(frozen=True)
class Base:
    processos: pl.DataFrame
    comunicacoes: pl.DataFrame
    movimentos: pl.DataFrame
    coletas: pl.DataFrame
    referencia: date  # dia da última coleta: "parado há X dias" conta a partir dele
    atualizado_em: str


# Leitura ----------------------------------------------------------------------------------------

_cache: dict[str, tuple[float, Base]] = {}


def _ler(nome: str) -> pl.DataFrame:
    arquivo = PASTA / f"{nome}.parquet"
    if arquivo.is_file():
        return ler_parquet(arquivo)
    if nome in ("processos", "comunicacoes", "movimentos"):
        return pl.from_arrow(esquemas()[nome].empty_table())
    return pl.DataFrame()


def _assinatura() -> float:
    return sum(arquivo.stat().st_mtime for arquivo in PASTA.glob("*.parquet")) if PASTA.is_dir() else 0.0


def carregar() -> Base:
    """A base inteira, relida só quando algum parquet muda (o salvar da consulta ao vivo muda)."""
    assinatura = _assinatura()
    if "base" in _cache and _cache["base"][0] == assinatura:
        return _cache["base"][1]

    processos = _ler("processos")
    comunicacoes = _ler("comunicacoes")
    movimentos = _ler("movimentos")
    coletas = _ler("coletas")

    referencia = date.today()
    if coletas.height:
        referencia = datetime.fromisoformat(str(coletas["coletado_em"].max())[:19]).date()

    if _tem_fusos():
        dia_movimento = pl.col("ultimo_movimento_em").dt.convert_time_zone("America/Fortaleza").dt.date()
    else:
        dia_movimento = (pl.col("ultimo_movimento_em") - pl.duration(hours=3)).dt.date()
    processos = processos.with_columns(
        pl.col("classe").map_elements(normalizar_classe, return_dtype=pl.String),
        pl.col("orgao").map_elements(normalizar_orgao, return_dtype=pl.String),
        pl.col("orgao_julgador").map_elements(sem_magistrado, return_dtype=pl.String),
        dia_movimento.alias("ultimo_movimento_dia"),
    ).with_columns(
        (pl.lit(referencia) - pl.col("ultimo_movimento_dia")).dt.total_days().alias("dias_sem_movimento"),
    )
    comunicacoes = comunicacoes.with_columns(
        pl.col("classe").map_elements(normalizar_classe, return_dtype=pl.String),
        pl.col("documento").map_elements(normalizar_documento, return_dtype=pl.String),
        pl.col("orgao").map_elements(normalizar_orgao, return_dtype=pl.String),
    )

    base = Base(processos, comunicacoes, movimentos, coletas, referencia, _atualizado_em())
    _cache["base"] = (assinatura, base)
    return base


def _tem_fusos() -> bool:
    """O polars do navegador pode não ter a base de fusos: aí desconta as 3 horas na mão."""
    try:
        pl.Series([datetime(2026, 1, 1, tzinfo=timezone.utc)]).dt.convert_time_zone("America/Fortaleza")
        return True
    except Exception:
        return False


def _atualizado_em() -> str:
    arquivo = PASTA / "_atualizacoes.json"
    if not arquivo.is_file():
        return ""
    datas = json.loads(arquivo.read_text(encoding="utf-8")).values()
    return max(datas) if datas else ""


# Textos -----------------------------------------------------------------------------------------

_MINUSCULAS = {"de", "da", "do", "das", "dos", "e", "em", "a", "o", "na", "no", "para", "por", "com"}


def normalizar_classe(texto: str | None) -> str:
    """O DJEN manda a classe em caixa alta e com acento quebrado ("PROCEDIMENTO COMUM CíVEL")."""
    if not texto:
        return "Não informada"
    if sum(c.isupper() for c in texto) < sum(c.isalpha() for c in texto) * 0.6:
        return texto  # já veio bem escrita (a do DataJud)
    palavras = texto.lower().split()
    return " ".join(p if (i and p in _MINUSCULAS) else p[:1].upper() + p[1:] for i, p in enumerate(palavras))


def normalizar_documento(texto: str | None) -> str:
    """Alguns tribunais mandam o tipo de documento só como código ("87") ou em caixa alta."""
    if not texto or not texto.strip():
        return "Não informado"
    if texto.strip().isdigit():
        return f"Outros (código {texto.strip()})"
    return normalizar_classe(texto)


def normalizar_orgao(texto: str | None) -> str:
    return sem_magistrado(texto.strip()) if texto else "Não informado"


# O órgão às vezes traz o nome do magistrado ("Gab. Des. Fulano na Câmara Cível", "GADES - FULANO",
# "GABINETE DA DESEMBARGADORA FULANA", "... - Juíza Convocada Dra. Fulana"): fica só o cargo.
# "�" é o acento que já chega quebrado do DataJud de alguns tribunais ("Des�.").
_CONVOCADO = re.compile(r"\s*-\s*Ju[ií�]za?\s+Convocad[oa]\b.*$", re.IGNORECASE)
_GADES = re.compile(r"^GADES\b", re.IGNORECASE)
_GABINETE = re.compile(
    r"^(?:Gab\.|Gabinete)\s+(?:d[oa]\s+)?(?:(Des(?:embargadora?|[ªa�]\.?|\.))|Ju[ií�]za?)"
    r"\s+(?!VICE|PRESID).+?(?=\s+n[oa]\s+|\s*\(|$)",
    re.IGNORECASE,
)


def sem_magistrado(texto: str | None) -> str | None:
    if not texto:
        return texto
    texto = _CONVOCADO.sub("", texto)
    if _GADES.match(texto):
        return "Gabinete de Desembargador(a)"
    return _GABINETE.sub(lambda m: "Gab. de Desembargador(a)" if m.group(1) else "Gab. de Juiz(a)", texto)


def so_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto or "")


def formatar_cnj(numero: str) -> str:
    d = so_digitos(numero)
    if len(d) != 20:
        return numero
    return f"{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}"


def inteiro(valor) -> str:
    return f"{int(valor or 0):,}".replace(",", ".")


def data_br(valor) -> str:
    if valor is None:
        return "-"
    if isinstance(valor, datetime):
        if valor.tzinfo is not None:
            valor = valor.astimezone(FUSO)
        return valor.strftime("%d/%m/%Y %H:%M") if (valor.hour or valor.minute) else valor.strftime("%d/%m/%Y")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def data_hora_br(texto: str | None) -> str:
    if not texto:
        return "-"
    try:
        return datetime.fromisoformat(texto[:19]).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return texto


# Bancos -----------------------------------------------------------------------------------------


def bancos_da_base(base: Base) -> list[str]:
    """Os bancos da coleta e, depois deles, os que entraram na carteira pela Consulta ao Vivo."""
    presentes = {b for lista in base.processos["bancos"].drop_nulls().to_list() for b in lista.split(", ") if b}
    return BANCOS + sorted(presentes - set(BANCOS), key=str.casefold)


def cores_dos_bancos(nomes: list[str]) -> dict[str, str]:
    return {banco: catalogo.cor(banco) for banco in nomes}


# Filtros ----------------------------------------------------------------------------------------


def filtrar_processos(base: Base, bancos: list[str], tribunais: list[str]) -> pl.DataFrame:
    tabela = base.processos
    if bancos:
        tabela = tabela.filter(pl.col("bancos").str.split(", ").list.eval(pl.element().is_in(bancos)).list.any())
    if tribunais:
        tabela = tabela.filter(pl.col("tribunal").is_in(tribunais))
    return tabela


def filtrar_comunicacoes(base: Base, bancos: list[str], tribunais: list[str], inicio: date, fim: date) -> pl.DataFrame:
    tabela = base.comunicacoes.filter(pl.col("data").is_between(inicio, fim))
    if bancos:
        tabela = tabela.filter(pl.col("banco").is_in(bancos))
    if tribunais:
        tabela = tabela.filter(pl.col("tribunal").is_in(tribunais))
    return tabela


def linha_do_tempo(base: Base, numero: str) -> list[dict]:
    """Movimentos (DataJud) e comunicações (DJEN) do processo, do mais novo para o mais antigo."""
    eventos = []
    for m in base.movimentos.filter(pl.col("numero") == numero).iter_rows(named=True):
        eventos.append(
            {
                "quando": m["data_hora"],
                "fonte": "DataJud",
                "titulo": m["descricao"],
                "detalhe": f"Movimento {m['codigo']} · {m['grau']}",
            }
        )
    for c in base.comunicacoes.filter(pl.col("numero") == numero).unique("id").iter_rows(named=True):
        eventos.append(
            {
                "quando": datetime.combine(c["data"], datetime.min.time(), tzinfo=FUSO),
                "fonte": "DJEN",
                "titulo": c["tipo"],
                "detalhe": f"{c['documento']} · {c['orgao']} · {c['banco']}",
            }
        )
    return sorted(eventos, key=lambda e: e["quando"], reverse=True)


def linha_do_tempo_consulta(consulta) -> list[dict]:
    """A mesma linha do tempo, para o resultado de uma consulta ao vivo (core.fontes.Consulta)."""
    eventos = [
        {
            "quando": para_utc(m["data"]),
            "fonte": "DataJud",
            "titulo": m["descricao"],
            "detalhe": f"Movimento {m['codigo']} · {m['grau']}",
        }
        for m in consulta.movimentos
        if para_utc(m["data"])
    ]
    eventos += [
        {
            "quando": datetime.combine(c["data"], datetime.min.time(), tzinfo=FUSO),
            "fonte": "DJEN",
            "titulo": c["tipo"],
            "detalhe": f"{c['documento']} · {c['orgao']}",
        }
        for c in consulta.comunicacoes
    ]
    return sorted(eventos, key=lambda e: e["quando"], reverse=True)


# Gravar a consulta ao vivo na carteira -----------------------------------------------------------


def para_utc(texto: str | None) -> datetime | None:
    """DataJud: "2024-05-10T12:00:00.000Z" ou "20240510120000"."""
    if not texto:
        return None
    if re.fullmatch(r"\d{14}", texto):
        return datetime.strptime(texto, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    try:
        valor = datetime.fromisoformat(texto.replace("Z", "+00:00")[:25])
    except ValueError:
        try:
            valor = datetime.strptime(texto[:10], "%Y-%m-%d")
        except ValueError:
            return None
    return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)


def salvar_consulta(consulta, banco: str) -> str:
    """Junta o resultado de uma consulta ao vivo (core.fontes.Consulta) aos parquets da carteira.

    Grava só os metadados, nos mesmos esquemas do coletor. Devolve um resumo para a notificação.
    """
    base = carregar()
    agora = datetime.now(FUSO).strftime("%Y-%m-%dT%H:%M:%S")
    numero = consulta.numero
    tribunal = consulta.tribunal

    # Comunicações: as que já havia + as novas do processo (chave id + banco, como no coletor).
    novas = pl.DataFrame(
        [
            {
                "id": c["id"],
                "numero": numero,
                "banco": banco,
                "tribunal": c["tribunal"] or tribunal,
                "data": c["data"],
                "tipo": c["tipo"],
                "documento": c["documento"],
                "classe": c["classe"],
                "orgao": c["orgao"],
            }
            for c in consulta.comunicacoes
        ],
        schema={c: pl.Date if c == "data" else pl.Utf8 for c in COLUNAS_COMUNICACOES},
    )
    comunicacoes = _ler("comunicacoes")
    comunicacoes = pl.concat([comunicacoes, novas], how="vertical_relaxed").unique(["id", "banco"], keep="first")
    comunicacoes = comunicacoes.sort("data", descending=True)

    # Movimentos: os do processo são trocados pelos que vieram agora. Com o DataJud em erro (o 429),
    # fica o que já estava gravado: a falha da fonte não apaga a tramitação.
    anterior = base.processos.filter(pl.col("numero") == numero)
    manter_datajud = bool(consulta.erro_datajud)
    movimentos = _ler("movimentos")
    if not manter_datajud:
        movimentos = movimentos.filter(pl.col("numero") != numero)
    if consulta.movimentos and not manter_datajud:
        novos = pl.DataFrame(
            [
                {
                    "numero": numero,
                    "data_hora": para_utc(m["data"]),
                    "codigo": str(m["codigo"]),
                    "descricao": m["descricao"],
                    "grau": m["grau"] or "",
                }
                for m in consulta.movimentos
            ],
            schema={
                "numero": pl.Utf8,
                "data_hora": pl.Datetime("us", "UTC"),
                "codigo": pl.Utf8,
                "descricao": pl.Utf8,
                "grau": pl.Utf8,
            },
        ).filter(pl.col("data_hora").is_not_null())
        movimentos = pl.concat([movimentos, novos], how="vertical_relaxed")
    movimentos = movimentos.sort(["numero", "data_hora"], descending=True)

    # Processo: resumo das comunicações dele + cadastro do DataJud.
    do_processo = comunicacoes.filter(pl.col("numero") == numero).sort("data", descending=True)
    dele = movimentos.filter(pl.col("numero") == numero)
    bancos = set(do_processo["banco"].to_list()) | {banco}
    if anterior.height:
        bancos |= set(anterior["bancos"][0].split(", "))
    classe_djen = do_processo["classe"][0] if do_processo.height else ""
    if manter_datajud and anterior.height:
        a = anterior.row(0, named=True)
        cadastro = {chave: a[chave] for chave in ("classe_datajud", "orgao_julgador", "grau", "data_ajuizamento")}
        cadastro |= {"datajud_em": a["datajud_em"], "situacao_datajud": a["situacao_datajud"]}
    else:
        dados = consulta.dados
        situacao = "erro" if consulta.erro_datajud else ("ok" if consulta.movimentos else "sem registro")
        ajuizamento = para_utc(dados.get("data_ajuizamento"))
        cadastro = {
            "classe_datajud": dados.get("classe"),
            "orgao_julgador": dados.get("orgao_julgador"),
            "grau": dados.get("grau"),
            "data_ajuizamento": ajuizamento.date() if ajuizamento else None,
            # Com erro fica sem data, como no coletor: a próxima coleta tenta de novo.
            "datajud_em": None if situacao == "erro" else agora,
            "situacao_datajud": situacao,
        }
    linha = {
        "numero": numero,
        "banco": anterior["banco"][0] if anterior.height else banco,
        "bancos": ", ".join(sorted(bancos)),
        "tribunal": tribunal,
        "classe_djen": classe_djen,
        "orgao": do_processo["orgao"][0] if do_processo.height else (cadastro["orgao_julgador"] or ""),
        "comunicacoes": do_processo.height,
        "primeira_comunicacao": do_processo["data"].min() if do_processo.height else None,
        "ultima_comunicacao": do_processo["data"].max() if do_processo.height else None,
        "ultimo_tipo": do_processo["tipo"][0] if do_processo.height else "",
        "ultimo_documento": do_processo["documento"][0] if do_processo.height else "",
        **cadastro,
        "ultimo_movimento_em": dele["data_hora"][0] if dele.height else None,
        "ultimo_movimento": dele["descricao"][0] if dele.height else None,
        "movimentos": dele.height,
        "classe": cadastro["classe_datajud"] or classe_djen,
    }
    if linha["primeira_comunicacao"] is None:  # sem comunicação no DJEN: a data da consulta segura a ordem
        linha["primeira_comunicacao"] = linha["ultima_comunicacao"] = datetime.now(FUSO).date()
    processos = _ler("processos").filter(pl.col("numero") != numero)
    import pyarrow as pa

    esquema = esquemas()
    nova = pl.from_arrow(pa.table({k: [v] for k, v in linha.items()}, schema=esquema["processos"]))
    processos = pl.concat([processos, nova], how="vertical_relaxed").sort("ultima_comunicacao", descending=True)

    PASTA.mkdir(parents=True, exist_ok=True)
    gravar_parquet(processos, PASTA / "processos.parquet", esquema["processos"])
    gravar_parquet(comunicacoes, PASTA / "comunicacoes.parquet", esquema["comunicacoes"])
    gravar_parquet(movimentos, PASTA / "movimentos.parquet", esquema["movimentos"])
    arquivo = PASTA / "_atualizacoes.json"
    atualizacoes = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.is_file() else {}
    atualizacoes.update({"processos": agora, "comunicacoes": agora, "movimentos": agora})
    arquivo.write_text(json.dumps(atualizacoes, indent=2, ensure_ascii=False), encoding="utf-8")
    _cache.clear()
    acao = "atualizado" if anterior.height else "incluído"
    return f"{numero} {acao} na carteira ({banco}): {dele.height} movimentos, {do_processo.height} comunicações."
