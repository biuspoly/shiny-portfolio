# Carregamento lazy de modulos de pagina (o mesmo do Comercial).
# Cada modulo e carregado (source) apenas na primeira vez que o usuario
# acessa a aba correspondente. Chamadas subsequentes reutilizam o que ja
# foi definido no ambiente do server.
#
# Uso dentro do server (apos definir diretorio):
#   source(glue("{diretorio}pages/lazy_loader.R"), local = TRUE, encoding = "UTF-8")
#   setup_lazy_modules(output, diretorio, environment())

setup_lazy_modules <- function(output, diretorio, server_env) {

  modulos <- list(
    list(id = "conteudo_visao_geral_jur", script = "Visao Geral/pag_visao_geral.R", fn = "pag_visao_geral"),
    list(id = "conteudo_processos_jur",   script = "Processos/pag_processos.R",     fn = "pag_processos"),
    list(id = "conteudo_consulta_jur",    script = "Consulta/pag_consulta.R",       fn = "pag_consulta"),
    list(id = "conteudo_coletas_jur",     script = "Coletas/pag_coletas.R",         fn = "pag_coletas")
  )

  for (m in modulos) {
    local({
      mod      <- m
      carregado <- FALSE

      output[[mod$id]] <- renderUI({
        if (!carregado) {
          source(
            paste0(diretorio, "pages/", mod$script),
            local    = server_env,
            encoding = "UTF-8"
          )
          carregado <<- TRUE
        }
        get(mod$fn, envir = server_env)()
      })
    })
  }
}
