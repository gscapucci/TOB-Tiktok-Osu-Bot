"""Monta os campos das configurações a partir do esquema (nucleo/esquema.py e as opções dos jogos).

Cada campo grava sozinho quando a pessoa termina de mexer (sem botão Salvar), e se atualiza quando a opção
muda por outro caminho (um comando no chat, por exemplo), a não ser que a pessoa esteja mexendo nele.
"""

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QSpinBox, QVBoxLayout, QWidget)

from leitor.nucleo import config


def explicacao(texto: str) -> QLabel:
    rotulo = QLabel(texto)
    rotulo.setWordWrap(True)
    rotulo.setProperty("explicacao", True)
    rotulo.setOpenExternalLinks(True)
    return rotulo


class Lista(QComboBox):
    """A rodinha do mouse rola a tela em vez de trocar a escolha (cada campo grava sozinho)."""

    def wheelEvent(self, e):
        e.ignore()  # vai para a tela, que rola


class Numero(QSpinBox):
    """A rodinha do mouse rola a tela em vez de mudar o número."""

    def wheelEvent(self, e):
        e.ignore()


class TextoDeLinhas(QPlainTextEdit):
    """Uma por linha (listas). Avisa quando a pessoa sai do campo."""
    terminou = Signal()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.terminou.emit()


class Campo(QWidget):
    """Um campo: rótulo em cima, o controle e a explicação embaixo."""

    def __init__(self, chave, rotulo, texto_explicacao, padrao, ler, gravar, escolhas=(), secreta=False,
                 limites=None):
        super().__init__()
        self.chave, self.ler, self.gravar, self.secreta = chave, ler, gravar, secreta
        self.escolhas = escolhas
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(0, 4, 0, 6)
        caixa.setSpacing(3)
        self.tipo = type(padrao)
        if self.tipo is bool:
            self.controle = QCheckBox(rotulo)
            self.controle.toggled.connect(lambda v: self.gravar(self.chave, v))
            caixa.addWidget(self.controle)
        else:
            titulo = QLabel(rotulo)
            titulo.setStyleSheet("font-weight: bold")
            caixa.addWidget(titulo)
            if escolhas:
                self.controle = Lista()
                for valor, nome in escolhas:
                    self.controle.addItem(nome, valor)
                self.controle.activated.connect(lambda i: self.gravar(self.chave, self.controle.itemData(i)))
            elif self.tipo is int:
                self.controle = Numero()
                minimo, maximo = limites or (0, None)
                self.controle.setRange(-1_000_000 if minimo is None else minimo,
                                       1_000_000 if maximo is None else maximo)
                self.controle.setMaximumWidth(140)
                # as setinhas gravam depois de um tempinho parado (não a cada clique)
                self._espera = QTimer(self, singleShot=True, interval=700)
                self._espera.timeout.connect(self._gravar_numero)
                self.controle.valueChanged.connect(lambda _: self._espera.start())
                self.controle.editingFinished.connect(self._gravar_numero)
            elif self.tipo is list:
                self.controle = TextoDeLinhas()
                self.controle.setFixedHeight(90)
                self.controle.setPlaceholderText("Uma por linha")
                self.controle.terminou.connect(self._gravar_lista)
            else:
                self.controle = QLineEdit()
                if secreta:
                    self.controle.setEchoMode(QLineEdit.Password)
                self.controle.editingFinished.connect(self._gravar_texto)
            caixa.addWidget(self.controle)
        if texto_explicacao:
            caixa.addWidget(explicacao(texto_explicacao))
        self.atualizar()

    def _gravar_numero(self):
        self._espera.stop()
        if self.controle.value() != self.ler(self.chave):
            self.gravar(self.chave, self.controle.value())

    def _gravar_lista(self):
        valor = [linha.strip() for linha in self.controle.toPlainText().splitlines() if linha.strip()]
        if valor != self.ler(self.chave):
            self.gravar(self.chave, valor)

    def _gravar_texto(self):
        valor = self.controle.text().strip()
        if self.secreta:
            if valor:  # em branco = continua a chave salva
                self.gravar(self.chave, valor)
                self.controle.clear()
        elif valor != self.ler(self.chave):
            self.gravar(self.chave, valor)

    def atualizar(self):
        """Mostra o valor salvo (menos no campo em que a pessoa está escrevendo)."""
        if self.controle.hasFocus() and self.tipo is not bool:
            return
        valor = self.ler(self.chave)
        self.controle.blockSignals(True)
        if self.tipo is bool:
            self.controle.setChecked(bool(valor))
        elif self.escolhas:
            i = self.controle.findData(valor)
            if i < 0:  # uma voz escrita à mão no config.json que não está na lista
                self.controle.addItem(str(valor), valor)
                i = self.controle.count() - 1
            self.controle.setCurrentIndex(i)
        elif self.tipo is int:
            self.controle.setValue(valor)
        elif self.tipo is list:
            self.controle.setPlainText("\n".join(valor))
        elif self.secreta:
            self.controle.setPlaceholderText("Salva. Escreva aqui só para trocar." if str(valor).strip()
                                             else "Cole aqui")
        else:
            self.controle.setText(str(valor))
        self.controle.blockSignals(False)


def ler_opcao(chave):
    return vars(config)[config.OPCOES[chave]]


def gravar_opcao(chave, valor):
    config.mudar_config({chave: valor})


class Formulario(QWidget):
    """Os campos do esquema de uma seção (ou de uma lista de chaves)."""

    def __init__(self, campos):
        super().__init__()
        self.caixa = QVBoxLayout(self)
        self.caixa.setContentsMargins(0, 0, 0, 0)
        self.campos = []
        for c in campos:
            padrao = ler_opcao(c.chave)
            w = Campo(c.chave, c.rotulo, c.explicacao, padrao, ler_opcao, gravar_opcao, c.escolhas, c.secreta,
                      config.LIMITES.get(config.OPCOES[c.chave]))
            w.condicao = c.mostrar_se
            self.campos.append(w)
            self.caixa.addWidget(w)
        self.atualizar()

    def atualizar(self):
        for w in self.campos:
            if w.condicao:
                opcao, valores = w.condicao
                w.setVisible(ler_opcao(opcao) in valores)
            w.atualizar()


class FormularioJogo(QWidget):
    """As opções do módulo de um jogo (gravadas em "jogos" no config.json)."""

    def __init__(self, modulo):
        super().__init__()
        self.modulo = modulo
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(0, 0, 0, 0)
        self.campos = []
        for o in modulo.opcoes:
            w = Campo(o.chave, o.rotulo, o.explicacao, o.padrao, modulo.opcao,
                      lambda chave, valor: modulo.mudar({chave: valor}), secreta=o.secreta)
            self.campos.append(w)
            caixa.addWidget(w)

    def atualizar(self):
        for w in self.campos:
            w.atualizar()


def linha(*widgets, esticar=True) -> QHBoxLayout:
    caixa = QHBoxLayout()
    for w in widgets:
        caixa.addWidget(w)
    if esticar:
        caixa.addStretch(1)
    return caixa

