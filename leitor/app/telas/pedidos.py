"""Tela Pedidos: a fila, os botões para atender, e as opções dos pedidos. Também a janelinha da fila."""

import webbrowser

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
                               QPushButton, QScrollArea, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from leitor import jogos
from leitor.app.campos import Formulario
from leitor.nucleo import config, esquema, eventos, pedidos


class Pedidos(QWidget):
    def __init__(self, ponte):
        super().__init__()
        caixa = QVBoxLayout(self)
        divisao = QSplitter(Qt.Vertical)
        caixa.addWidget(divisao)

        cima = QWidget()
        c = QVBoxLayout(cima)
        c.setContentsMargins(0, 0, 0, 0)
        self.resumo = QLabel()
        self.resumo.setStyleSheet("font-size: 15px")
        c.addWidget(self.resumo)

        botoes = QHBoxLayout()
        self.b_proximo = QPushButton("Próximo")
        self.b_proximo.setProperty("principal", True)
        self.b_proximo.setToolTip("Tira o primeiro da fila e atende (como o !proximo).")
        self.b_proximo.clicked.connect(lambda: pedidos.proximo_pedido())
        self.b_remover = QPushButton("Remover")
        self.b_remover.setToolTip("Tira da fila o pedido escolhido, sem atender. "
                                  "Num pedido pago com presente, a pessoa pode pedir de novo.")
        self.b_remover.clicked.connect(self.remover)
        self.b_abrir = QPushButton()
        self.b_abrir.clicked.connect(lambda: pedidos.abrir_ou_fechar(not pedidos.pedidos_abertos))
        b_zerar = QPushButton("Zerar a fila")
        b_zerar.clicked.connect(self.zerar)
        b_janela = QPushButton("Janela da fila")
        b_janela.setToolTip("Abre uma janelinha só com a fila. No TikTok LIVE Studio ou no OBS, adicione uma "
                            "\"Captura de janela\" dela para a fila aparecer na live.")
        b_janela.clicked.connect(self.abrir_janela)
        for b in (self.b_proximo, self.b_remover, self.b_abrir, b_zerar, b_janela):
            botoes.addWidget(b)
        botoes.addStretch(1)
        c.addLayout(botoes)

        self.tabela = QTableWidget(0, 5)
        self.tabela.setHorizontalHeaderLabels(["#", "Quem", "Pedido", "Link", ""])
        self.tabela.verticalHeader().hide()
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        cab = self.tabela.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        cab.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        cab.setSectionResizeMode(2, QHeaderView.Stretch)
        cab.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        cab.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.tabela.cellDoubleClicked.connect(self.abrir_link)
        c.addWidget(self.tabela)
        divisao.addWidget(cima)

        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        grupo = QGroupBox("Opções dos pedidos")
        g = QVBoxLayout(grupo)
        self.form = Formulario([c for c in esquema.CAMPOS if c.secao == esquema.PEDIDOS])
        g.addWidget(self.form)
        rolagem.setWidget(grupo)
        divisao.addWidget(rolagem)
        divisao.setSizes([420, 260])

        self.janela_fila = None
        ponte.pedidos.connect(self.atualizar)
        ponte.config.connect(self.mudou_config)
        ponte.estado.connect(lambda chave, _: self.atualizar() if chave == "jogo" else None)
        self.atualizar()

    def mudou_config(self):
        self.form.atualizar()
        self.atualizar()

    def atualizar(self):
        fila = list(pedidos.pedidos)
        jogo = jogos.atual()
        self.tabela.setRowCount(len(fila))
        for i, p in enumerate(fila):
            celulas = [str(i + 1), p["nome"] + (f"  (@{p['uid']})" if p["uid"] != p["nome"].lower() else ""),
                       p.get("titulo") or p["texto"], p.get("url", ""),
                       ("pago com presente" if p.get("pago") else "")]
            for j, texto in enumerate(celulas):
                item = QTableWidgetItem(texto)
                if j in (2, 3) and p.get("url"):
                    item.setToolTip("Dois cliques abrem o link no navegador.")
                self.tabela.setItem(i, j, item)
        aberta = pedidos.pedidos_abertos
        self.b_abrir.setText("Fechar os pedidos" if aberta else "Abrir os pedidos")
        self.b_abrir.setToolTip("Com os pedidos fechados, o !pedir é recusado (como o !fecharpedidos).")
        self.b_proximo.setEnabled(bool(fila))
        self.b_remover.setEnabled(bool(fila))
        partes = [f"<b>{len(fila)}</b> {jogo.item[0] if len(fila) == 1 else jogo.item[1]} na fila "
                  f"(máximo {config.PEDIDOS_MAXIMOS})",
                  "pedidos <b style='color:#7bd389'>abertos</b>" if aberta else
                  "pedidos <b style='color:#ff8a80'>fechados</b>"]
        if not pedidos.fila_ligada():
            partes.append("fila desligada: cada pedido vai direto para " + jogo.destino_direto)
        if config.PEDIR_COM_PRESENTE:
            partes.append("só com presente")
        self.resumo.setText(" · ".join(partes))
        if self.janela_fila is not None:
            self.janela_fila.atualizar()

    def escolhido(self) -> int:
        linhas = self.tabela.selectionModel().selectedRows()
        return linhas[0].row() + 1 if linhas else 0

    def remover(self):
        posicao = self.escolhido()
        if not posicao:
            QMessageBox.information(self, "Remover", "Clique antes no pedido que quer tirar da fila.")
            return
        pedidos.remover(posicao)

    def zerar(self):
        if not pedidos.pedidos:
            return
        r = QMessageBox.question(self, "Zerar a fila", f"Tirar os {len(pedidos.pedidos)} pedidos da fila?")
        if r == QMessageBox.Yes:
            pedidos.zerar()
            eventos.log("[fila de pedidos zerada]")

    def abrir_link(self, linha, _coluna):
        fila = list(pedidos.pedidos)
        if linha < len(fila) and fila[linha].get("url"):
            webbrowser.open(fila[linha]["url"])

    def abrir_janela(self):
        if self.janela_fila is None:
            self.janela_fila = JanelaDaFila()
        self.janela_fila.atualizar()
        self.janela_fila.show()
        self.janela_fila.raise_()


class JanelaDaFila(QWidget):
    """Só a fila, em letra grande, para pôr na live com uma captura de janela."""
    MOSTRAR = 8

    def __init__(self):
        super().__init__(None, Qt.Window)
        self.setWindowTitle("Fila de pedidos")
        self.resize(420, 360)
        self.setStyleSheet("background: #111216; color: white;")
        caixa = QVBoxLayout(self)
        self.titulo = QLabel()
        self.titulo.setStyleSheet("font-size: 22px; font-weight: bold; color: #8fb8e8")
        self.lista = QLabel()
        self.lista.setStyleSheet("font-size: 19px")
        self.lista.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.lista.setWordWrap(True)
        caixa.addWidget(self.titulo)
        caixa.addWidget(self.lista, 1)

    def atualizar(self):
        fila = list(pedidos.pedidos)
        jogo = jogos.atual()
        prefixo = config.PREFIXO
        if not pedidos.pedidos_abertos:
            self.titulo.setText("Pedidos fechados")
        else:
            self.titulo.setText(f"Fila ({len(fila)}) · {prefixo}pedir")
        linhas = []
        for i, p in enumerate(fila[:self.MOSTRAR], 1):
            texto = p.get("titulo") or p["texto"]
            if len(texto) > 60:
                texto = texto[:57] + "..."
            linhas.append(f"{i}. <b>{_esc(p['nome'])}</b> — {_esc(texto)}")
        if len(fila) > self.MOSTRAR:
            linhas.append(f"<span style='color:#9a9ca3'>e mais {len(fila) - self.MOSTRAR}</span>")
        self.lista.setText("<br>".join(linhas) or f"<span style='color:#9a9ca3'>Nenhum {jogo.item[0]} na fila"
                                                    "</span>")


def _esc(texto: str) -> str:
    import html
    return html.escape(texto)
