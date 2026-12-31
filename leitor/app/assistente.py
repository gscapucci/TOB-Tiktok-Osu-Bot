"""Primeira vez que o app abre: pergunta as lives e o jogo."""

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QLineEdit, QMessageBox,
                               QVBoxLayout)

from leitor import jogos
from leitor.app import tema
from leitor.app.campos import Lista, explicacao
from leitor.nucleo import chat, config


class Assistente(QDialog):
    def __init__(self, pai=None):
        super().__init__(pai)
        self.setWindowTitle("Bem-vindo ao Leitor de Chat")
        self.setMinimumWidth(480)
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(24, 20, 24, 20)
        caixa.setSpacing(9)
        titulo = QLabel("Vamos começar")
        titulo.setObjectName("titulo")
        caixa.addWidget(titulo)
        caixa.addWidget(explicacao("O programa lê o chat da sua live em voz alta. Preencha onde você faz live "
                                   "(um ou mais). Tudo isso dá para mudar depois em Configurações."))

        caixa.addWidget(QLabel("<b>Seu usuário do TikTok</b>"))
        self.tiktok = QLineEdit(config.TIKTOK_USUARIO)
        self.tiktok.setPlaceholderText("sem o @ (deixe vazio se não usa)")
        caixa.addWidget(self.tiktok)

        caixa.addWidget(QLabel("<b>Seu canal da Twitch</b>"))
        self.twitch = QLineEdit(config.TWITCH_CANAL)
        self.twitch.setPlaceholderText("o que vem depois de twitch.tv/ (deixe vazio se não usa)")
        caixa.addWidget(self.twitch)

        caixa.addWidget(QLabel("<b>Seu canal do YouTube</b>"))
        self.youtube = QLineEdit(config.YOUTUBE_CANAL)
        self.youtube.setPlaceholderText("o @ do canal, ou o link dele (deixe vazio se não usa)")
        caixa.addWidget(self.youtube)

        caixa.addWidget(QLabel("<b>Jogo</b>"))
        self.jogo = Lista()
        self.jogo.addItem("Nenhum (qualquer jogo)", jogos.NENHUM)
        for id_jogo, nome in jogos.disponiveis().items():
            self.jogo.addItem(nome, id_jogo)
        self.jogo.setCurrentIndex(max(self.jogo.findData(config.JOGO), 0))
        caixa.addWidget(self.jogo)
        caixa.addWidget(explicacao("Com qualquer jogo, o chat faz pedidos com o !pedir e você atende com o "
                                   "!proximo. Os jogos da lista têm comandos e avisos próprios."))

        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.button(QDialogButtonBox.Ok).setText("Conectar")
        botoes.button(QDialogButtonBox.Ok).setProperty("principal", True)
        tema.barra_escura(self)
        botoes.button(QDialogButtonBox.Cancel).setText("Depois")
        botoes.accepted.connect(self.aceitar)
        botoes.rejected.connect(self.reject)
        caixa.addWidget(botoes)

    def aceitar(self):
        tiktok, twitch, youtube = (c.text().strip() for c in (self.tiktok, self.twitch, self.youtube))
        if not tiktok and not twitch and not youtube:
            QMessageBox.information(self, "Falta a live", "Preencha pelo menos um: TikTok, Twitch ou YouTube.")
            return
        if youtube and not chat.canal_do_youtube(youtube):
            QMessageBox.information(self, "Canal do YouTube", "Esse é o link de um vídeo. Coloque o do seu canal, "
                                                              "como youtube.com/@fulano.")
            return
        config.mudar_config({"tiktok_usuario": tiktok, "twitch_canal": twitch, "youtube_canal": youtube,
                             "jogo": self.jogo.currentData()})
        self.accept()
