# Dados do Jurídico: constantes, leitura e gravação dos parquets e a consulta ao vivo (RJud).
# A leitura fica toda aqui: se a origem mudar (uma API no lugar dos parquets), só estas funções mudam.
#
# Só metadados: número, tribunal, classe, órgão, datas, tipo de comunicação e os movimentos da tabela
# processual do CNJ. O texto das decisões, os advogados, o link e o hash do DJEN são descartados assim
# que a consulta volta: o portfólio é público e esses campos trazem nomes de pessoas físicas.

# Constantes ----------------------------------------------------------------------------------------

VINHO <- "#6B1E2E"
DOURADO <- "#B08D57"
CREME <- "#F6EFE9"
DIAS_PARADO <- 90

BANCOS <- c("Banco do Brasil", "Caixa", "Bradesco", "Itaú", "Santander")
# Fixa e conferida para daltonismo; a mesma do app em Python.
CORES_BANCOS <- c("Banco do Brasil" = "#A3304B", "Caixa" = "#2F74B5", "Bradesco" = "#C0851C",
                  "Itaú" = "#8D5CC2", "Santander" = "#3A9A5B")
# O ícone de cada banco (os mesmos do Financeiro original), em www/img/bancos/.
ICONES_BANCOS <- c("Banco do Brasil" = "bb.svg", "Caixa" = "caixa.svg", "Bradesco" = "bradesco.svg",
                   "Itaú" = "itau.svg", "Santander" = "santander.svg")
# Agenda de prazos: estimativa de 15 dias úteis (CPC, art. 219), contados do dia útil seguinte à
# publicação, que é o dia útil seguinte à disponibilização no DJEN. Sem feriados.
PRAZO_DIAS_UTEIS <- 15
# Os estados das revendas fictícias do portfólio (Natal, Fortaleza, Teresina, São Luís).
TRIBUNAIS <- c("TJRN", "TJCE", "TJPI", "TJMA")
PALETA <- c(VINHO, DOURADO, "#2F5D7C", "#8C5E58", "#5B7B7A", "#C9B79C", "#9A9A9A")

# Do que o DJEN devolve, só estes campos entram no app.
CAMPOS_DJEN <- c("id", "data", "tribunal", "numero", "tipo", "documento", "classe", "orgao")

# Os esquemas dos parquets, como a coleta grava.
ESQUEMAS <- list(
  processos = data.frame(
    numero = character(), banco = character(), bancos = character(), tribunal = character(),
    classe_djen = character(), orgao = character(), comunicacoes = integer(),
    primeira_comunicacao = as.Date(character()), ultima_comunicacao = as.Date(character()),
    ultimo_tipo = character(), ultimo_documento = character(), classe_datajud = character(),
    orgao_julgador = character(), grau = character(), data_ajuizamento = as.Date(character()),
    datajud_em = character(), situacao_datajud = character(),
    ultimo_movimento_em = as.POSIXct(character(), tz = "UTC"), ultimo_movimento = character(),
    movimentos = integer(), classe = character()
  ),
  comunicacoes = data.frame(
    id = character(), numero = character(), banco = character(), tribunal = character(),
    data = as.Date(character()), tipo = character(), documento = character(), classe = character(),
    orgao = character()
  ),
  movimentos = data.frame(
    numero = character(), data_hora = as.POSIXct(character(), tz = "UTC"), codigo = character(),
    descricao = character(), grau = character()
  ),
  coletas = data.frame(
    coletado_em = character(), fonte = character(), banco = character(), tribunal = character(),
    janela_inicio = as.Date(character()), janela_fim = as.Date(character()), registros = integer(),
    processos = integer(), segundos = numeric(), erro = character()
  )
)


# Funções de apoio -------------------------------------------------------------------------------------

`%||%` <- function(a, b) if (is.null(a) || length(a) == 0 || (length(a) == 1 && is.na(a))) b else a
agora <- function() format(Sys.time(), "%Y-%m-%dT%H:%M:%S")

num <- function(x) format(x, big.mark = ".", decimal.mark = ",", scientific = FALSE, trim = TRUE)
data_br <- function(x) ifelse(is.na(x), "–", format(as.Date(x), "%d/%m/%Y"))
data_hora_br <- function(x) ifelse(is.na(x), "–", format(x, "%d/%m/%Y %H:%M", tz = "UTC"))

# O n-ésimo dia útil (segunda a sexta) depois de cada data.
dia_util_seguinte <- function(datas, n = 1) {
  if (!length(datas)) return(as.Date(character()))
  as.Date(vapply(as.Date(datas), function(d) {
    dias <- d + seq_len(n * 2 + 7)
    as.numeric(dias[!format(dias, "%u") %in% c("6", "7")][n])
  }, numeric(1)), origin = "1970-01-01")
}

formatar_cnj <- function(d) {
  sprintf("%s-%s.%s.%s.%s.%s", substr(d, 1, 7), substr(d, 8, 9), substr(d, 10, 13), substr(d, 14, 14),
          substr(d, 15, 16), substr(d, 17, 20))
}

# O DJEN manda a classe em caixa alta com acentos minúsculos ("PROCEDIMENTO COMUM CíVEL"): fica como
# no DataJud ("Procedimento Comum Cível").
normalizar_classe <- function(x) {
  minusculas <- c("de", "da", "do", "das", "dos", "e", "em", "a", "o", "no", "na", "por", "com", "para")
  vapply(x, function(texto) {
    if (is.na(texto) || !nzchar(texto)) return(NA_character_)
    palavras <- strsplit(tolower(texto), " ", fixed = TRUE)[[1]]
    maiuscula <- !(seq_along(palavras) > 1 & palavras %in% minusculas)
    palavras[maiuscula] <- paste0(toupper(substr(palavras[maiuscula], 1, 1)), substr(palavras[maiuscula], 2, nchar(palavras[maiuscula])))
    paste(palavras, collapse = " ")
  }, character(1), USE.NAMES = FALSE)
}

# Datas das fontes: DJEN "2026-12-05"; DataJud "2024-05-10T12:00:00.000Z" ou "20240510120000".
para_data_hora <- function(texto) {
  texto <- as.character(texto)
  saida <- rep(as.POSIXct(NA, tz = "UTC"), length(texto))
  compacto <- !is.na(texto) & grepl("^\\d{14}$", texto)
  saida[compacto] <- as.POSIXct(texto[compacto], format = "%Y%m%d%H%M%S", tz = "UTC")
  iso <- !is.na(texto) & !compacto & nzchar(texto)
  saida[iso] <- as.POSIXct(substr(gsub("T", " ", texto[iso]), 1, 19), format = "%Y-%m-%d %H:%M:%S", tz = "UTC")
  so_dia <- iso & is.na(saida)
  saida[so_dia] <- as.POSIXct(substr(texto[so_dia], 1, 10), format = "%Y-%m-%d", tz = "UTC")
  saida
}

# O órgão às vezes traz o nome do magistrado ("Gab. Des. Fulano na Câmara Cível", "GADES - FULANO",
# "GABINETE DA DESEMBARGADORA FULANA", "... - Juíza Convocada Dra. Fulana"): fica só o cargo.
# � é o acento que já chega quebrado do DataJud de alguns tribunais ("Des�."). A mesma regra
# do app em Python e da coleta.
sem_magistrado <- function(x) {
  x <- as.character(x)
  x <- sub("(?i)\\s*-\\s*Ju[ií�]za?\\s+Convocad[oa]\\b.*$", "", x, perl = TRUE)
  x[grepl("(?i)^GADES\\b", x, perl = TRUE)] <- "Gabinete de Desembargador(a)"
  nome <- "\\s+(?!VICE|PRESID).+?(?=\\s+n[oa]\\s+|\\s*\\(|$)"
  inicio <- "(?i)^(?:Gab\\.|Gabinete)\\s+(?:d[oa]\\s+)?"
  x <- sub(paste0(inicio, "Des(?:embargadora?|[ªa�]\\.?|\\.)", nome), "Gab. de Desembargador(a)", x, perl = TRUE)
  sub(paste0(inicio, "Ju[ií�]za?", nome), "Gab. de Juiz(a)", x, perl = TRUE)
}

# Os filtros múltiplos das telas seguem os das irmãs: nada marcado é "todos".
filtrar_em <- function(valores, escolhidos) if (length(escolhidos)) valores %in% escolhidos else rep(TRUE, length(valores))

# Processos com registro no DataJud e sem movimento há 90+ dias, contados até a data da última coleta.
eh_parado <- function(p, referencia) {
  p$situacao_datajud == "ok" & !is.na(p$ultimo_movimento_em) & as.Date(p$ultimo_movimento_em) < referencia - DIAS_PARADO
}


# Leitura e gravação --------------------------------------------------------------------------------

arquivo_dados <- function(nome) paste0(diretorio, "data/", nome)

ler_tabela <- function(nome) {
  esquema <- ESQUEMAS[[nome]]
  arquivo <- arquivo_dados(paste0(nome, ".parquet"))
  if (!file.exists(arquivo)) return(esquema)
  tabela <- as.data.frame(nanoparquet::read_parquet(arquivo))
  for (coluna in setdiff(names(esquema), names(tabela))) tabela[[coluna]] <- rep(esquema[[coluna]][NA_integer_], nrow(tabela))
  tabela[, names(esquema), drop = FALSE]
}

gravar_tabela <- function(tabela, nome) {
  dir.create(arquivo_dados(""), showWarnings = FALSE, recursive = TRUE)
  rownames(tabela) <- NULL
  nanoparquet::write_parquet(tabela, arquivo_dados(paste0(nome, ".parquet")))
}

ler_dados <- function() {
  dados <- lapply(setNames(names(ESQUEMAS), names(ESQUEMAS)), ler_tabela)
  p <- dados$processos
  p$classe <- ifelse(is.na(p$classe_datajud) | !nzchar(p$classe_datajud), normalizar_classe(p$classe_djen), p$classe_datajud)
  p$situacao_datajud <- coalesce(p$situacao_datajud, "não consultado")
  p$orgao <- sem_magistrado(p$orgao)
  p$orgao_julgador <- sem_magistrado(p$orgao_julgador)
  dados$processos <- p
  dados$comunicacoes$classe <- normalizar_classe(dados$comunicacoes$classe)
  dados$comunicacoes$orgao <- sem_magistrado(dados$comunicacoes$orgao)
  # _atualizacoes.json: a hora da última gravação de cada parquet.
  arquivo <- arquivo_dados("_atualizacoes.json")
  linhas <- if (file.exists(arquivo)) readLines(arquivo, warn = FALSE) else character(0)
  horas <- unlist(regmatches(linhas, gregexpr("\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}", linhas)))
  dados$atualizado_em <- if (length(horas)) as.POSIXct(max(horas), format = "%Y-%m-%dT%H:%M:%S") else NA
  # A data de referência ("parado há 90 dias", "vence em N dias") é a da última coleta, não a de hoje:
  # os números não mudam sozinhos de um dia para o outro sem dado novo.
  coletas <- dados$coletas$coletado_em[!is.na(dados$coletas$coletado_em)]
  dados$referencia <- if (length(coletas)) as.Date(substr(max(coletas), 1, 10)) else Sys.Date()
  dados
}


# Consulta ao vivo (RJud) --------------------------------------------------------------------------------

consultar_processo <- function(numero) {
  inicio <- Sys.time()
  avisos <- character(0)
  # O DJEN avisa (warning) quando não responde 200; o DataJud para com erro. O acompanhar() guarda os
  # erros em $erros; os avisos são recolhidos aqui para virar mensagem na tela.
  p <- withCallingHandlers(
    RJud::acompanhar(numero),
    warning = function(w) {
      avisos <<- c(avisos, conditionMessage(w))
      invokeRestart("muffleWarning")
    }
  )
  erros <- as.list(p$erros)
  avisos_djen <- avisos[grepl("DJEN", avisos)]
  if (length(avisos_djen) && is.null(erros$djen)) erros$djen <- paste(avisos_djen, collapse = " ")
  # Só metadados: o texto, os advogados, o link e o hash do DJEN não passam daqui.
  com <- as.data.frame(p$comunicacoes)
  com <- if (nrow(com)) com[, intersect(CAMPOS_DJEN, names(com)), drop = FALSE] else data.frame()
  if ("orgao" %in% names(com)) com$orgao <- sem_magistrado(com$orgao)
  dados <- as.data.frame(p$dados)
  if ("orgao_julgador" %in% names(dados)) dados$orgao_julgador <- sem_magistrado(dados$orgao_julgador)
  list(
    numero = p$numero, dados = dados, movimentos = as.data.frame(p$movimentos),
    comunicacoes = com, erros = erros, segundos = as.numeric(Sys.time() - inicio, units = "secs")
  )
}

# O resultado do acompanhar() nos esquemas da carteira (uma linha de processo, comunicações, movimentos).
montar_tabelas <- function(r, banco) {
  numero <- r$numero
  dados <- r$dados
  campo <- function(nome) as.character(if (nome %in% names(dados)) dados[[nome]][1] else NA_character_)
  tribunal <- campo("tribunal")

  com <- r$comunicacoes
  comunicacoes <- if (nrow(com)) {
    data.frame(
      id = as.character(com$id), numero = numero, banco = banco,
      tribunal = ifelse(is.na(com$tribunal), tribunal, com$tribunal),
      data = as.Date(substr(com$data, 1, 10)), tipo = com$tipo, documento = com$documento,
      classe = com$classe, orgao = com$orgao
    )
  } else ESQUEMAS$comunicacoes
  comunicacoes <- comunicacoes[order(comunicacoes$data, decreasing = TRUE), ]

  # Na linha do tempo do acompanhar(), os movimentos do DataJud levam "[G1] " na frente quando o
  # processo tem mais de uma instância; o código do movimento não vem nela.
  mov <- r$movimentos
  mov <- if (nrow(mov)) mov[mov$fonte == "datajud", , drop = FALSE] else mov
  movimentos <- if (nrow(mov)) {
    marcado <- grepl("^\\[[^]]+\\] ", mov$descricao)
    data.frame(
      numero = numero, data_hora = para_data_hora(mov$data), codigo = NA_character_,
      descricao = sub("^\\[[^]]+\\] ", "", mov$descricao),
      grau = ifelse(marcado, sub("^\\[([^]]+)\\] .*$", "\\1", mov$descricao), campo("grau"))
    )
  } else ESQUEMAS$movimentos
  movimentos <- movimentos[order(movimentos$data_hora, decreasing = TRUE), ]

  situacao <- if (!is.null(r$erros$datajud)) "erro" else if (!nrow(movimentos)) "sem registro" else "ok"
  ultima <- if (nrow(comunicacoes)) comunicacoes[1, ] else NULL
  classe_datajud <- campo("classe")
  processo <- data.frame(
    numero = numero, banco = banco, bancos = banco, tribunal = tribunal,
    classe_djen = ultima$classe %||% NA_character_,
    orgao = ultima$orgao %||% campo("orgao_julgador"),
    comunicacoes = nrow(comunicacoes),
    primeira_comunicacao = if (nrow(comunicacoes)) min(comunicacoes$data) else as.Date(NA),
    ultima_comunicacao = if (nrow(comunicacoes)) max(comunicacoes$data) else as.Date(NA),
    ultimo_tipo = ultima$tipo %||% NA_character_,
    ultimo_documento = ultima$documento %||% NA_character_,
    classe_datajud = classe_datajud,
    orgao_julgador = campo("orgao_julgador"),
    grau = campo("grau"),
    data_ajuizamento = as.Date(para_data_hora(campo("data_ajuizamento"))),
    datajud_em = if (situacao == "erro") NA_character_ else agora(),
    situacao_datajud = situacao,
    ultimo_movimento_em = if (nrow(movimentos)) movimentos$data_hora[1] else as.POSIXct(NA, tz = "UTC"),
    ultimo_movimento = if (nrow(movimentos)) movimentos$descricao[1] else NA_character_,
    movimentos = nrow(movimentos),
    classe = NA_character_
  )
  processo$classe <- if (is.na(classe_datajud) || !nzchar(classe_datajud)) processo$classe_djen else classe_datajud
  list(processo = processo, comunicacoes = comunicacoes, movimentos = movimentos, situacao = situacao)
}

salvar_na_carteira <- function(tabelas, r) {
  atual <- lapply(setNames(names(ESQUEMAS), names(ESQUEMAS)), ler_tabela)
  processo <- tabelas$processo
  numero <- processo$numero
  anterior <- atual$processos[atual$processos$numero == numero, , drop = FALSE]
  movimentos <- tabelas$movimentos
  if (nrow(anterior)) {
    # Se o DataJud falhou agora, o cadastro e os movimentos de antes ficam.
    if (tabelas$situacao == "erro" && identical(anterior$situacao_datajud[1], "ok")) {
      cadastro <- c("classe_datajud", "orgao_julgador", "grau", "data_ajuizamento", "datajud_em", "situacao_datajud",
                    "ultimo_movimento_em", "ultimo_movimento", "movimentos")
      processo[cadastro] <- anterior[1, cadastro]
      processo$classe <- processo$classe_datajud %||% processo$classe_djen
      movimentos <- atual$movimentos[atual$movimentos$numero == numero, , drop = FALSE]
    }
    processo$bancos <- paste(sort(unique(c(strsplit(anterior$bancos[1] %||% "", ", ")[[1]], processo$banco))), collapse = ", ")
    # O acompanhar() não traz o código do movimento: o da coleta, quando o movimento já estava lá, fica.
    antigos <- atual$movimentos[atual$movimentos$numero == numero, , drop = FALSE]
    if (nrow(antigos) && nrow(movimentos)) {
      codigo <- antigos$codigo[match(paste(movimentos$data_hora, movimentos$descricao), paste(antigos$data_hora, antigos$descricao))]
      movimentos$codigo <- coalesce(movimentos$codigo, codigo)
    }
  }

  processos <- rbind(atual$processos[atual$processos$numero != numero, , drop = FALSE], processo[names(ESQUEMAS$processos)])
  processos <- processos[order(processos$ultima_comunicacao, decreasing = TRUE, na.last = TRUE), ]
  comunicacoes <- rbind(atual$comunicacoes[atual$comunicacoes$numero != numero, , drop = FALSE], tabelas$comunicacoes)
  movimentos <- rbind(atual$movimentos[atual$movimentos$numero != numero, , drop = FALSE], movimentos)
  erro <- if (length(r$erros)) paste(sprintf("%s: %s", names(r$erros), unlist(r$erros)), collapse = " | ") else NA_character_
  coleta <- data.frame(
    coletado_em = agora(), fonte = "Consulta ao vivo", banco = processo$banco, tribunal = processo$tribunal,
    janela_inicio = as.Date(NA), janela_fim = Sys.Date(), registros = nrow(tabelas$comunicacoes) + nrow(tabelas$movimentos),
    processos = 1L, segundos = round(r$segundos, 1), erro = substr(erro, 1, 300)
  )
  coletas <- rbind(atual$coletas, coleta)

  gravar_tabela(processos, "processos")
  gravar_tabela(comunicacoes, "comunicacoes")
  gravar_tabela(movimentos, "movimentos")
  gravar_tabela(coletas, "coletas")
  writeLines(
    sprintf('{\n  "processos": "%s",\n  "comunicacoes": "%s",\n  "movimentos": "%s"\n}', agora(), agora(), agora()),
    arquivo_dados("_atualizacoes.json"), useBytes = TRUE
  )
}

mensagem_amigavel <- function(fonte, erro) {
  nome <- c(datajud = "DataJud", djen = "DJEN")[[fonte]] %||% fonte
  if (grepl("429", erro)) {
    sprintf("O %s limitou as consultas agora (HTTP 429, excesso de pedidos). Espere uns segundos e consulte de novo.", nome)
  } else if (grepl("HTTP 5\\d\\d", erro)) {
    sprintf("O %s está instável (erro do servidor dele). Tente de novo em instantes.", nome)
  } else if (grepl("timeout|timed out|resolve|connect", erro, ignore.case = TRUE)) {
    sprintf("Sem resposta do %s (rede ou tempo esgotado).", nome)
  } else if (grepl("tribunal", erro, ignore.case = TRUE)) {
    "Não reconheci o tribunal pelo número: confira os dígitos do segmento e do tribunal (J.TR)."
  } else {
    sprintf("O %s respondeu com erro: %s", nome, substr(erro, 1, 160))
  }
}
