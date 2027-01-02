"""Tela Pedidos: a fila, os botões para atender, e as opções dos pedidos. Também a janelinha da fila."""

import webbrowser

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFrame, QGroupBox, QHBoxLayout, QLabel, QMessageBox, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from leitor import jogos
from leitor.app import tema
from leitor.app.campos import Formulario, linha, tela_que_rola
from leitor.nucleo import config, esquema, eventos, pedidos


class Pedidos(QWidget):
    def __init__(self, ponte):
        super().__init__()
        caixa = tela_que_rola(self)
        self.b_janela = tema.botao("Janela da fila", "janela", self.abrir_janela,
                                   dica="Abre uma janelinha só com a fila. No TikTok LIVE Studio ou no OBS, adicione "
                                        "uma \"Captura de janela\" dela para a fila aparecer na live.")
        self.b_proximo = tema.botao("Próximo", "pular", pedidos.proximo_pedido, principal=True,
                                    dica="Tira o primeiro da fila e atende (como o !proximo).")
        caixa.addLayout(tema.cabecalho("Pedidos", "O que o chat pediu, na ordem de chegada.",
                                       tema.botao_ajuda("Pedidos do chat"), self.b_janela, self.b_proximo))

        c = tema.cartao()
        dentro = QVBoxLayout(c)
        dentro.setContentsMargins(16, 14, 16, 12)
        dentro.setSpacing(10)
        self.resumo = QLabel()
        self.resumo.setWordWrap(True)
        self.resumo.setStyleSheet("font-size: 14px")
        self.b_remover = tema.botao("Remover", "menos", self.remover,
                                    dica="Tira da fila o pedido escolhido, sem atender. "
                                         "Num pedido pago com presente, a pessoa pode pedir de novo.")
        self.b_abrir = tema.botao("", "cadeado", lambda: pedidos.abrir_ou_fechar(not pedidos.pedidos_abertos))
        self.b_zerar = tema.botao("Zerar a fila", "apagar", self.zerar)
        dentro.addWidget(self.resumo)
        dentro.addLayout(linha(self.b_remover, self.b_abrir, self.b_zerar))
        self.tabela = tema.Tabela(["#", "Quem", "Pedido", "Link", ""], esticar=2, maximo=8, escolher=True)
        self.tabela.cellDoubleClicked.connect(self.abrir_link)
        dentro.addWidget(self.tabela)
        caixa.addWidget(c)

        grupo = QGroupBox("Opções dos pedidos")
        g = QVBoxLayout(grupo)
        self.form = Formulario([c for c in esquema.CAMPOS if c.secao == esquema.PEDIDOS])
        g.addWidget(self.form)
        caixa.addWidget(grupo)
        caixa.addStretch(1)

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
        self.tabela.vazia = f"Nenhum {jogo.item[0]} na fila. O chat pede com {config.PREFIXO}pedir."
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
        self.b_zerar.setEnabled(bool(fila))
        partes = [f"<b>{len(fila)}</b> {jogo.item[0] if len(fila) == 1 else jogo.item[1]} na fila "
                  f"(máximo {config.PEDIDOS_MAXIMOS})",
                  f"pedidos <b style='color:{tema.VERDE}'>abertos</b>" if aberta else
                  f"pedidos <b style='color:{tema.VERMELHO}'>fechados</b>"]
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
        self.setObjectName("fila")
        self.setWindowTitle("Fila de pedidos")
        self.resize(440, 520)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"""
            QWidget#fila {{ background: {tema.LADO}; }}
            QLabel#nome_fila {{ font-size: 24px; font-weight: 700; color: white; }}
            QLabel#como {{ font-size: 15px; font-weight: 600; color: white; background: {tema.ROSA};
                           border-radius: 10px; padding: 7px 12px; }}
            QFrame#pedido {{ background: {tema.CARTAO}; border-radius: 10px; }}
            QLabel#numero {{ font-size: 19px; font-weight: 700; color: {tema.ROSA_CLARO}; }}
            QLabel#texto {{ font-size: 17px; color: {tema.TEXTO}; }}
            QLabel#resto {{ font-size: 16px; color: {tema.APAGADO}; }}""")
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(16, 14, 16, 14)
        caixa.setSpacing(8)
        self.titulo, self.como, self.resto = QLabel(), QLabel(), QLabel()
        self.titulo.setObjectName("nome_fila")
        self.como.setObjectName("como")
        self.resto.setObjectName("resto")
        self.como.setTextFormat(Qt.PlainText)  # senão o Qt pode ler o <id/link/nome> como HTML e sumir com ele
        self.como.setAlignment(Qt.AlignCenter)
        self.como.setWordWrap(True)
        caixa.addWidget(self.titulo)
        caixa.addWidget(self.como)
        self.linhas = []
        for i in range(self.MOSTRAR):
            quadro = QFrame()
            quadro.setObjectName("pedido")
            l = QHBoxLayout(quadro)
            l.setContentsMargins(12, 7, 12, 7)
            l.setSpacing(12)
            numero, texto = QLabel(str(i + 1)), QLabel()
            numero.setObjectName("numero")
            texto.setObjectName("texto")
            texto.setWordWrap(True)
            l.addWidget(numero, 0, Qt.AlignTop)
            l.addWidget(texto, 1)
            caixa.addWidget(quadro)
            self.linhas.append((quadro, texto))
        caixa.addWidget(self.resto)
        caixa.addStretch(1)
        tema.barra_escura(self)

    def atualizar(self):
        fila = list(pedidos.pedidos)
        self.titulo.setText(f"Fila ({len(fila)})" if pedidos.pedidos_abertos else "Pedidos fechados")
        self.como.setText(config.TEXTO_FILA.strip()
                          or f"Peça com {config.PREFIXO}pedir <{jogos.atual().formato_pedido}>")
        self.como.setVisible(pedidos.pedidos_abertos)
        for i, (quadro, rotulo) in enumerate(self.linhas):
            quadro.setVisible(i < len(fila))
            if i < len(fila):
                texto = fila[i].get("titulo") or fila[i]["texto"]
                if len(texto) > 60:
                    texto = texto[:57] + "..."
                rotulo.setText(f"<b>{_esc(fila[i]['nome'])}</b><br>"
                               f"<span style='color:{tema.APAGADO}'>{_esc(texto)}</span>")
        sobra = len(fila) - self.MOSTRAR
        self.resto.setText(f"e mais {sobra}" if sobra > 0 else "" if fila else
                           f"Nenhum {jogos.atual().item[0]} na fila")


def _esc(texto: str) -> str:
    import html
    return html.escape(texto)
