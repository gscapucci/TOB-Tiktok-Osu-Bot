"""Abre o app: prepara o núcleo, mostra a janela e conecta nas lives."""

import os
import sys
import threading
import traceback
from datetime import datetime

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtWidgets import QApplication, QMessageBox

from leitor.app import tema
from leitor.nucleo import atualizacao, config, eventos, instancia, sessao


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


def main():
    guardar_erros()
    app = QApplication(sys.argv)
    app.setApplicationName("Leitor de Chat")
    # os textos do próprio Qt (Sim/Não, Cancelar, "Pressione o atalho"...) em português
    traducao = QTranslator(app)
    if traducao.load(QLocale("pt_BR"), "qtbase", "_", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(traducao)
    tema.aplicar(app)
    if instancia.ja_aberto():
        QMessageBox.information(None, "Leitor de Chat", instancia.AVISO)
        return 1

    from leitor.app.ponte import Ponte
    ponte = Ponte()  # antes de preparar: os avisos do config.json já aparecem no app
    sessao.preparar()

    from leitor.app.janela import Janela
    janela = Janela(ponte)
    janela.show()
    threading.Thread(target=atualizacao.limpar, daemon=True, name="limpar atualização").start()
    janela.atualizar.procurar()

    teste = any(a.lower() in ("teste", "--teste") for a in sys.argv[1:])
    if teste:
        sessao.conectar(teste=True)
    elif not (config.TIKTOK_USUARIO or config.TWITCH_CANAL or config.YOUTUBE_CANAL):
        from leitor.app.assistente import Assistente
        if Assistente(janela).exec():
            janela.conectar()
    else:
        janela.conectar()
    codigo = app.exec()
    janela.atualizar.ao_fechar()  # por último: depois de trocar o .exe, não dá para carregar mais nada dele
    return codigo
