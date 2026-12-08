"""Catálogo dos bancos brasileiros: nome curto, sigla, ícone e as razões sociais com que aparecem
nas fontes (o DJEN escreve "BANCO DO NORDESTE DO BRASIL S/A", "NU PAGAMENTOS S.A." etc.).

Lido de core/bancos.csv, o mesmo arquivo do app em R (r/Juridico/pages/Dados/bancos.csv). Os ícones
ficam em www/img/bancos: os do Acompanhamento Financeiro original, os do repositório público
Tgentil/Bancos-em-SVG e quatro desenhados aqui (Agibank, Crefisa, Banco Master e Banco Carrefour).

A coleta acompanha só os cinco de core.cores.BANCOS; o catálogo serve para a Consulta ao Vivo
reconhecer o banco de um processo de fora da carteira e para o selo de qualquer banco salvo nela.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from core import cores


@dataclass(frozen=True)
class Banco:
    nome: str
    sigla: str
    icone: str  # caminho servido pelo www/ ("img/bancos/bb.svg")
    padroes: tuple[str, ...]


def _ler() -> dict[str, Banco]:
    with open(Path(__file__).with_name("bancos.csv"), encoding="utf-8", newline="") as arquivo:
        return {
            linha["nome"]: Banco(
                nome=linha["nome"],
                sigla=linha["sigla"],
                icone=f"img/bancos/{linha['icone']}" if linha["icone"] else "",
                padroes=tuple(p for p in linha["padroes"].split("|") if p),
            )
            for linha in csv.DictReader(arquivo, delimiter=";")
        }


CATALOGO = _ler()
# Os acompanhados pela coleta primeiro (na ordem e na cor dos gráficos), depois o resto em ordem alfabética.
MONITORADOS = list(cores.BANCOS)
TODOS = MONITORADOS + sorted((b for b in CATALOGO if b not in cores.BANCOS), key=str.casefold)


# Nos gráficos, os bancos de fora da coleta ficam em tons neutros, fixos para cada banco: a cor da marca
# brigaria com as cinco validadas (o vermelho do Banco do Nordeste e o vinho do Banco do Brasil, por exemplo).
CORES_EXTRAS = ["#5B7B7A", "#8C5E58", "#4A4A4A", "#B08D57", "#2E6F8E", "#7A6A9A"]


def cor(banco: str) -> str:
    """A cor do banco nos gráficos e nos cartões."""
    if banco in cores.BANCOS:
        return cores.BANCOS[banco][0]
    if banco in TODOS:
        return CORES_EXTRAS[(TODOS.index(banco) - len(MONITORADOS)) % len(CORES_EXTRAS)]
    return "#9A9A9A"


def sigla(banco: str) -> str:
    if banco in CATALOGO:
        return CATALOGO[banco].sigla
    return (banco or "?")[:3].upper()


def icone(banco: str) -> str:
    return CATALOGO[banco].icone if banco in CATALOGO else ""


# Reconhecer o banco num texto ----------------------------------------------------------------------


def normalizar(texto: str | None) -> str:
    """Caixa alta, sem acento e só letras e números separados por um espaço ("S/A" vira "S A")."""
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", " ", sem_acento.upper()).strip()


_BUSCAS = {
    banco.nome: re.compile(r"(?<![A-Z0-9])(?:" + "|".join(re.escape(p) for p in banco.padroes) + r")(?![A-Z0-9])")
    for banco in CATALOGO.values()
    if banco.padroes
}


def bancos_no_texto(texto: str | None) -> Counter:
    """Quantas vezes cada banco do catálogo aparece no texto."""
    normal = normalizar(texto)
    return Counter({nome: n for nome, busca in _BUSCAS.items() if (n := len(busca.findall(normal)))})


def identificar(partes: list[str], textos: list[str]) -> list[str]:
    """Os bancos de um processo, do mais provável ao menos.

    As partes (os destinatários das comunicações do DJEN) pesam mais que o texto: no texto um banco
    também aparece sem ser parte (o depósito judicial "na Caixa Econômica Federal", por exemplo).
    """
    pontos: Counter = Counter()
    for parte in partes:
        for banco in bancos_no_texto(parte):
            pontos[banco] += 10
    for texto in textos:
        for banco, vezes in bancos_no_texto(texto).items():
            pontos[banco] += min(vezes, 3)
    return [banco for banco, _ in pontos.most_common()]
