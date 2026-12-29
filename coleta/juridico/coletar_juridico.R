# Coleta do Jurídico: processos em que bancos são parte, nos TJs do Nordeste, pelas fontes públicas
# do RJud (DJEN para descobrir os processos e as comunicações; DataJud para cadastro e movimentos).
#
# Grava SÓ METADADOS em parquet: número, tribunal, classe, órgão, datas, tipo de comunicação e os
# movimentos (tabela processual do CNJ). Não grava o texto das decisões, nem advogados, nem links:
# o portfólio é público e esses campos trazem nomes de pessoas físicas.
#
# É incremental: junta o que já está nos parquets com o que chegou, e só consulta no DataJud o
# processo novo ou que teve comunicação depois da última consulta.
#
# Uso (da raiz do repositório shiny-portfolio):
#   Rscript coleta/juridico/coletar_juridico.R                 # 30 dias, até 40 processos por banco
#   Rscript coleta/juridico/coletar_juridico.R 15 20           # 15 dias, até 20 processos por banco
# Grava em python/Juridico/data/ e copia para r/Juridico/data/ (os dois apps leem os mesmos arquivos).

suppressPackageStartupMessages({
  library(RJud)
  library(nanoparquet)
})

argumentos <- commandArgs(trailingOnly = TRUE)
DIAS <- if (length(argumentos) >= 1) as.integer(argumentos[1]) else 30L
MAX_POR_BANCO <- if (length(argumentos) >= 2) as.integer(argumentos[2]) else 40L
PAGINAS_DJEN <- 4L # até 200 comunicações por banco e tribunal em cada coleta

# Razão social como o DJEN filtra (nomeParte) -> nome curto do app.
BANCOS <- c(
  "BANCO DO BRASIL S A" = "Banco do Brasil",
  "CAIXA ECONOMICA FEDERAL" = "Caixa",
  "BANCO BRADESCO S A" = "Bradesco",
  "ITAU UNIBANCO S A" = "Itaú",
  "BANCO SANTANDER (BRASIL) S A" = "Santander"
)
# Os estados das revendas fictícias do portfólio (Natal, Fortaleza, Teresina, São Luís).
TRIBUNAIS <- c("TJRN", "TJCE", "TJPI", "TJMA")
# Ensaio: 3º e 4º argumentos restringem a um banco (razão social) e a um tribunal.
if (length(argumentos) >= 3) BANCOS <- BANCOS[argumentos[3]]
if (length(argumentos) >= 4) TRIBUNAIS <- argumentos[4]
PASTA_SAIDA <- Sys.getenv("JURIDICO_SAIDA", unset = "")

raiz <- normalizePath(".", winslash = "/")
pasta <- if (nzchar(PASTA_SAIDA)) PASTA_SAIDA else file.path(raiz, "python", "Juridico", "data")
pasta_r <- if (nzchar(PASTA_SAIDA)) file.path(PASTA_SAIDA, "r") else file.path(raiz, "r", "Juridico", "data")
dir.create(pasta, recursive = TRUE, showWarnings = FALSE)

`%||%` <- function(a, b) if (is.null(a) || length(a) == 0 || (length(a) == 1 && is.na(a))) b else a
agora <- function() format(Sys.time(), "%Y-%m-%dT%H:%M:%S")
passo <- function(...) message(format(Sys.time(), "%H:%M:%S"), "  ", sprintf(...))

ler <- function(nome) {
  arquivo <- file.path(pasta, paste0(nome, ".parquet"))
  if (file.exists(arquivo)) as.data.frame(read_parquet(arquivo)) else NULL
}
gravar <- function(tabela, nome) {
  write_parquet(tabela, file.path(pasta, paste0(nome, ".parquet")))
  passo("%s.parquet: %d linhas", nome, nrow(tabela))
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

# A hora dos movimentos que o RJud (0.9.0 em diante) devolve em `data_hora`, como o tribunal escreveu, no
# rótulo UTC dos parquets (a hora fica a mesma). Sem a hora, vale o dia. A mesma regra do app em R.
hora_do_movimento <- function(mov) {
  if (!"data_hora" %in% names(mov)) return(para_data_hora(mov$data))
  saida <- as.POSIXct(format(mov$data_hora, "%Y-%m-%d %H:%M:%S"), format = "%Y-%m-%d %H:%M:%S", tz = "UTC")
  sem_hora <- is.na(saida)
  saida[sem_hora] <- para_data_hora(mov$data[sem_hora])
  saida
}

# O órgão às vezes traz o nome do magistrado ("Gab. Des. Fulano na Câmara Cível", "GADES - FULANO",
# "GABINETE DA DESEMBARGADORA FULANA", "... - Juíza Convocada Dra. Fulana"): fica só o cargo.
# A mesma regra dos dois apps (r/Juridico/pages/Dados/dados_juridico.R e python/Juridico/core/dados.py).
sem_magistrado <- function(x) {
  x <- as.character(x)
  x <- sub("(?i)\\s*-\\s*Ju[ií�]za?\\s+Convocad[oa]\\b.*$", "", x, perl = TRUE)
  x[grepl("(?i)^GADES\\b", x, perl = TRUE)] <- "Gabinete de Desembargador(a)"
  nome <- "\\s+(?!VICE|PRESID).+?(?=\\s+n[oa]\\s+|\\s*\\(|$)"
  inicio <- "(?i)^(?:Gab\\.|Gabinete)\\s+(?:d[oa]\\s+)?"
  x <- sub(paste0(inicio, "Des(?:embargadora?|[ªa�]\\.?|\\.)", nome), "Gab. de Desembargador(a)", x, perl = TRUE)
  sub(paste0(inicio, "Ju[ií�]za?", nome), "Gab. de Juiz(a)", x, perl = TRUE)
}

inicio_coleta <- Sys.time()
data_fim <- Sys.Date()
data_inicio <- data_fim - DIAS
passo("Coleta do Jurídico: %d bancos x %d tribunais, %s a %s, até %d processos por banco",
      length(BANCOS), length(TRIBUNAIS), data_inicio, data_fim, MAX_POR_BANCO)

# 1) DJEN: as comunicações de cada banco em cada tribunal (só os campos de metadado) -------------
log_coletas <- list()
novas <- list()
for (razao in names(BANCOS)) {
  for (tribunal in TRIBUNAIS) {
    t0 <- Sys.time()
    erro <- NA_character_
    com <- tryCatch(
      djen_comunicacoes(nome = razao, tribunal = tribunal,
                        data_inicio = as.character(data_inicio), data_fim = as.character(data_fim),
                        itens = 50, max_paginas = PAGINAS_DJEN),
      error = function(e) { erro <<- conditionMessage(e); NULL }
    )
    qtd <- if (is.null(com)) 0L else nrow(com)
    if (qtd) {
      novas[[length(novas) + 1]] <- data.frame(
        id = as.character(com$id),
        numero = com$numero,
        banco = unname(BANCOS[razao]),
        tribunal = com$tribunal %||% tribunal,
        data = as.Date(substr(com$data, 1, 10)),
        tipo = com$tipo,
        documento = com$documento,
        classe = com$classe,
        orgao = sem_magistrado(com$orgao),
        stringsAsFactors = FALSE
      )
    }
    segundos <- round(as.numeric(Sys.time() - t0, units = "secs"), 1)
    log_coletas[[length(log_coletas) + 1]] <- data.frame(
      coletado_em = agora(), fonte = "DJEN", banco = unname(BANCOS[razao]), tribunal = tribunal,
      janela_inicio = data_inicio, janela_fim = data_fim, registros = qtd,
      processos = if (qtd) length(unique(com$numero)) else 0L, segundos = segundos, erro = erro,
      stringsAsFactors = FALSE
    )
    passo("DJEN %-16s %s: %3d comunicações (%s s)%s", BANCOS[razao], tribunal, qtd, segundos,
          if (is.na(erro)) "" else paste0("  ERRO: ", erro))
  }
}

comunicacoes <- do.call(rbind, c(list(ler("comunicacoes")), novas))
if (is.null(comunicacoes) || !nrow(comunicacoes)) stop("Nenhuma comunicação coletada nem gravada antes.")
comunicacoes <- comunicacoes[!is.na(comunicacoes$numero) & nzchar(comunicacoes$numero), ]
comunicacoes <- comunicacoes[!duplicated(comunicacoes[, c("id", "banco")]), ]
comunicacoes <- comunicacoes[order(comunicacoes$data, decreasing = TRUE), ]

# 2) A carteira: os processos de antes mais os mais recentes de cada banco, até o teto -----------
anteriores <- ler("processos")
resumo <- do.call(rbind, lapply(split(comunicacoes, comunicacoes$numero), function(c) {
  data.frame(
    numero = c$numero[1],
    banco = names(sort(table(c$banco), decreasing = TRUE))[1],
    bancos = paste(sort(unique(c$banco)), collapse = ", "),
    tribunal = c$tribunal[1],
    classe_djen = c$classe[which.max(c$data)],
    orgao = c$orgao[which.max(c$data)],
    comunicacoes = nrow(c),
    primeira_comunicacao = min(c$data),
    ultima_comunicacao = max(c$data),
    ultimo_tipo = c$tipo[which.max(c$data)],
    ultimo_documento = c$documento[which.max(c$data)],
    stringsAsFactors = FALSE
  )
}))
na_carteira <- if (!is.null(anteriores)) resumo$numero %in% anteriores$numero else rep(FALSE, nrow(resumo))
escolhidos <- resumo$numero[na_carteira]
por_tribunal <- ceiling(MAX_POR_BANCO / length(TRIBUNAIS))
for (banco in unique(resumo$banco)) {
  for (tribunal in TRIBUNAIS) {
    candidatos <- resumo[resumo$banco == banco & resumo$tribunal == tribunal & !na_carteira, ]
    candidatos <- candidatos[order(candidatos$ultima_comunicacao, decreasing = TRUE), ]
    ja <- sum(resumo$banco == banco & resumo$tribunal == tribunal & resumo$numero %in% escolhidos)
    vagas <- max(0L, por_tribunal - ja)
    escolhidos <- c(escolhidos, head(candidatos$numero, vagas))
  }
}
carteira <- resumo[resumo$numero %in% escolhidos, ]
comunicacoes <- comunicacoes[comunicacoes$numero %in% carteira$numero, ]
passo("Carteira: %d processos (%d novos)", nrow(carteira), sum(!carteira$numero %in% (anteriores$numero %||% character(0))))

# 3) DataJud: cadastro e movimentos do que é novo ou teve comunicação depois da última consulta ----
movimentos_antes <- ler("movimentos")
precisa <- vapply(seq_len(nrow(carteira)), function(i) {
  if (is.null(anteriores)) return(TRUE)
  antes <- anteriores[anteriores$numero == carteira$numero[i], ]
  if (!nrow(antes) || is.na(antes$datajud_em[1])) return(TRUE)
  as.Date(substr(antes$datajud_em[1], 1, 10)) <= carteira$ultima_comunicacao[i]
}, logical(1))
passo("DataJud: %d processos para consultar", sum(precisa))

cadastros <- list()
movimentos_novos <- list()
for (indice in which(precisa)) {
  numero <- carteira$numero[indice]
  t0 <- Sys.time()
  erro <- NA_character_
  d <- tryCatch(datajud_processo(numero, tentativas = 4),
                error = function(e) { erro <<- conditionMessage(e); NULL })
  situacao <- if (!is.null(erro) && !is.na(erro)) "erro" else if (!nrow(d$movimentos %||% data.frame())) "sem registro" else "ok"
  dados <- if (!is.null(d)) as.list(d$dados) else list()
  campo <- function(nome) as.character(if (nome %in% names(dados)) dados[[nome]][1] else NA_character_)
  cadastros[[numero]] <- data.frame(
    numero = numero,
    classe_datajud = campo("classe"),
    orgao_julgador = sem_magistrado(campo("orgao_julgador")),
    grau = campo("grau"),
    data_ajuizamento = as.Date(para_data_hora(campo("data_ajuizamento"))),
    # Com erro (em geral o 429 do DataJud), fica sem data: a próxima coleta tenta de novo.
    datajud_em = if (situacao == "erro") NA_character_ else agora(),
    situacao_datajud = situacao,
    stringsAsFactors = FALSE
  )
  if (!is.null(d) && nrow(d$movimentos)) {
    movimentos_novos[[numero]] <- data.frame(
      numero = numero,
      data_hora = hora_do_movimento(d$movimentos),
      codigo = as.character(d$movimentos$codigo),
      descricao = as.character(d$movimentos$descricao),
      grau = as.character(d$movimentos$grau),
      stringsAsFactors = FALSE
    )
  }
  passo("DataJud [%d/%d] %s: %s, %d movimentos (%s s)", match(indice, which(precisa)), sum(precisa), numero,
        situacao, if (!is.null(d)) nrow(d$movimentos) else 0L,
        round(as.numeric(Sys.time() - t0, units = "secs"), 1))
  Sys.sleep(0.5)
}

# 4) Juntar com o que já havia e gravar --------------------------------------------------------
cadastro <- do.call(rbind, cadastros)
colunas_cadastro <- c("numero", "classe_datajud", "orgao_julgador", "grau", "data_ajuizamento", "datajud_em", "situacao_datajud")
if (!is.null(anteriores)) {
  mantidos <- anteriores[!anteriores$numero %in% (cadastro$numero %||% character(0)), colunas_cadastro, drop = FALSE]
  cadastro <- rbind(mantidos, cadastro)
}
processos <- merge(carteira, cadastro, by = "numero", all.x = TRUE)

movimentos <- do.call(rbind, movimentos_novos)
if (!is.null(movimentos_antes)) {
  movimentos <- rbind(movimentos_antes[!movimentos_antes$numero %in% names(movimentos_novos), ], movimentos)
}
if (is.null(movimentos)) {
  movimentos <- data.frame(numero = character(0), data_hora = as.POSIXct(character(0), tz = "UTC"),
                           codigo = character(0), descricao = character(0), grau = character(0))
}
movimentos <- movimentos[movimentos$numero %in% processos$numero, ]
movimentos <- movimentos[order(movimentos$numero, movimentos$data_hora, decreasing = TRUE), ]

ultimo <- movimentos[!duplicated(movimentos$numero), c("numero", "data_hora", "descricao")]
names(ultimo) <- c("numero", "ultimo_movimento_em", "ultimo_movimento")
contagem <- as.data.frame(table(numero = movimentos$numero), stringsAsFactors = FALSE)
names(contagem) <- c("numero", "movimentos")
processos <- merge(processos, ultimo, by = "numero", all.x = TRUE)
processos <- merge(processos, contagem, by = "numero", all.x = TRUE)
processos$movimentos[is.na(processos$movimentos)] <- 0L
processos$classe <- ifelse(is.na(processos$classe_datajud) | !nzchar(processos$classe_datajud),
                           processos$classe_djen, processos$classe_datajud)
processos <- processos[order(processos$ultima_comunicacao, decreasing = TRUE), ]
rownames(processos) <- NULL

gravar(processos, "processos")
gravar(comunicacoes, "comunicacoes")
gravar(movimentos, "movimentos")
coletas <- do.call(rbind, c(list(ler("coletas")), log_coletas))
gravar(coletas, "coletas")
writeLines(
  sprintf('{\n  "processos": "%s",\n  "comunicacoes": "%s",\n  "movimentos": "%s"\n}', agora(), agora(), agora()),
  file.path(pasta, "_atualizacoes.json"), useBytes = TRUE
)

dir.create(pasta_r, recursive = TRUE, showWarnings = FALSE)
invisible(file.copy(list.files(pasta, pattern = "\\.(parquet|json)$", full.names = TRUE), pasta_r, overwrite = TRUE))
passo("Copiado para r/Juridico/data. Coleta em %.1f min.", as.numeric(Sys.time() - inicio_coleta, units = "mins"))
