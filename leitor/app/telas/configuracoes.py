"""Tela Configurações: contas, jogo, voz, leitura do chat, comandos e moderação."""

from PySide6.QtWidgets import (QGroupBox, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from leitor import jogos
from leitor.app.campos import Formulario, FormularioJogo, Lista, explicacao, linha
from leitor.nucleo import config, esquema, painel


class Configuracoes(QWidget):
    def __init__(self, ponte, janela):
        super().__init__()
        self.janela = janela
        fora = QVBoxLayout(self)
        fora.setContentsMargins(0, 0, 0, 0)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        fora.addWidget(rolagem)
        dentro = QWidget()
        caixa = QVBoxLayout(dentro)
        rolagem.setWidget(dentro)
        self.forms = []

        def secao(titulo, nome_secao, extra=None):
            grupo = QGroupBox(titulo)
            g = QVBoxLayout(grupo)
            form = Formulario([c for c in esquema.CAMPOS if c.secao == nome_secao])
            self.forms.append(form)
            g.addWidget(form)
            if extra:
                g.addLayout(extra)
            caixa.addWidget(grupo)
            return g

        b_conectar = QPushButton("Conectar de novo")
        b_conectar.setToolTip("Depois de trocar o usuário ou o canal: desconecta e conecta nas lives de novo.")
        b_conectar.clicked.connect(self.janela.conectar)
        secao("Suas lives", esquema.LIVE, linha(b_conectar))

        # --- jogo
        grupo = QGroupBox("Jogo")
        g = QVBoxLayout(grupo)
        g.addWidget(QLabel("<b>Qual jogo</b>"))
        self.jogo = Lista()
        self.jogo.addItem("Nenhum (qualquer jogo)", jogos.NENHUM)
        for id_jogo, nome in jogos.disponiveis().items():
            self.jogo.addItem(nome, id_jogo)
        self.jogo.activated.connect(lambda i: config.mudar_config({"jogo": self.jogo.itemData(i)}))
        self.jogo.setMaximumWidth(320)
        g.addWidget(self.jogo)
        g.addWidget(explicacao("Com qualquer jogo, o !pedir aceita qualquer texto e o !proximo fala o que a pessoa "
                               "pediu. Os jogos da lista têm suporte especial (no osu!: !np, !pp, !rank, avisos e "
                               "os pedidos de mapa indo para o seu chat do osu!)."))
        self.opcoes_jogo = QVBoxLayout()
        g.addLayout(self.opcoes_jogo)
        self.form_jogo = None
        caixa.addWidget(grupo)

        b_voz = QPushButton("Testar a voz")
        b_voz.clicked.connect(painel.testar_voz)
        secao("Voz", esquema.VOZ, linha(b_voz))
        secao("Leitura do chat", esquema.LEITURA)
        secao("Comandos e moderação", esquema.MODERACAO)
        caixa.addStretch(1)

        ponte.config.connect(self.atualizar)
        self.atualizar()

    def atualizar(self):
        for form in self.forms:
            form.atualizar()
        i = self.jogo.findData(config.JOGO)
        self.jogo.setCurrentIndex(max(i, 0))
        modulo = jogos.ativo()
        if (self.form_jogo and self.form_jogo.modulo) is not modulo:
            if self.form_jogo is not None:
                self.form_jogo.deleteLater()
                self.form_jogo = None
            if modulo is not None and modulo.opcoes:
                self.form_jogo = FormularioJogo(modulo)
                self.opcoes_jogo.addWidget(self.form_jogo)
        elif self.form_jogo is not None:
            self.form_jogo.atualizar()
