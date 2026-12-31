"""Tela Ao vivo: como estão as conexões, o que está acontecendo no chat e os botões do dia a dia."""

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                               QPushButton, QVBoxLayout, QWidget)

from leitor.nucleo import eventos, painel, sessao

CORES = {"chat": "#e6e6e6", "erro": "#ff8a80", "info": "#8fb8e8"}


class AoVivo(QWidget):
    def __init__(self, ponte, janela):
        super().__init__()
        self.janela = janela
        self.ponte = ponte
        caixa = QVBoxLayout(self)

        # --- como está cada coisa
        grupo = QGroupBox("Conexões")
        grade = QGridLayout(grupo)
        self.rotulos = {}
        for i, (chave, nome, _, _) in enumerate(painel.conexoes(ponte.estados)):
            grade.addWidget(QLabel(f"<b>{nome}</b>"), i, 0)
            r = QLabel("—")
            r.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.rotulos[chave] = r
            grade.addWidget(r, i, 1)
        grade.setColumnStretch(1, 1)
        caixa.addWidget(grupo)

        # --- botões
        botoes = QHBoxLayout()
        self.b_conectar = QPushButton("Conectar")
        self.b_conectar.setProperty("principal", True)
        self.b_conectar.clicked.connect(self.conectar_ou_desconectar)
        self.b_teste = QPushButton("Modo de teste")
        self.b_teste.setToolTip("Sem live: o que você escrever embaixo entra como mensagem do chat, "
                                "para testar a voz, os comandos, os sons e os pedidos.")
        self.b_teste.clicked.connect(self.modo_teste)
        self.b_mudo = QPushButton("Mudo")
        self.b_mudo.setCheckable(True)
        self.b_mudo.setToolTip("Para de ler o chat (como o !mudo). Clique de novo para voltar.")
        self.b_mudo.toggled.connect(painel.mudar_mudo)
        b_pular = QPushButton("Pular esta fala")
        b_pular.setToolTip("Corta o que a voz está falando agora e vai para a próxima (como o !pular).")
        b_pular.clicked.connect(painel.pular_fala)
        b_limpar = QPushButton("Pular o que falta falar")
        b_limpar.setToolTip("Limpa a fila de fala (como o !limpar).")
        b_limpar.clicked.connect(painel.limpar_fala)
        b_voz = QPushButton("Testar a voz")
        b_voz.clicked.connect(painel.testar_voz)
        for b in (self.b_conectar, self.b_teste, self.b_mudo, b_pular, b_limpar, b_voz):
            botoes.addWidget(b)
        botoes.addStretch(1)
        caixa.addLayout(botoes)

        # --- o que está acontecendo
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(3000)
        self.log.setStyleSheet("font-family: Consolas, 'Cascadia Mono', monospace; font-size: 13px;")
        caixa.addWidget(self.log, 1)

        self.simular = QLineEdit()
        self.simular.setPlaceholderText("Modo de teste: escreva uma mensagem do chat e aperte Enter "
                                        "(Fulano: oi  ·  #presente Rose  ·  #curtidas 150  ·  twitch Fulano: oi)")
        self.simular.returnPressed.connect(self.enviar_teste)
        caixa.addWidget(self.simular)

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
        cor = CORES.get(tipo, CORES["info"])
        self.log.appendHtml(f'<span style="color:{cor}; white-space:pre-wrap">{html.escape(texto)}</span>')

    def mudou_estado(self, chave, valor):
        if chave == "modo":
            self.b_conectar.setText("Desconectar" if valor else "Conectar")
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
            r = self.rotulos[chave]
            r.setText(texto)
            r.setProperty("estado", cor)
            r.style().unpolish(r)
            r.style().polish(r)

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
