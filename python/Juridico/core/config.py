"""Configuração do Jurídico: os bancos e os tribunais da carteira (dados públicos, sem login)."""

NOME_APP = "Acompanhamento Jurídico"

TRIBUNAIS = {"TJRN": "RN", "TJCE": "CE", "TJPI": "PI", "TJMA": "MA"}
DIAS_PARADO = 90

# O coletor roda quando se quer (não todo dia): o "Atualizado em" só fica vermelho depois disto.
DIAS_TOLERANCIA_COLETA = 7
