"""O visual do app: cores, folha de estilo, ícones e os widgets desenhados (chave liga/desliga, setinhas)."""

import sys

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPalette, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QTableWidget, QVBoxLayout, QWidget)

ROSA, ROSA_CLARO = "#E0457B", "#EC5F90"
LADO, FUNDO, CARTAO, CAMPO = "#14161C", "#191C24", "#222632", "#181B23"
BORDA, REALCE = "#313747", "#2C3242"
TEXTO, APAGADO = "#E9EBF1", "#9AA1B2"
VERDE, VERMELHO = "#5BD18B", "#FF7D7D"
COR_ESTADO = {"ok": VERDE, "erro": VERMELHO, "neutro": "#7C8398"}

QSS = f"""
* {{ font-family: 'Segoe UI'; font-size: 13px; }}
QMainWindow, QDialog, QMessageBox, QWidget#pagina {{ background: {FUNDO}; }}
QScrollArea, QStackedWidget {{ background: transparent; border: none; }}
QWidget#dentro {{ background: transparent; }}
QToolTip {{ background: {REALCE}; color: {TEXTO}; border: 1px solid {BORDA}; padding: 6px; }}

QWidget#lado {{ background: {LADO}; }}
QLabel#marca {{ font-size: 16px; font-weight: 600; }}
QListWidget#nav {{ background: transparent; border: none; outline: 0; font-size: 14px; }}
QListWidget#nav::item {{ color: {APAGADO}; padding: 10px 12px; margin: 2px 10px; border-radius: 8px; }}
QListWidget#nav::item:hover {{ background: #1D212B; color: {TEXTO}; }}
QListWidget#nav::item:selected {{ background: #3A2333; color: white; }}
QListWidget#topicos {{ background: transparent; border: none; outline: 0; }}
QListWidget#topicos::item {{ color: {APAGADO}; padding: 8px 10px; margin: 1px 0; border-radius: 8px; }}
QListWidget#topicos::item:hover {{ background: {CARTAO}; color: {TEXTO}; }}
QListWidget#topicos::item:selected {{ background: #3A2333; color: white; }}
QTextBrowser#guia {{ background: {CARTAO}; border: 1px solid {BORDA}; border-radius: 12px; padding: 10px 14px;
                     selection-background-color: {ROSA}; selection-color: white; }}
QStatusBar {{ background: {LADO}; color: {APAGADO}; }}
QStatusBar QLabel {{ color: {APAGADO}; padding: 3px 8px; }}
QStatusBar::item {{ border: none; }}

QLabel#titulo {{ font-size: 23px; font-weight: 600; }}
QLabel#subtitulo, QLabel[explicacao="true"] {{ color: {APAGADO}; }}
QLabel#nome_estado {{ color: {APAGADO}; font-size: 12px; }}
QLabel[estado="erro"] {{ color: {VERMELHO}; }}
QLabel#etiqueta {{ background: {REALCE}; border-radius: 10px; padding: 3px 10px; }}
QLabel[secao="true"] {{ font-size: 14px; font-weight: 600; color: {ROSA_CLARO}; }}

QFrame#cartao, QGroupBox {{ background: {CARTAO}; border: 1px solid {BORDA}; border-radius: 12px; }}
QGroupBox {{ margin: 0; padding: 44px 8px 8px 8px; font-size: 15px; font-weight: 600; }}
QGroupBox::title {{ subcontrol-origin: border; subcontrol-position: top left; left: 18px; top: 15px; }}

QPushButton {{ background: {REALCE}; color: {TEXTO}; border: 1px solid {BORDA}; border-radius: 8px;
               padding: 7px 14px; }}
QPushButton:hover {{ background: #363D50; }}
QPushButton:pressed {{ background: #262B38; }}
QPushButton:focus {{ border-color: {ROSA}; }}
QPushButton:disabled {{ color: #636A7C; background: #20242E; border-color: #2A2F3C; }}
QPushButton[principal="true"] {{ background: {ROSA}; border-color: {ROSA}; color: white; font-weight: 600; }}
QPushButton[principal="true"]:hover {{ background: {ROSA_CLARO}; }}
QPushButton[principal="true"]:disabled {{ background: #4A2A3A; border-color: #4A2A3A; color: #A08492; }}
QPushButton:checked {{ background: #5A2530; border-color: {VERMELHO}; color: white; }}
QPushButton[discreto="true"] {{ background: transparent; border-color: transparent; color: {APAGADO}; }}
QPushButton[discreto="true"]:hover {{ background: {REALCE}; color: {TEXTO}; }}

QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QKeySequenceEdit QLineEdit {{
    background: {CAMPO}; color: {TEXTO}; border: 1px solid {BORDA}; border-radius: 8px; padding: 6px 10px;
    selection-background-color: {ROSA}; selection-color: white; }}
QLineEdit:hover, QPlainTextEdit:hover, QComboBox:hover, QSpinBox:hover {{ border-color: #444C61; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {ROSA}; }}
QLineEdit:disabled {{ color: #636A7C; background: #1C1F28; }}
QComboBox QLineEdit {{ border: none; padding: 0; background: transparent; }}
QComboBox {{ padding-right: 26px; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow, QSpinBox::up-arrow, QSpinBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{ background: {REALCE}; color: {TEXTO}; border: 1px solid {BORDA}; outline: 0;
                               selection-background-color: {ROSA}; selection-color: white; padding: 4px; }}
QSpinBox {{ padding-right: 24px; }}
QSpinBox::up-button, QSpinBox::down-button {{ border: none; background: transparent; width: 24px; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {REALCE}; }}

QPlainTextEdit#chat {{ border: none; background: transparent; font-size: 14px; padding: 4px; }}

QTableWidget {{ background: transparent; border: none; outline: 0; gridline-color: transparent; }}
QTableWidget::item {{ border-bottom: 1px solid #2A2F3D; padding: 0 8px; }}
QTableWidget::item:selected {{ background: #3A2333; color: white; }}
QHeaderView, QHeaderView::section {{ background: transparent; border: none; }}
QHeaderView::section {{ color: {APAGADO}; font-size: 12px; padding: 6px 8px; border-bottom: 1px solid {BORDA}; }}

QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #3B4254; border-radius: 4px; min-height: 36px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: #525B73; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #3B4254; border-radius: 4px; min-width: 36px; margin: 2px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""


def aplicar(app):
    app.setStyle("Fusion")
    p = QPalette()
    for papel, cor in ((QPalette.Window, FUNDO), (QPalette.WindowText, TEXTO), (QPalette.Base, CAMPO),
                       (QPalette.AlternateBase, CARTAO), (QPalette.Text, TEXTO), (QPalette.Button, REALCE),
                       (QPalette.ButtonText, TEXTO), (QPalette.ToolTipBase, REALCE), (QPalette.ToolTipText, TEXTO),
                       (QPalette.Highlight, ROSA), (QPalette.HighlightedText, "white"),
                       (QPalette.PlaceholderText, "#767E92"), (QPalette.Link, ROSA_CLARO)):
        p.setColor(papel, QColor(cor))
    for papel in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        p.setColor(QPalette.Disabled, papel, QColor("#636A7C"))
    app.setPalette(p)
    app.setStyleSheet(QSS)
    app.setWindowIcon(icone_do_app())


def barra_escura(janela):
    """A barra de título do Windows escura, como o resto (sem isso ela fica branca)."""
    if sys.platform == "win32":
        try:
            import ctypes
            sim = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(janela.winId())), 20, ctypes.byref(sim), 4)
        except (OSError, AttributeError):
            pass  # Windows antigo: fica a barra normal


# ---------------- Ícones ----------------
# Letras da fonte de ícones que já vem no Windows 10 e 11: não precisa levar nenhum arquivo.
GLIFOS = {"ao_vivo": 0xE720, "pedidos": 0xEA37, "sons": 0xE8D6, "comandos": 0xE765, "configuracoes": 0xE713,
          "pasta": 0xE838, "conectar": 0xE768, "desconectar": 0xE71A, "teste": 0xE9D5, "mudo": 0xE74F, "pular": 0xE893,
          "limpar": 0xE894, "voz": 0xE767, "mais": 0xE710, "apagar": 0xE74D, "janela": 0xE8A7, "tocar": 0xE768,
          "cadeado": 0xE72E, "editar": 0xE70F, "menos": 0xE738, "ajuda": 0xE897, "atualizar": 0xE895}
FONTE_ICONES = "Segoe MDL2 Assets"


def icone(nome: str, cor: str = TEXTO, selecionado: str = "", largura=64) -> QIcon:
    """largura: mais que 64 deixa um espaço depois do desenho (nos botões, entre ele e o texto).
    selecionado: a cor no item escolhido do menu. Sem a fonte, fica sem ícone (o texto continua)."""
    ic = QIcon()
    if FONTE_ICONES not in QFontDatabase.families():
        return ic
    for modo, estado, c in ((QIcon.Normal, QIcon.Off, cor), (QIcon.Selected, QIcon.Off, selecionado or cor),
                            (QIcon.Disabled, QIcon.Off, "#636A7C")):
        px = QPixmap(largura, 64)
        px.fill(Qt.transparent)
        q = QPainter(px)
        q.setRenderHint(QPainter.TextAntialiasing)
        fonte = QFont(FONTE_ICONES)
        fonte.setPixelSize(56)
        q.setFont(fonte)
        q.setPen(QColor(c))
        q.drawText(QRectF(0, 0, 64, 64), Qt.AlignCenter, chr(GLIFOS[nome]))
        q.end()
        ic.addPixmap(px, modo, estado)
    return ic


def desenho_do_app(lado: int) -> QPixmap:
    """O ícone do programa: um balão de conversa com ondas de som, num quadrado rosa."""
    px = QPixmap(lado, lado)
    px.fill(Qt.transparent)
    q = QPainter(px)
    q.setRenderHint(QPainter.Antialiasing)
    q.scale(lado / 64, lado / 64)
    q.setPen(Qt.NoPen)
    q.setBrush(QColor(ROSA))
    q.drawRoundedRect(QRectF(2, 2, 60, 60), 15, 15)
    q.setBrush(QColor("white"))
    q.drawRoundedRect(QRectF(12, 14, 40, 29), 9, 9)
    q.drawPolygon(QPolygonF([QPointF(20, 40), QPointF(20, 53), QPointF(33, 42)]))
    q.setPen(QPen(QColor(ROSA), 4, Qt.SolidLine, Qt.RoundCap))
    for x, altura in ((22, 4), (28.7, 8), (35.3, 5), (42, 3)):
        q.drawLine(QPointF(x, 28.5 - altura), QPointF(x, 28.5 + altura))
    q.end()
    return px


def icone_do_app() -> QIcon:
    ic = QIcon()
    for lado in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(desenho_do_app(lado))
    return ic


# ---------------- Widgets ----------------
def setinha(q: QPainter, area, para_cima=False, cor=APAGADO):
    """Um "v" pequeno no meio da área (as listas e os números usam)."""
    q.setRenderHint(QPainter.Antialiasing)
    q.setPen(QPen(QColor(cor), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    c, y = QRectF(area).center(), -2 if para_cima else 2
    q.drawPolyline(QPolygonF([QPointF(c.x() - 4, c.y() - y), QPointF(c.x(), c.y() + y),
                              QPointF(c.x() + 4, c.y() - y)]))


class Chave(QCheckBox):
    """Caixinha desenhada como uma chave liga/desliga."""
    LARGURA, ALTURA = 38, 21

    def __init__(self, texto=""):
        super().__init__(texto)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        texto = self.fontMetrics().horizontalAdvance(self.text()) + 12 if self.text() else 0
        return QSize(self.LARGURA + texto + 4, max(self.ALTURA + 4, self.fontMetrics().height() + 4))

    minimumSizeHint = sizeHint

    def hitButton(self, ponto):
        return self.rect().contains(ponto)

    def paintEvent(self, _):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            q.setOpacity(0.65)
        ligada, topo = self.isChecked(), (self.height() - self.ALTURA) / 2
        trilho = QRectF(1, topo, self.LARGURA, self.ALTURA).adjusted(0.5, 0.5, -0.5, -0.5)
        q.setPen(QPen(QColor("white" if self.hasFocus() else ROSA if ligada else "#4A5268"), 1))
        q.setBrush(QColor(ROSA if ligada else "#343A4A"))
        q.drawRoundedRect(trilho, self.ALTURA / 2, self.ALTURA / 2)
        q.setPen(Qt.NoPen)
        q.setBrush(QColor("white" if ligada else "#A9B0C0"))
        raio = self.ALTURA / 2 - 4
        q.drawEllipse(QPointF(trilho.right() - raio - 3.5 if ligada else trilho.left() + raio + 3.5,
                              trilho.center().y()), raio, raio)
        if self.text():
            q.setPen(self.palette().windowText().color())
            q.setFont(self.font())
            q.drawText(self.rect().adjusted(self.LARGURA + 12, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text())


def icone_do_botao(b: QPushButton, nome: str, cor: str):
    b.setIcon(icone(nome, cor, largura=88))
    b.setIconSize(QSize(20, 15))


def botao(texto: str, nome_icone="", ao_clicar=None, principal=False, discreto=False, dica="") -> QPushButton:
    b = QPushButton(texto)
    if nome_icone:
        icone_do_botao(b, nome_icone, "white" if principal else APAGADO if discreto else TEXTO)
    if ao_clicar:
        b.clicked.connect(lambda _=False: ao_clicar())
    b.setProperty("principal", principal)
    b.setProperty("discreto", discreto)
    b.setToolTip(dica)
    b.setCursor(Qt.PointingHandCursor)
    return b


def cabecalho(titulo: str, subtitulo: str, *botoes) -> QHBoxLayout:
    """O título de uma tela, com os botões dela no lado direito."""
    linha, textos = QHBoxLayout(), QVBoxLayout()
    textos.setSpacing(2)
    t, s = QLabel(titulo), QLabel(subtitulo)
    t.setObjectName("titulo")
    s.setObjectName("subtitulo")
    s.setWordWrap(True)
    textos.addWidget(t)
    textos.addWidget(s)
    linha.addLayout(textos, 1)
    linha.setSpacing(8)
    for b in botoes:
        linha.addWidget(b, 0, Qt.AlignVCenter)
    return linha


def botao_ajuda(assunto: str) -> QPushButton:
    """Abre a tela Ajuda na parte com esse título (um dos títulos de leitor/guia.py)."""
    b = botao("Ajuda", "ajuda", lambda: b.window().mostrar_ajuda(assunto), discreto=True,
              dica="Abre o guia na parte que explica esta tela.")
    b.setProperty("assunto", assunto)
    return b


def cartao() -> QFrame:
    f = QFrame()
    f.setObjectName("cartao")
    return f


def celula(widget: QWidget) -> QWidget:
    """Um botão ou campo dentro de uma tabela, com um respiro em volta."""
    widget.ensurePolished()  # sem isso a largura sai menor, e o texto do botão é cortado
    widget.setMinimumWidth(widget.sizeHint().width())
    fora = QWidget()
    caixa = QHBoxLayout(fora)
    caixa.setContentsMargins(4, 0, 4, 0)
    caixa.addWidget(widget, 0, Qt.AlignVCenter)
    return fora


class Tabela(QTableWidget):
    """Tabela limpa, com a altura do que tem dentro (a tela é que rola) e um recado quando está vazia."""
    LINHA = 46

    def __init__(self, colunas, esticar=0, vazia="", maximo=0, escolher=False):
        super().__init__(0, len(colunas))
        self.vazia, self.maximo = vazia, maximo
        self.setHorizontalHeaderLabels(colunas)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(self.LINHA)
        self.setShowGrid(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection if escolher else QAbstractItemView.NoSelection)
        self.setFocusPolicy(Qt.StrongFocus if escolher else Qt.NoFocus)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        cab = self.horizontalHeader()
        cab.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        cab.setHighlightSections(False)
        cab.setMinimumSectionSize(20)
        for i in range(len(colunas)):
            cab.setSectionResizeMode(i, QHeaderView.Stretch if i == esticar else QHeaderView.ResizeToContents)
        self.ajustar()

    def setRowCount(self, n):
        super().setRowCount(n)
        self.ajustar()

    def setCellWidget(self, linha, coluna, widget):
        """A coluna fica com a largura do botão ou campo mais largo (o ajuste do Qt corta a borda deles)."""
        super().setCellWidget(linha, coluna, widget)
        cab = self.horizontalHeader()
        largura = max(widget.sizeHint().width() + 14, cab.sectionSizeHint(coluna))
        if linha:
            largura = max(largura, self.columnWidth(coluna))
        cab.setSectionResizeMode(coluna, QHeaderView.Fixed)
        self.setColumnWidth(coluna, largura)

    def ajustar(self):
        n = self.rowCount()
        self.horizontalHeader().setVisible(n > 0)
        mostrar = min(n, self.maximo) if self.maximo else n
        self.setFixedHeight(34 + mostrar * self.LINHA if n else 76)

    def paintEvent(self, e):
        super().paintEvent(e)
        if not self.rowCount() and self.vazia:
            q = QPainter(self.viewport())
            q.setPen(QColor(APAGADO))
            q.drawText(self.viewport().rect(), Qt.AlignCenter | Qt.TextWordWrap, self.vazia)
