"""Leva os eventos do núcleo (que chegam de várias threads) para a janela, como sinais do Qt.

Um sinal emitido de outra thread chega na thread da janela (conexão enfileirada), então as telas podem
mexer nos widgets direto nos slots.
"""

from collections import deque

from PySide6.QtCore import QObject, Signal

from leitor.nucleo import eventos


class Ponte(QObject):
    log = Signal(str, str)        # texto, tipo ("chat", "erro" ou "info")
    config = Signal()             # as configurações mudaram
    pedidos = Signal()            # a fila de pedidos mudou
    estado = Signal(str, object)  # chave ("tiktok", "twitch", "youtube", "modo", "mudo", "jogo"), valor

    def __init__(self):
        super().__init__()
        # o que chegou antes de a janela abrir (avisos do config.json, por exemplo)
        self.historico = deque(maxlen=500)
        self.estados = {}
        eventos.ouvir("log", self._log)
        eventos.ouvir("config", self.config.emit)
        eventos.ouvir("pedidos", self.pedidos.emit)
        eventos.ouvir("estado", self._estado)

    def _log(self, texto, tipo):
        self.historico.append((texto, tipo))
        self.log.emit(texto, tipo)

    def _estado(self, chave, valor):
        self.estados[chave] = valor
        self.estado.emit(chave, valor)
