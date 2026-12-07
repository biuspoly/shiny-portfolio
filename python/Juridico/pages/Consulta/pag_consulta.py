from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados, fontes, linha_tempo
from core.compat import NO_NAVEGADOR
from core.cores import CREME, TEXTO_ESCURO
from core.filtros import OPCOES_SELECT, filtro
from core.selo_banco import selo_banco
from pages.Consulta.Dados.dados_consulta import O_QUE_E_GUARDADO, banco_na_carteira, resumo

TEMA_CADASTRO = ui.value_box_theme(bg=CREME, fg=TEXTO_ESCURO)


@module.ui
def pag_consulta_ui() -> ui.Tag:
    return ui.div(
        ui.card(
            ui.div(
                filtro(ui.input_text("numero", "Número CNJ", placeholder="0000000-00.0000.8.20.0000"), 4),
                filtro(
                    ui.input_selectize(
                        "sugestao",
                        "ou um da carteira",
                        choices=[],
                        options={**OPCOES_SELECT, "placeholder": "Digite parte do número"},
                    ),
                    4,
                ),
                filtro(
                    ui.input_task_button(
                        "consultar",
                        "Consultar DataJud + DJEN",
                        icon=icon_svg("magnifying-glass", a11y="deco"),
                        label_busy="Consultando...",
                        class_="btn-confirmar-jur w-100",
                    ),
                    4,
                ),
                class_="filtros-jur",
            ),
            ui.p(
                "As duas fontes são consultadas ao mesmo tempo; o DataJud às vezes limita as consultas e leva até "
                "30 segundos. ",
                ui.popover(
                    ui.span(icon_svg("circle-info", a11y="deco"), " O que é guardado", class_="btn-link-jur"),
                    ui.markdown(O_QUE_E_GUARDADO),
                    placement="bottom",
                ),
                class_="text-muted small mt-2 mb-0",
            ),
            class_="my-4",
        ),
        ui.output_ui("resultado"),
        class_="jur-modulo",
    )


@module.server
def pag_consulta_server(input, output, session, base, versao, pedido):
    @reactive.effect
    def _sugestoes():
        numeros = base().processos.sort("numero")["numero"].to_list()
        ui.update_selectize("sugestao", choices=[""] + numeros, selected="", server=True)

    @reactive.effect
    @reactive.event(input.sugestao)
    def _usar_sugestao():
        if input.sugestao():
            ui.update_text("numero", value=input.sugestao())

    @ui.bind_task_button(button_id="consultar")
    @reactive.extended_task
    async def tarefa(numero: str) -> fontes.Consulta:
        return await fontes.consultar(numero)

    def _disparar(texto: str) -> None:
        try:
            numero = fontes.validar_numero(texto)
        except ValueError as erro:
            ui.notification_show(str(erro), type="warning", duration=6)
            return
        tarefa.invoke(numero)

    @reactive.effect
    @reactive.event(input.consultar)
    def _consultar():
        _disparar(input.numero())

    @reactive.effect
    @reactive.event(pedido)
    def _pedido_da_carteira():
        # "Atualizar ao vivo" na tela Processos: traz o número e já consulta.
        numero, _vez = pedido()
        ui.update_text("numero", value=numero)
        _disparar(numero)

    @reactive.calc
    def consulta() -> fontes.Consulta | None:
        return tarefa.result() if tarefa.status() == "success" else None

    @reactive.effect
    @reactive.event(input.salvar)
    def _salvar():
        c = consulta()
        if c is None:
            return
        try:
            mensagem = dados.salvar_consulta(c, input.banco_salvar())
        except Exception as erro:  # disco somente leitura, por exemplo
            ui.notification_show(f"Não deu para gravar: {erro}", type="error", duration=8)
            return
        versao.set(versao() + 1)
        ui.notification_show(mensagem, type="message", duration=6)

    def _situacao_fonte(nome: str, erro: str | None, segundos: float, quantidade: int, unidade: str) -> ui.Tag:
        if erro:
            return ui.div(
                icon_svg("triangle-exclamation", a11y="deco"),
                ui.tags.strong(f" {nome}: "),
                erro,
                class_="fonte-status fonte-erro",
            )
        return ui.div(
            icon_svg("circle-check", a11y="deco"),
            ui.tags.strong(f" {nome}: "),
            f"{dados.inteiro(quantidade)} {unidade} em {segundos:.1f} s",
            class_="fonte-status fonte-ok",
        )

    def _rodape_salvar(c: fontes.Consulta) -> ui.Tag | None:
        if c.erro_datajud and c.erro_djen:
            return None
        banco = banco_na_carteira(base(), c.numero)
        aviso = (
            "No site de demonstração (Python no navegador) o que você salva fica só nesta aba."
            if NO_NAVEGADOR
            else "Grava nos parquets da carteira, como o coletor."
        )
        return ui.card_footer(
            ui.div(
                filtro(
                    ui.input_selectize(
                        "banco_salvar", "Banco do processo", dados.BANCOS, selected=banco or dados.BANCOS[0]
                    ),
                    4,
                ),
                filtro(
                    ui.input_action_button(
                        "salvar",
                        "Atualizar na carteira" if banco else "Salvar na carteira",
                        icon=icon_svg("floppy-disk", a11y="deco"),
                        class_="btn-dourado-jur w-100",
                    ),
                    3,
                ),
                filtro(ui.p(aviso, class_="text-muted small mb-1"), 5),
                class_="filtros-jur",
            )
        )

    @render.ui
    def resultado():
        status = tarefa.status()
        if status in ("initial", "running"):
            rodando = status == "running"
            return ui.card(
                ui.div(
                    ui.div(class_="spinner-border") if rodando else icon_svg("gavel", height="2.4em", a11y="deco"),
                    ui.h5(
                        "Consultando DataJud e DJEN..." if rodando else "Consulta ao vivo nas fontes públicas",
                        class_="mt-3",
                    ),
                    None
                    if rodando
                    else ui.p(
                        "Digite um número CNJ (ou escolha um da carteira) e consulte o DataJud e o DJEN agora. "
                        "O resultado aparece aqui e pode ser gravado na carteira.",
                        class_="text-muted",
                    ),
                    class_="vazio-consulta",
                )
            )
        if status == "error":
            try:
                tarefa.result()
                motivo = "erro desconhecido"
            except Exception as erro:  # o result() devolve o erro da tarefa
                motivo = str(erro)
            return ui.card(ui.div(f"A consulta falhou: {motivo}", class_="text-danger"))

        c = consulta()
        r = resumo(c)
        banco = banco_na_carteira(base(), c.numero)
        eventos = dados.linha_do_tempo_consulta(c)
        return ui.TagList(
            ui.card(
                ui.card_header(
                    ui.div(
                        selo_banco(banco, com_nome=True) if banco else None,
                        ui.tags.strong(c.numero, class_="numero-cnj"),
                        ui.span(c.tribunal, class_="selo"),
                        ui.span("na carteira" if banco else "fora da carteira", class_="selo selo-assunto"),
                        class_="cabecalho-processo-esq",
                    )
                ),
                ui.layout_columns(
                    _situacao_fonte("DataJud", c.erro_datajud, c.segundos_datajud, len(c.movimentos), "movimentos"),
                    _situacao_fonte("DJEN", c.erro_djen, c.segundos_djen, len(c.comunicacoes), "comunicações"),
                    col_widths=(6, 6),
                ),
                ui.layout_columns(
                    ui.value_box(
                        "Classe", r["classe"], showcase=icon_svg("tag"), theme=TEMA_CADASTRO, class_="kpi-texto"
                    ),
                    ui.value_box(
                        "Órgão julgador",
                        r["orgao"],
                        showcase=icon_svg("building-columns"),
                        theme=TEMA_CADASTRO,
                        class_="kpi-texto",
                    ),
                    ui.value_box(
                        "Ajuizamento",
                        r["ajuizamento"],
                        ui.p(f"Grau: {r['grau']}"),
                        showcase=icon_svg("calendar-days"),
                        theme=TEMA_CADASTRO,
                        class_="kpi-texto",
                    ),
                    col_widths=(4, 4, 4),
                ),
                ui.div(*[ui.span(a, class_="selo selo-assunto") for a in r["assuntos"]], class_="selos")
                if r["assuntos"]
                else None,
                _rodape_salvar(c),
                class_="my-4",
            ),
            ui.card(
                ui.card_header(f"Linha do tempo ({dados.inteiro(len(eventos))} eventos)"),
                ui.output_data_frame("linha_do_tempo"),
                ui.tags.style(linha_tempo.css_larguras(f"#{session.ns('linha_do_tempo')}")),
                class_="mb-4",
            ),
        )

    @render.data_frame
    def linha_do_tempo():
        c = consulta()
        return linha_tempo.tabela_eventos(dados.linha_do_tempo_consulta(c) if c else [], altura="420px")
