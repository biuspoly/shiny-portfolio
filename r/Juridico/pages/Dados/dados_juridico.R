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

# Os bancos que a coleta acompanha.
BANCOS <- c("Banco do Brasil", "Caixa", "Bradesco", "Itaú", "Santander")
# Fixa e conferida para daltonismo; a mesma do app em Python.
CORES_BANCOS <- c("Banco do Brasil" = "#A3304B", "Caixa" = "#2F74B5", "Bradesco" = "#C0851C",
                  "Itaú" = "#8D5CC2", "Santander" = "#3A9A5B")
# O catálogo dos bancos brasileiros (o mesmo CSV do app em Python, python/Juridico/core/bancos.csv):
# nome curto, sigla, ícone (www/img/bancos/) e as razões sociais com que aparecem no DJEN. Os ícones
# são os do Financeiro original, os do repositório público Tgentil/Bancos-em-SVG e quatro desenhados aqui.
CATALOGO_BANCOS <- utils::read.csv(paste0(diretorio, "pages/Dados/bancos.csv"), sep = ";",
                                   stringsAsFactors = FALSE, fileEncoding = "UTF-8")
ICONES_BANCOS <- setNames(CATALOGO_BANCOS$icone, CATALOGO_BANCOS$nome)
# Os da coleta primeiro, depois o resto do catálogo em ordem alfabética (a lista da Consulta ao Vivo).
TODOS_BANCOS <- c(BANCOS, sort(setdiff(CATALOGO_BANCOS$nome, BANCOS)))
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

# A hora dos movimentos que o RJud (0.9.0 em diante) devolve em `data_hora`, como o tribunal escreveu, no
# rótulo UTC da carteira (a hora fica a mesma; a coleta grava assim). Sem a hora, vale o dia.
hora_do_movimento <- function(mov) {
  if (!"data_hora" %in% names(mov)) return(para_data_hora(mov$data))
  saida <- as.POSIXct(format(mov$data_hora, "%Y-%m-%d %H:%M:%S"), format = "%Y-%m-%d %H:%M:%S", tz = "UTC")
  sem_hora <- is.na(saida)
  saida[sem_hora] <- para_data_hora(mov$data[sem_hora])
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

# Bancos --------------------------------------------------------------------------------------------

# A cor de um banco nos gráficos e nos cartões. Os de fora da coleta ficam em tons neutros, fixos para
# cada banco: a cor da marca brigaria com as cinco validadas (o vermelho do Banco do Nordeste e o vinho do
# Banco do Brasil, por exemplo). A mesma regra do app em Python.
CORES_EXTRAS <- c("#5B7B7A", "#8C5E58", "#4A4A4A", "#B08D57", "#2E6F8E", "#7A6A9A")
cor_banco <- function(bancos) {
  vapply(bancos, function(b) {
    if (b %in% names(CORES_BANCOS)) return(CORES_BANCOS[[b]])
    posicao <- match(b, TODOS_BANCOS)
    if (is.na(posicao)) "#9A9A9A" else CORES_EXTRAS[(posicao - length(BANCOS) - 1) %% length(CORES_EXTRAS) + 1]
  }, character(1), USE.NAMES = FALSE)
}

# Os bancos da coleta e, depois deles, os que entraram na carteira pela Consulta ao Vivo.
bancos_da_base <- function(p) {
  presentes <- unique(unlist(strsplit(stats::na.omit(p$bancos), ", ", fixed = TRUE)))
  c(BANCOS, sort(setdiff(presentes[nzchar(presentes)], BANCOS)))
}

# Caixa alta, sem acento e só letras e números separados por um espaço ("S/A" vira "S A").
normalizar_texto_banco <- function(x) {
  x <- chartr("áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ",
              "aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC", ifelse(is.na(x), "", x))
  trimws(gsub("[^A-Z0-9]+", " ", toupper(x)))
}

BUSCAS_BANCOS <- setNames(
  paste0("(?<![A-Z0-9])(?:", CATALOGO_BANCOS$padroes, ")(?![A-Z0-9])"),
  CATALOGO_BANCOS$nome
)

# Os bancos de um processo, do mais provável ao menos, pelas comunicações do DJEN. A mesma regra do app
# em Python (core/bancos.py): as partes (os destinatários) pesam mais que o texto, porque no texto um
# banco também aparece sem ser parte (o depósito judicial "na Caixa Econômica Federal", por exemplo).
# Cada parte em que o banco aparece vale 10; cada texto, até 3. Partes e texto são lidos aqui e
# descartados: só o nome do banco do catálogo segue adiante.
identificar_bancos <- function(textos, partes = character(0)) {
  pontos_em <- function(x, peso, teto) {
    x <- normalizar_texto_banco(x)
    x <- x[nzchar(x)]
    vapply(BUSCAS_BANCOS, function(busca) {
      if (!length(x)) return(0)
      peso * sum(pmin(lengths(regmatches(x, gregexpr(busca, x, perl = TRUE))), teto))
    }, numeric(1))
  }
  pontos <- pontos_em(partes, 10, 1L) + pontos_em(textos, 1, 3L)
  pontos <- pontos[pontos > 0]
  names(pontos)[order(-pontos, match(names(pontos), CATALOGO_BANCOS$nome))]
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

# `djen_navegador`: as comunicações que o navegador buscou (pages/Dados/djen_navegador.R). Com elas, o
# RJud consulta só o DataJud; sem elas, o RJud consulta as duas fontes, como sempre. O RJud funciona: o
# desvio é por uma limitação do DJEN, que só atende endereços no Brasil (o app publicado roda fora do país).
consultar_processo <- function(numero, djen_navegador = NULL) {
  inicio <- Sys.time()
  avisos <- character(0)
  com_navegador <- djen_do_navegador(djen_navegador)
  fontes <- if (is.null(com_navegador)) c("datajud", "djen") else "datajud"
  # O DJEN avisa (warning) quando não responde 200; o DataJud para com erro. O acompanhar() guarda os
  # erros em $erros; os avisos são recolhidos aqui para virar mensagem na tela.
  p <- withCallingHandlers(
    RJud::acompanhar(numero, fontes = fontes),
    warning = function(w) {
      avisos <<- c(avisos, conditionMessage(w))
      invokeRestart("muffleWarning")
    }
  )
  erros <- as.list(p$erros)
  avisos_djen <- avisos[grepl("DJEN", avisos)]
  if (length(avisos_djen) && is.null(erros$djen)) erros$djen <- paste(avisos_djen, collapse = " ")
  com <- if (is.null(com_navegador)) as.data.frame(p$comunicacoes) else com_navegador
  # O banco (ou os bancos) do processo, reconhecido nas partes e no texto das comunicações antes de serem
  # descartados. As partes só vêm pelo navegador: a RJud não devolve os destinatários, e aí vale só o texto.
  partes <- if ("partes" %in% names(com)) unlist(strsplit(com$partes[!is.na(com$partes)], "\n", fixed = TRUE)) else character(0)
  bancos <- if (nrow(com) && "texto" %in% names(com)) identificar_bancos(com$texto, partes) else character(0)
  # Só metadados: o texto, os advogados, o link e o hash do DJEN não passam daqui.
  com <- if (nrow(com)) com[, intersect(CAMPOS_DJEN, names(com)), drop = FALSE] else data.frame()
  if ("orgao" %in% names(com)) com$orgao <- sem_magistrado(com$orgao)
  dados <- as.data.frame(p$dados)
  if ("orgao_julgador" %in% names(dados)) dados$orgao_julgador <- sem_magistrado(dados$orgao_julgador)
  list(
    numero = p$numero, dados = dados, movimentos = as.data.frame(p$movimentos),
    comunicacoes = com, bancos = bancos, erros = erros, segundos = as.numeric(Sys.time() - inicio, units = "secs"),
    djen_pelo_navegador = !is.null(com_navegador)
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
      numero = numero, data_hora = hora_do_movimento(mov), codigo = NA_character_,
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
  } else if (fonte == "djen" && grepl("403", erro)) {
    # Só chega aqui quando o navegador também não conseguiu (por exemplo, quem consulta está fora do Brasil).
    paste("Limitação do DJEN: a API de comunicações só atende endereços no Brasil e recusou o pedido (HTTP 403).",
          "O RJud funciona; o que faltou foi um ponto de saída no Brasil. O cadastro e os movimentos (DataJud)",
          "vieram normalmente.")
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
