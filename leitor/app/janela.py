"""A janela principal: menu do lado esquerdo e as telas."""

import os

from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QMainWindow, QStackedWidget, QVBoxLayout,
                               QWidget)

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
        self.resize(1000, 700)

        centro = QWidget()
        caixa = QHBoxLayout(centro)
        caixa.setContentsMargins(0, 0, 0, 0)
        caixa.setSpacing(0)
        self.setCentralWidget(centro)

        lado = QWidget()
        lado.setFixedWidth(190)
        lado.setStyleSheet("background: #1b1c1f")
        l = QVBoxLayout(lado)
        l.setContentsMargins(0, 12, 0, 8)
        titulo = QLabel("Leitor de Chat")
        titulo.setStyleSheet("font-size: 17px; font-weight: bold; padding: 4px 14px 12px 14px")
        l.addWidget(titulo)
        self.menu = QListWidget()
        self.menu.setObjectName("nav")
        self.menu.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        l.addWidget(self.menu, 1)
        pasta = QLabel('<a href="pasta">Abrir a pasta do programa</a>')
        pasta.setStyleSheet("padding: 6px 14px")
        pasta.linkActivated.connect(lambda _: QDesktopServices.openUrl(QUrl.fromLocalFile(config.PASTA)))
        l.addWidget(pasta)
        caixa.addWidget(lado)

        self.telas = QStackedWidget()
        caixa.addWidget(self.telas, 1)

        self.ao_vivo = AoVivo(ponte, self)
        self.pedidos = Pedidos(ponte)
        self.configuracoes = Configuracoes(ponte, self)
        for nome, tela in (("Ao vivo", self.ao_vivo), ("Pedidos", self.pedidos), ("Sons e presentes", Sons(ponte)),
                           ("Comandos e atalhos", Comandos(ponte)), ("Configurações", self.configuracoes)):
            self.menu.addItem(nome)
            embrulho = QWidget()
            e = QVBoxLayout(embrulho)
            e.setContentsMargins(12, 12, 12, 12)
            e.addWidget(tela)
            self.telas.addWidget(embrulho)
        self.menu.currentRowChanged.connect(self.telas.setCurrentIndex)
        self.menu.setCurrentRow(0)

        self.barra = QLabel()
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

    def conectar(self):
        motivo = sessao.conectar()
        if motivo:
            eventos.log(f"*** {motivo}")
            self.mostrar_tela(self.configuracoes)

    def mudou_estado(self, chave, valor):
        if chave in ("tiktok", "twitch", "modo", "mudo"):
            self.atualizar_barra()

    def atualizar_barra(self):
        from leitor.nucleo import fala, pedidos
        e = self.ponte.estados
        partes = []
        if sessao.modo == "teste":
            partes.append("modo de teste")
        else:
            if config.TIKTOK_USUARIO:
                partes.append(f"TikTok: {e.get('tiktok', 'desligado')}")
            if config.TWITCH_CANAL:
                partes.append(f"Twitch: {e.get('twitch', 'desligado')}")
        if fala.pausado:
            partes.append("MUDO")
        partes.append(f"{len(pedidos.pedidos)} na fila de pedidos")
        self.barra.setText("   ·   ".join(partes))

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

