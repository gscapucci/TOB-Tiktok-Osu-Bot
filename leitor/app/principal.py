"""Abre o app: prepara o núcleo, mostra a janela e conecta nas lives."""

import os
import sys
import threading
import traceback
from datetime import datetime

from PySide6.QtCore import QLibraryInfo, QLocale, Qt, QTranslator
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QMessageBox

from leitor.nucleo import config, eventos, instancia, sessao


def guardar_erros():
    """No .exe sem console não tem onde escrever: os erros vão para registros\\erros.log e aparecem no app."""
    if sys.stdout is None or sys.stderr is None:
        try:
            os.makedirs(config.PASTA_REGISTROS, exist_ok=True)
            arquivo = open(os.path.join(config.PASTA_REGISTROS, "erros.log"), "a", encoding="utf-8", buffering=1)
        except OSError:
            arquivo = open(os.devnull, "w")
        sys.stdout = sys.stdout or arquivo
        sys.stderr = sys.stderr or arquivo

    def avisar(tipo, valor, tb, onde=""):
        print(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] erro{onde}:", file=sys.stderr)
        traceback.print_exception(tipo, valor, tb, file=sys.stderr)
        eventos.log(f"*** Erro{onde}: {tipo.__name__}: {valor}")

    sys.excepthook = lambda t, v, tb: avisar(t, v, tb)
    threading.excepthook = lambda a: avisar(a.exc_type, a.exc_value, a.exc_traceback,
                                            f" na thread {a.thread.name if a.thread else ''}")


def tema_escuro(app: QApplication):
    app.setStyle("Fusion")
    p = QPalette()
    fundo, base, texto = QColor(32, 33, 36), QColor(24, 25, 28), QColor(230, 230, 230)
    for papel, cor in ((QPalette.Window, fundo), (QPalette.WindowText, texto), (QPalette.Base, base),
                       (QPalette.AlternateBase, QColor(38, 39, 43)), (QPalette.Text, texto),
                       (QPalette.Button, QColor(48, 49, 54)), (QPalette.ButtonText, texto),
                       (QPalette.ToolTipBase, base), (QPalette.ToolTipText, texto),
                       (QPalette.Highlight, QColor(64, 132, 214)), (QPalette.HighlightedText, Qt.white),
                       (QPalette.PlaceholderText, QColor(130, 130, 135)), (QPalette.Link, QColor(110, 170, 240))):
        p.setColor(papel, cor)
    p.setColor(QPalette.Disabled, QPalette.Text, QColor(110, 110, 115))
    p.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(110, 110, 115))
    app.setPalette(p)
    app.setStyleSheet("""
        QGroupBox { font-weight: bold; border: 1px solid #44464c; border-radius: 6px; margin-top: 14px; padding-top: 6px; }
        QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
        QLabel[explicacao="true"] { color: #9a9ca3; }
        QListWidget#nav { font-size: 14px; border: none; background: #1b1c1f; }
        QListWidget#nav::item { padding: 10px 14px; }
        QListWidget#nav::item:selected { background: #2f5f99; color: white; }
        QPushButton { padding: 5px 12px; }
        QPushButton[principal="true"] { background: #2f6fb3; color: white; font-weight: bold; }
        QLabel[estado="ok"] { color: #7bd389; }
        QLabel[estado="erro"] { color: #ff8a80; }
        QLabel[estado="neutro"] { color: #c8c8c8; }
    """)


def main():
    guardar_erros()
    app = QApplication(sys.argv)
    app.setApplicationName("Leitor de Chat")
    # os textos do próprio Qt (Sim/Não, Cancelar, "Pressione o atalho"...) em português
    traducao = QTranslator(app)
    if traducao.load(QLocale("pt_BR"), "qtbase", "_", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(traducao)
    tema_escuro(app)
    if instancia.ja_aberto():
        QMessageBox.information(None, "Leitor de Chat", instancia.AVISO)
        return 1

    from leitor.app.ponte import Ponte
    ponte = Ponte()  # antes de preparar: os avisos do config.json já aparecem no app
    sessao.preparar()

    from leitor.app.janela import Janela
    janela = Janela(ponte)
    janela.show()

    teste = any(a.lower() in ("teste", "--teste") for a in sys.argv[1:])
    if teste:
        sessao.conectar(teste=True)
    elif not (config.TIKTOK_USUARIO or config.TWITCH_CANAL):
        from leitor.app.assistente import Assistente
        if Assistente(janela).exec():
            janela.conectar()
    else:
        janela.conectar()
    return app.exec()
