"""Consulta ao vivo de um processo nas duas fontes públicas: DataJud (CNJ) e DJEN.

As mesmas chamadas do RJud (a biblioteca em R que o coletor usa), em Python e só com os campos de
metadado: do DJEN não se guarda texto, advogado, link nem hash.

No servidor as chamadas vão pelo urllib, numa thread. No Shinylive (Python no navegador) vão pelo
fetch do navegador, e aí dependem de o site da fonte aceitar chamadas de outro endereço (CORS):
quando não aceita, a tela avisa e segue com o que já está na carteira.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date

from core.bancos import identificar
from core.compat import NO_NAVEGADOR
from core.dados import formatar_cnj, normalizar_classe, sem_magistrado, so_digitos

DATAJUD_URL = os.environ.get("DATAJUD_BASE_URL", "https://api-publica.datajud.cnj.jus.br")
DJEN_URL = os.environ.get("DJEN_BASE_URL", "https://comunicaapi.pje.jus.br/api/v1/comunicacao")
# Chave pública da API do DataJud, divulgada pelo CNJ na wiki (a mesma para todos).
DATAJUD_CHAVE = os.environ.get("DATAJUD_APIKEY", "cDZHYzlZa0JadVREZDJCendQbXY6SkJlTzNjLV9TRENyQk1RdnFKZGRQdw==")
TENTATIVAS = 3
TEMPO_LIMITE = 40

# Código do tribunal no número CNJ (segmento 8 = Justiça Estadual) -> sigla.
ESTADUAIS = {
    "01": "TJAC",
    "02": "TJAL",
    "03": "TJAP",
    "04": "TJAM",
    "05": "TJBA",
    "06": "TJCE",
    "07": "TJDFT",
    "08": "TJES",
    "09": "TJGO",
    "10": "TJMA",
    "11": "TJMT",
    "12": "TJMS",
    "13": "TJMG",
    "14": "TJPA",
    "15": "TJPB",
    "16": "TJPR",
    "17": "TJPE",
    "18": "TJPI",
    "19": "TJRJ",
    "20": "TJRN",
    "21": "TJRS",
    "22": "TJRO",
    "23": "TJRR",
    "24": "TJSC",
    "25": "TJSE",
    "26": "TJSP",
    "27": "TJTO",
}


class ErroFonte(Exception):
    pass


@dataclass
class Consulta:
    numero: str
    tribunal: str
    dados: dict = field(default_factory=dict)
    movimentos: list[dict] = field(default_factory=list)
    comunicacoes: list[dict] = field(default_factory=list)
    bancos: list[str] = field(default_factory=list)  # do catálogo, achados nas partes e no texto do DJEN
    erro_datajud: str | None = None
    erro_djen: str | None = None
    segundos_datajud: float = 0.0
    segundos_djen: float = 0.0
    djen_pelo_navegador: bool = False  # as comunicações vieram pelo navegador (core/djen_navegador.py)


def sigla_por_numero(numero: str) -> str | None:
    d = so_digitos(numero)
    if len(d) != 20:
        return None
    segmento, codigo = d[13], d[14:16]
    if segmento == "8":
        return ESTADUAIS.get(codigo)
    if segmento == "4":
        return f"TRF{int(codigo)}"
    if segmento == "5":
        return f"TRT{int(codigo)}"
    return {"1": "STF", "3": "STJ"}.get(segmento)


def validar_numero(texto: str) -> str:
    """Devolve o número no formato CNJ ou levanta ValueError com a explicação."""
    d = so_digitos(texto)
    if len(d) != 20:
        raise ValueError(f"O número CNJ tem 20 dígitos; este tem {len(d)}.")
    resto = int(d[:7] + d[9:] + "00") % 97
    if 98 - resto != int(d[7:9]):
        raise ValueError("Os dígitos verificadores não conferem: confira o número.")
    if not sigla_por_numero(d):
        raise ValueError("Não identifiquei o tribunal pelo número.")
    return formatar_cnj(d)


# HTTP: servidor (urllib) e navegador (fetch) -------------------------------------------------------


def _requisitar_servidor(url: str, corpo: dict | None, cabecalhos: dict) -> dict:
    dados = json.dumps(corpo).encode() if corpo is not None else None
    if dados is not None:
        cabecalhos = {**cabecalhos, "Content-Type": "application/json"}
    for tentativa in range(1, TENTATIVAS + 1):
        pedido = urllib.request.Request(url, data=dados, headers=cabecalhos, method="POST" if dados else "GET")
        try:
            with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE) as resposta:
                return json.loads(resposta.read().decode("utf-8"))
        except urllib.error.HTTPError as erro:
            # 429: a API pública estrangula; espera crescente, como o req_retry do RJud.
            if erro.code in (429, 500, 502, 503, 504) and tentativa < TENTATIVAS:
                time.sleep(min(2**tentativa, 10))
                continue
            raise ErroFonte(_mensagem_http(erro.code)) from None
        except (urllib.error.URLError, TimeoutError) as erro:
            if tentativa < TENTATIVAS:
                time.sleep(2)
                continue
            raise ErroFonte(f"sem resposta ({getattr(erro, 'reason', erro)})") from None
    raise ErroFonte("sem resposta")


async def _requisitar_navegador(url: str, corpo: dict | None, cabecalhos: dict) -> dict:
    from pyodide.http import pyfetch

    opcoes = {"method": "GET", "headers": cabecalhos}
    if corpo is not None:
        opcoes = {
            "method": "POST",
            "headers": {**cabecalhos, "Content-Type": "application/json"},
            "body": json.dumps(corpo),
        }
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resposta = await pyfetch(url, **opcoes)
        except Exception:
            raise ErroFonte("o navegador bloqueou a chamada (a fonte não libera CORS para este site)") from None
        if resposta.status == 200:
            return await resposta.json()
        if resposta.status in (429, 500, 502, 503, 504) and tentativa < TENTATIVAS:
            await asyncio.sleep(min(2**tentativa, 10))
            continue
        raise ErroFonte(_mensagem_http(resposta.status))
    raise ErroFonte("sem resposta")


async def _requisitar(url: str, corpo: dict | None = None, cabecalhos: dict | None = None) -> dict:
    cabecalhos = {"Accept": "application/json", **(cabecalhos or {})}
    if NO_NAVEGADOR:
        return await _requisitar_navegador(url, corpo, cabecalhos)
    return await asyncio.to_thread(_requisitar_servidor, url, corpo, cabecalhos)


def _mensagem_http(codigo: int) -> str:
    if codigo == 429:
        return "a API está limitando as consultas (HTTP 429); tente de novo em alguns segundos"
    if codigo >= 500:
        return f"a fonte está fora do ar agora (HTTP {codigo})"
    return f"a fonte recusou a consulta (HTTP {codigo})"


# As duas fontes ---------------------------------------------------------------------------------


async def datajud(numero: str) -> tuple[dict, list[dict]]:
    """Cadastro e movimentos (de todos os graus em que o número aparece), como o datajud_processo do RJud."""
    sigla = sigla_por_numero(numero)
    url = f"{DATAJUD_URL}/api_publica_{sigla.lower()}/_search"
    corpo = {"size": 100, "query": {"match": {"numeroProcesso": so_digitos(numero)}}}
    json_ = await _requisitar(url, corpo, {"Authorization": f"APIKey {DATAJUD_CHAVE}"})
    ocorrencias = (json_.get("hits") or {}).get("hits") or []
    if not ocorrencias:
        return {}, []
    cadastro = ocorrencias[0].get("_source") or {}
    graus = sorted({o["_source"].get("grau") for o in ocorrencias if o.get("_source", {}).get("grau")})
    dados = {
        "classe": (cadastro.get("classe") or {}).get("nome"),
        "orgao_julgador": sem_magistrado((cadastro.get("orgaoJulgador") or {}).get("nome")),
        "grau": ", ".join(graus) or None,
        "data_ajuizamento": cadastro.get("dataAjuizamento"),
        "assuntos": [a.get("nome") for a in (cadastro.get("assuntos") or []) if isinstance(a, dict) and a.get("nome")],
    }
    vistos, movimentos = set(), []
    for ocorrencia in ocorrencias:
        fonte = ocorrencia.get("_source") or {}
        for m in fonte.get("movimentos") or []:
            item = {
                "data": m.get("dataHora"),
                "codigo": str(m.get("codigo", "")),
                "descricao": m.get("nome") or "",
                "grau": fonte.get("grau") or "",
            }
            chave = tuple(item.values())
            if chave not in vistos:
                vistos.add(chave)
                movimentos.append(item)
    movimentos.sort(key=lambda m: m["data"] or "", reverse=True)
    return dados, movimentos


async def djen(numero: str, paginas: int = 2) -> tuple[list[dict], list[str]]:
    """Comunicações do processo no DJEN, só com os campos de metadado, e os bancos que são parte nele.

    Os bancos saem dos destinatários e do texto das comunicações (core.bancos.identificar): os dois
    são lidos aqui e descartados, só o nome do banco do catálogo segue adiante.
    """
    itens = []
    for pagina in range(1, paginas + 1):
        parametros = {"pagina": pagina, "itensPorPagina": 100, "numeroProcesso": so_digitos(numero)}
        json_ = await _requisitar(f"{DJEN_URL}?{urllib.parse.urlencode(parametros)}")
        da_pagina = json_.get("items") or json_.get("content") or json_.get("data") or []
        itens.extend(da_pagina)
        if len(da_pagina) < 100:
            break
    return comunicacoes_de_itens(itens)


def comunicacoes_de_itens(itens: list[dict]) -> tuple[list[dict], list[str]]:
    """Os itens do DJEN (buscados aqui ou pelo navegador, core/djen_navegador.py) como comunicações e bancos."""
    comunicacoes = []
    for item in itens:
        comunicacoes.append(
            {
                "id": str(item.get("id", "")),
                "data": _dia(item.get("data_disponibilizacao") or item.get("dataDisponibilizacao")),
                "tribunal": item.get("siglaTribunal") or item.get("sigla_tribunal"),
                "tipo": item.get("tipoComunicacao") or item.get("tipo_comunicacao") or "",
                "documento": item.get("tipoDocumento") or "",
                "classe": normalizar_classe(item.get("nomeClasse")),
                "orgao": sem_magistrado(item.get("nomeOrgao") or item.get("nome_orgao") or ""),
            }
        )
    partes = [
        str(d.get("nome") or "") for item in itens for d in (item.get("destinatarios") or []) if isinstance(d, dict)
    ]
    bancos = identificar(partes, [str(item.get("texto") or "") for item in itens])
    return sorted([c for c in comunicacoes if c["data"]], key=lambda c: c["data"], reverse=True), bancos


def _dia(texto) -> date | None:
    try:
        return date.fromisoformat(str(texto)[:10])
    except (TypeError, ValueError):
        return None


def _djen_do_navegador(resposta: dict | None) -> list[dict] | None:
    """Os itens que o navegador buscou no DJEN; None quando ele não conseguiu (aí o servidor tenta)."""
    if not resposta or not resposta.get("ok"):
        return None
    try:
        itens = json.loads(resposta.get("itens") or "[]")
    except ValueError:
        return None
    return itens if isinstance(itens, list) else None


async def consultar(numero: str, djen_navegador: dict | None = None) -> Consulta:
    """As duas fontes ao mesmo tempo; o erro de uma não derruba a outra.

    `djen_navegador`: as comunicações que o navegador de quem consulta buscou no DJEN. Com elas, o servidor
    só consulta o DataJud. É por uma limitação do DJEN, que só atende endereços no Brasil (o servidor
    publicado fica fora do país); sem elas, o servidor tenta o DJEN, como sempre.
    """
    consulta = Consulta(numero=numero, tribunal=sigla_por_numero(numero) or "")
    itens_navegador = _djen_do_navegador(djen_navegador)

    async def _datajud():
        inicio = time.perf_counter()
        try:
            consulta.dados, consulta.movimentos = await datajud(numero)
        except ErroFonte as erro:
            consulta.erro_datajud = str(erro)
        consulta.segundos_datajud = time.perf_counter() - inicio

    async def _djen():
        if itens_navegador is not None:
            consulta.comunicacoes, consulta.bancos = comunicacoes_de_itens(itens_navegador)
            consulta.segundos_djen = float((djen_navegador or {}).get("segundos") or 0)
            consulta.djen_pelo_navegador = True
            return
        inicio = time.perf_counter()
        try:
            consulta.comunicacoes, consulta.bancos = await djen(numero)
        except ErroFonte as erro:
            consulta.erro_djen = (
                "limitação do DJEN: a API só atende endereços no Brasil e recusou o pedido (HTTP 403). "
                "O código funciona; faltou um ponto de saída no Brasil."
                if "HTTP 403" in str(erro)
                else str(erro)
            )
        consulta.segundos_djen = time.perf_counter() - inicio

    await asyncio.gather(_datajud(), _djen())
    return consulta
