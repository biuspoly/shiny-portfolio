from faicons import icon_svg
from shiny import module, reactive, render, ui

from core import dados, djen_navegador, fontes, linha_tempo
from core.compat import NO_NAVEGADOR
from core.filtros import OPCOES_SELECT, grupo
from core.selo_banco import render_selectize_bancos, selo_banco
from pages.Consulta.Dados.dados_consulta import (
    O_QUE_E_GUARDADO,
    banco_na_carteira,
    banco_sugerido,
    escolhas_banco,
    resumo,
)

TEMA_FICHA = ui.value_box_theme(bg="#fff", fg="#2b2523")


def _campo(rotulo: str, valor, icone: str, detalhe=None) -> ui.Tag:
    return ui.value_box(
        rotulo,
        valor or "-",
        ui.p(detalhe) if detalhe else None,
        theme=TEMA_FICHA,
        class_="campo-ficha",
    )


@module.ui
def pag_consulta_lateral() -> ui.Tag:
    return ui.TagList(
        grupo(
            "Número CNJ",
            ui.input_text("numero", None, placeholder="0000000-00.0000.8.20.0000", width="100%"),
        ),
        grupo(
            "Ou um da carteira",
            ui.input_selectize(
                "sugestao",
                None,
                choices=[],
                options={**OPCOES_SELECT, "placeholder": "Digite parte do número"},
                width="100%",
            ),
        ),
        ui.input_task_button(
            "consultar",
            "Consultar DataJud + DJEN",
            icon=icon_svg("magnifying-glass", a11y="deco"),
            label_busy="Consultando...",
            class_="btn-confirmar-jur w-100",
        ),
        ui.p(
            "O DataJud às vezes limita as consultas e leva até 30 segundos. ",
            ui.tags.b("Limitação do DJEN:"),
            " a API dele só atende endereços no Brasil. O código funciona: rodando no Brasil, o servidor busca as "
            "duas fontes. Como o servidor deste app fica fora do país, aqui as comunicações do DJEN são buscadas "
            "pelo seu navegador. ",
            ui.popover(
                ui.span(icon_svg("circle-info", a11y="deco"), " O que é guardado", class_="btn-link-jur"),
                ui.markdown(O_QUE_E_GUARDADO),
                placement="right",
            ),
            class_="lateral-nota",
        ),
    )


@module.ui
def pag_consulta_ui() -> ui.Tag:
    return ui.div(ui.output_ui("resultado"), class_="jur-modulo")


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
    async def tarefa(numero: str, djen_navegador: dict | None) -> fontes.Consulta:
        return await fontes.consultar(numero, djen_navegador)

    # 1º passo: o navegador busca o DJEN (limitação do DJEN: só atende endereços no Brasil, e o servidor
    # publicado fica fora do país; ver core/djen_navegador.py). No Shinylive o Python já roda no navegador.
    async def _disparar(texto: str) -> None:
        try:
            numero = fontes.validar_numero(texto)
        except ValueError as erro:
            ui.notification_show(str(erro), type="warning", duration=6)
            return
        if NO_NAVEGADOR:
            tarefa.invoke(numero, None)
            return
        ui.update_task_button("consultar", state="busy")
        await session.send_custom_message(
            djen_navegador.MENSAGEM, {"numero": dados.so_digitos(numero), "resposta": session.ns("djen_navegador")}
        )

    # 2º passo: com as comunicações do navegador (ou sem elas, se ele não conseguiu), o servidor consulta o DataJud.
    @reactive.effect
    @reactive.event(input.djen_navegador)
    def _com_djen_do_navegador():
        resposta = input.djen_navegador()
        tarefa.invoke(dados.formatar_cnj(resposta["numero"]), resposta)

    @reactive.effect
    @reactive.event(input.consultar)
    async def _consultar():
        await _disparar(input.numero())

    @reactive.effect
    @reactive.event(pedido)
    async def _pedido_da_carteira():
        # "Atualizar ao vivo" na tela Processos: traz o número e já consulta.
        numero, _vez = pedido()
        ui.update_text("numero", value=numero)
        await _disparar(numero)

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
        return ui.value_box(
            nome,
            erro or f"{dados.inteiro(quantidade)} {unidade}",
            None if erro else ui.p(f"em {segundos:.1f} s"),
            theme=ui.value_box_theme(bg="#fbf1e2", fg="#7a5519")
            if erro
            else ui.value_box_theme(bg="#eef6f1", fg="#2c6a43"),
            class_="campo-ficha",
        )

    def _bancos_achados(c: fontes.Consulta) -> ui.Tag | None:
        """Os bancos reconhecidos nas comunicações do DJEN, cada um com o seu ícone."""
        if c.erro_djen:
            return None
        if not c.bancos:
            if not c.comunicacoes:
                return None
            return ui.p("Nenhum banco do catálogo nas comunicações do DJEN.", class_="text-muted small mb-0")
        return ui.div(
            ui.span("Bancos nas comunicações", class_="bancos-achados-titulo"),
            *[selo_banco(b, com_nome=True) for b in c.bancos],
            class_="bancos-achados",
        )

    def _salvar_na_carteira(c: fontes.Consulta) -> ui.Tag | None:
        if c.erro_datajud and c.erro_djen:
            return None
        banco = banco_na_carteira(base(), c.numero)
        aviso = (
            "No site de demonstração (Python no navegador) o que você salva fica só nesta aba."
            if NO_NAVEGADOR
            else "Grava nos parquets da carteira, como o coletor."
        )
        # Logo abaixo dos bancos achados (não no rodapé): assim a lista abre com espaço, sem passar da janela.
        return ui.div(
            ui.div(
                ui.input_selectize(
                    "banco_salvar",
                    "Banco do processo",
                    escolhas_banco(base(), c),
                    selected=banco_sugerido(base(), c) or dados.BANCOS[0],
                    options={
                        "dropdownParent": "body",
                        "dropdownClass": "jur-selectize-dropdown jur-selectize-bancos",
                        "render": render_selectize_bancos(),
                    },
                    width="100%",
                ),
                ui.input_action_button(
                    "salvar",
                    "Atualizar na carteira" if banco else "Salvar na carteira",
                    icon=icon_svg("floppy-disk", a11y="deco"),
                    class_="btn-dourado-jur",
                ),
                class_="salvar-consulta-linha",
            ),
            ui.p(aviso, class_="text-muted small mb-0"),
            class_="salvar-consulta",
        )

    @render.ui
    def resultado():
        status = tarefa.status()
        if status in ("initial", "running"):
            rodando = status == "running"
            return ui.div(
                ui.div(class_="spinner-border") if rodando else icon_svg("gavel", height="2.4em", a11y="deco"),
                ui.h5(
                    "Consultando DataJud e DJEN..." if rodando else "Consulta ao vivo nas fontes públicas",
                    class_="mt-3",
                ),
                None
                if rodando
                else ui.p(
                    "Digite um número CNJ na lateral (ou escolha um da carteira) e consulte o DataJud e o DJEN agora. "
                    "O resultado aparece aqui e pode ser gravado na carteira.",
                    class_="text-muted",
                ),
                class_="vazio-consulta",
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
        sugerido = banco_sugerido(base(), c)
        eventos = dados.linha_do_tempo_consulta(c)
        return ui.layout_columns(
            ui.card(
                ui.card_header(
                    ui.div(
                        selo_banco(sugerido, tamanho="selo-banco-m") if sugerido else None,
                        ui.tags.strong(c.numero, class_="numero-cnj"),
                        class_="ficha-numero",
                    ),
                    ui.div(
                        ui.span(c.tribunal, class_="selo"),
                        ui.span("na carteira" if banco else "fora da carteira", class_="selo selo-assunto"),
                        class_="selos",
                    ),
                    class_="cabecalho-ficha",
                ),
                _bancos_achados(c),
                _salvar_na_carteira(c),
                ui.layout_columns(
                    _situacao_fonte("DataJud", c.erro_datajud, c.segundos_datajud, len(c.movimentos), "movimentos"),
                    _situacao_fonte("DJEN", c.erro_djen, c.segundos_djen, len(c.comunicacoes), "comunicações"),
                    _campo("Classe", r["classe"], "tag"),
                    _campo("Ajuizamento", r["ajuizamento"], "calendar-days", f"Grau: {r['grau']}"),
                    col_widths=(6, 6, 6, 6),
                    class_="campos-ficha",
                ),
                _campo("Órgão julgador", r["orgao"], "building-columns"),
                ui.div(*[ui.span(a, class_="selo selo-assunto") for a in r["assuntos"]], class_="selos")
                if r["assuntos"]
                else None,
            ),
            ui.card(
                ui.card_header(f"Linha do tempo ({dados.inteiro(len(eventos))} eventos)", class_="cabecalho-cartao"),
                ui.output_data_frame("linha_do_tempo"),
                ui.tags.style(linha_tempo.css_larguras(f"#{session.ns('linha_do_tempo')}")),
                class_="ficha-processo",
            ),
            col_widths=(5, 7),
        )

    @render.data_frame
    def linha_do_tempo():
        c = consulta()
        return linha_tempo.tabela_eventos(dados.linha_do_tempo_consulta(c) if c else [], altura="62vh")
