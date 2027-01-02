"""A janela principal: menu do lado esquerdo e as telas."""

import os

from PySide6.QtCore import QSettings, QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QStackedWidget, QVBoxLayout,
                               QWidget)

from leitor.app import tema
from leitor.app.atualizar import BotaoAtualizar
from leitor.app.telas.ajuda import Ajuda
from leitor.app.telas.ao_vivo import AoVivo
from leitor.app.telas.comandos import Comandos
from leitor.app.telas.configuracoes import Configuracoes
from leitor.app.telas.pedidos import Pedidos
from leitor.app.telas.sons import Sons
from leitor.nucleo import config, eventos, sessao


class Janela(QMainWindow):
    def __init__(self, ponte):
        super().__init__()
        self.ponte = ponte
        self.setWindowTitle("Leitor de Chat")
        self.setMinimumSize(900, 560)
        self.resize(1100, 760)

        centro = QWidget()
        centro.setObjectName("pagina")
        caixa = QHBoxLayout(centro)
        caixa.setContentsMargins(0, 0, 0, 0)
        caixa.setSpacing(0)
        self.setCentralWidget(centro)

        lado = QWidget()
        lado.setObjectName("lado")
        lado.setAttribute(Qt.WA_StyledBackground)
        lado.setFixedWidth(216)
        l = QVBoxLayout(lado)
        l.setContentsMargins(0, 18, 0, 10)
        l.setSpacing(14)
        topo = QHBoxLayout()
        topo.setContentsMargins(20, 0, 10, 0)
        topo.setSpacing(10)
        desenho = QLabel()
        desenho.setPixmap(tema.icone_do_app().pixmap(QSize(30, 30), self.devicePixelRatioF()))
        marca = QLabel("Leitor de Chat")
        marca.setObjectName("marca")
        topo.addWidget(desenho)
        topo.addWidget(marca, 1)
        l.addLayout(topo)
        self.menu = QListWidget()
        self.menu.setObjectName("nav")
        self.menu.setIconSize(QSize(17, 17))
        self.menu.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        l.addWidget(self.menu, 1)
        pasta = tema.botao("Abrir a pasta do programa", "pasta", discreto=True,
                           ao_clicar=lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(config.PASTA)))
        self.atualizar = BotaoAtualizar()
        embaixo = QVBoxLayout()
        embaixo.setSpacing(4)
        embaixo.addWidget(self.atualizar, 0, Qt.AlignHCenter)
        embaixo.addWidget(pasta, 0, Qt.AlignHCenter)
        l.addLayout(embaixo)
        caixa.addWidget(lado)

        self.telas = QStackedWidget()
        caixa.addWidget(self.telas, 1)

        self.ao_vivo = AoVivo(ponte, self)
        self.pedidos = Pedidos(ponte)
        self.configuracoes = Configuracoes(ponte, self)
        self.ajuda = Ajuda()
        for nome, desenho, tela in (("Ao vivo", "ao_vivo", self.ao_vivo), ("Pedidos", "pedidos", self.pedidos),
                                    ("Sons e presentes", "sons", Sons(ponte)),
                                    ("Comandos e atalhos", "comandos", Comandos(ponte)),
                                    ("Configurações", "configuracoes", self.configuracoes),
                                    ("Ajuda", "ajuda", self.ajuda)):
            self.menu.addItem(QListWidgetItem(tema.icone(desenho, tema.APAGADO, tema.ROSA_CLARO), "  " + nome))
            embrulho = QWidget()
            e = QVBoxLayout(embrulho)
            e.setContentsMargins(26, 22, 14, 14)
            e.addWidget(tela)
            self.telas.addWidget(embrulho)
        self.menu.currentRowChanged.connect(self.telas.setCurrentIndex)
        self.menu.setCurrentRow(0)
        tema.barra_escura(self)

        self.barra = QLabel()
        self.barra.setMinimumWidth(1)  # com três lives o texto é comprido: ele corta, em vez de alargar a janela
        self.statusBar().addWidget(self.barra, 1)
        ponte.estado.connect(self.mudou_estado)
        ponte.pedidos.connect(self.atualizar_barra)
        self.atualizar_barra()

        geometria = QSettings("LeitorDeChat", "app").value("geometria")
        if geometria is not None:
            self.restoreGeometry(geometria)

    def mostrar_tela(self, tela):
        for i in range(self.telas.count()):
            if self.telas.widget(i).layout().itemAt(0).widget() is tela:
                self.menu.setCurrentRow(i)

    def mostrar_ajuda(self, assunto):
        """O botão Ajuda de cada tela: abre o guia na parte que fala dela."""
        self.mostrar_tela(self.ajuda)
        self.ajuda.abrir(assunto)

    def conectar(self):
        motivo = sessao.conectar()
        if motivo:
            eventos.log(f"*** {motivo}")
            self.mostrar_tela(self.configuracoes)

    def mudou_estado(self, chave, valor):
        if chave in ("tiktok", "twitch", "youtube", "modo", "mudo"):
            self.atualizar_barra()

    def atualizar_barra(self):
        from leitor.nucleo import fala, pedidos
        e = self.ponte.estados
        partes = []
        if sessao.modo == "teste":
            partes.append("modo de teste")
        else:
            for chave, nome, usa in (("tiktok", "TikTok", config.TIKTOK_USUARIO), ("twitch", "Twitch", config.TWITCH_CANAL),
                                     ("youtube", "YouTube", config.YOUTUBE_CANAL)):
                if usa:
                    partes.append(f"{nome}: {e.get(chave, 'desligado')}")
        if fala.pausado:
            partes.append("MUDO")
        partes.append(f"{len(pedidos.pedidos)} na fila de pedidos")
        self.barra.setText("   ·   ".join(partes))
        self.barra.setToolTip("\n".join(partes))

    def closeEvent(self, evento):
        QSettings("LeitorDeChat", "app").setValue("geometria", self.saveGeometry())
        self.setEnabled(False)
        self.barra.setText("Fechando: salvando a planilha e saindo das lives...")
        self.repaint()
        aviso = sessao.encerrar()
        if aviso and not os.path.isfile(aviso):
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Planilha", aviso)
        for janela in (self.pedidos.janela_fila,):
            if janela is not None:
                janela.close()
        evento.accept()

