# Tema do portfólio: mesmas cores do vitrine_r (core/tema.R, AdminLTE "skin-blue").
# Barra superior azul, fundo cinza bem claro. Para mudar a cara do app, troque as cores aqui.
#
# A cor da barra superior fica no app.py (navbar_options); se trocar o primary aqui, troque lá também.

from shiny import ui

tema = ui.Theme(preset="cosmo").add_defaults(
    # Cores de status: botões, cards, badges e o item selecionado do menu
    primary="#2a6496",  # azul escuro (barra superior, botões, item ativo)
    secondary="#6c757d",
    info="#00c0ef",
    success="#00a65a",
    warning="#f39c12",
    danger="#dd4b39",
    light="#f9fafc",
    dark="#222d32",
    # Fundo da área de conteúdo: cinza bem claro
    body_bg="#ecf0f5",
    # Barra superior: itens mais largos e separados
    navbar_nav_link_padding_x="0.9rem",  # largura de cada item (padrão do Bootstrap: 0.5rem)
    navbar_brand_margin_end="1.5rem",  # espaço entre "Portfólio" e o primeiro item
)
