"""Tela Ao vivo: como estão as conexões, o que está acontecendo no chat e os botões do dia a dia."""

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

from leitor.app import tema
from leitor.nucleo import eventos, painel, sessao

CORES = {"chat": tema.TEXTO, "erro": tema.VERMELHO, "info": tema.APAGADO}
# cada pessoa do chat com uma cor, sempre a mesma
CORES_NOMES = ("#FF8FB1", "#7CC4FF", "#8FE3A8", "#FFC96B", "#C7A6FF", "#6FE0DA", "#FFA27A", "#A9C1FF")


class AoVivo(QWidget):
    def __init__(self, ponte, janela):
        super().__init__()
        self.janela = janela
        self.ponte = ponte
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(0, 0, 12, 0)
        caixa.setSpacing(14)

        self.b_conectar = tema.botao("Conectar", "conectar", self.conectar_ou_desconectar, principal=True)
        self.b_teste = tema.botao("Modo de teste", "teste", self.modo_teste,
                                  dica="Sem live: o que você escrever embaixo entra como mensagem do chat, "
                                       "para testar a voz, os comandos, os sons e os pedidos.")
        caixa.addLayout(tema.cabecalho("Ao vivo", "O que está acontecendo na sua live.",
                                       tema.botao_ajuda("Passo a passo de cada live"), self.b_teste, self.b_conectar))

        # --- como está cada coisa: um cartão para cada
        estados = QHBoxLayout()
        estados.setSpacing(10)
        self.rotulos = {}
        for chave, nome, _, _ in painel.conexoes(ponte.estados):
            c = tema.cartao()
            l = QVBoxLayout(c)
            l.setContentsMargins(14, 10, 12, 12)
            l.setSpacing(3)
            n, r = QLabel(nome), QLabel("—")
            n.setObjectName("nome_estado")
            r.setWordWrap(True)
            r.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            r.setTextInteractionFlags(Qt.TextSelectableByMouse)
            l.addWidget(n)
            l.addWidget(r, 1)
            self.rotulos[chave] = (n, nome, r)
            estados.addWidget(c, 1)
        caixa.addLayout(estados)

        # --- o chat, com os botões da voz em cima e o modo de teste embaixo
        c = tema.cartao()
        dentro = QVBoxLayout(c)
        dentro.setContentsMargins(12, 12, 12, 12)
        dentro.setSpacing(10)
        self.b_mudo = tema.botao("Mudo", "mudo", dica="Para de ler o chat (como o !mudo). Clique de novo para voltar.")
        self.b_mudo.setCheckable(True)
        self.b_mudo.toggled.connect(painel.mudar_mudo)
        botoes = QHBoxLayout()
        botoes.setSpacing(8)
        for b in (self.b_mudo,
                  tema.botao("Pular esta fala", "pular", painel.pular_fala,
                             dica="Corta o que a voz está falando agora e vai para a próxima (como o !pular)."),
                  tema.botao("Pular o que falta falar", "limpar", painel.limpar_fala,
                             dica="Limpa a fila de fala (como o !limpar)."),
                  tema.botao("Testar a voz", "voz", painel.testar_voz)):
            botoes.addWidget(b)
        botoes.addStretch(1)
        dentro.addLayout(botoes)

        self.log = QPlainTextEdit()
        self.log.setObjectName("chat")
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(3000)
        self.log.setPlaceholderText("As mensagens do chat aparecem aqui.")
        dentro.addWidget(self.log, 1)

        self.simular = QLineEdit()
        self.simular.setPlaceholderText("Escreva uma mensagem do chat e aperte Enter "
                                        "(Fulano: oi  ·  #presente Rose  ·  #curtidas 150  ·  twitch Fulano: oi  ·  youtube Fulano: oi)")
        self.simular.returnPressed.connect(self.enviar_teste)
        dentro.addWidget(self.simular)
        caixa.addWidget(c, 1)

        for texto, tipo in list(ponte.historico):
            self.escrever(texto, tipo)
        ponte.log.connect(self.escrever)
        ponte.estado.connect(self.mudou_estado)
        ponte.config.connect(self.atualizar)
        for chave, valor in ponte.estados.items():
            self.mudou_estado(chave, valor)
        self.atualizar()
        self.mudou_estado("modo", sessao.modo)

    # --- o que chega do núcleo
    def escrever(self, texto: str, tipo: str):
        texto = texto.strip("\n")
        nome, dois_pontos, mensagem = texto.partition(": ")
        if tipo == "chat" and dois_pontos:
            cor = CORES_NOMES[sum(map(ord, nome)) % len(CORES_NOMES)]
            corpo = (f'<span style="color:{cor}; font-weight:600">{html.escape(nome)}</span>'
                     f'<span style="color:{CORES["chat"]}">&nbsp; {html.escape(mensagem)}</span>')
        else:
            corpo = f'<span style="color:{CORES.get(tipo, CORES["info"])}">{html.escape(texto)}</span>'
        self.log.appendHtml(f'<span style="white-space:pre-wrap">{corpo}</span>')

    def mudou_estado(self, chave, valor):
        if chave == "modo":
            self.b_conectar.setText("Desconectar" if valor else "Conectar")
            tema.icone_do_botao(self.b_conectar, "desconectar" if valor else "conectar", "white")
            self.simular.setVisible(valor == "teste")
            self.b_teste.setEnabled(valor != "teste")
            self.simular.setEnabled(valor == "teste")
            self.simular.setFocus() if valor == "teste" else None
        elif chave == "mudo":
            self.b_mudo.blockSignals(True)
            self.b_mudo.setChecked(bool(valor))
            self.b_mudo.blockSignals(False)
        self.atualizar()

    def atualizar(self):
        for chave, _, texto, cor in painel.conexoes(self.ponte.estados):
            n, nome, r = self.rotulos[chave]
            n.setText(f'<span style="color:{tema.COR_ESTADO[cor]}">●</span>&nbsp; {nome}')
            r.setText(texto[:1].upper() + texto[1:] if not texto.startswith("osu!") else texto)

    # --- botões
    def conectar_ou_desconectar(self):
        if sessao.modo:
            sessao.desconectar()
            eventos.log("[desconectado]")
        else:
            self.janela.conectar()

    def modo_teste(self):
        sessao.conectar(teste=True)

    def enviar_teste(self):
        texto = self.simular.text()
        self.simular.clear()
        if texto.strip():
            sessao.simular(texto)
