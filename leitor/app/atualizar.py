"""O botão de atualização, no menu do lado: procura sozinho quando o app abre, baixa e instala.

Nada aparece por cima do jogo: o que acontece fica no texto do botão e na tela Ao vivo. Só reinicia quando a
pessoa clica. Se ela fechar o programa com a versão nova já baixada, ele troca os arquivos ao fechar.
"""

import threading

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QPushButton

from leitor import VERSAO
from leitor.app import tema
from leitor.nucleo import atualizacao, eventos, instancia, pedidos, sessao


class BotaoAtualizar(QPushButton):
    achou = Signal(object, bool)   # a versão nova (ou None), se foi a pessoa que pediu
    falhou = Signal(str, bool)
    andou = Signal(int)
    terminou = Signal(str)         # "" ou o erro

    def __init__(self):
        super().__init__()
        self.nova, self.pronta, self.reiniciar = None, False, False
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(lambda _=False: self.clicou())
        self.achou.connect(self._achou)
        self.falhou.connect(self._falhou)
        self.andou.connect(lambda n: self.mostrar(f"Baixando... {n}%", ativo=False))
        self.terminou.connect(self._terminou)
        self.parado()

    def mostrar(self, texto, dica="", destaque=False, ativo=True):
        self.setText(texto)
        self.setToolTip(dica)
        self.setEnabled(ativo)
        if self.property("principal") != destaque or self.property("discreto") == destaque:
            self.setProperty("principal", destaque)
            self.setProperty("discreto", not destaque)
            self.style().unpolish(self)  # sem isso a cor não muda
            self.style().polish(self)
        tema.icone_do_botao(self, "atualizar", "white" if destaque else tema.APAGADO)

    def parado(self, texto=""):
        self.mostrar(texto or f"Versão {VERSAO}", "Clique para ver se tem uma versão nova.")

    def clicou(self):
        if self.pronta:
            self.reiniciar_agora()
        elif self.nova is None:
            self.procurar(pediu=True)
        elif atualizacao.pode_trocar():
            self.baixar()
        else:
            QDesktopServices.openUrl(QUrl(self.nova.pagina))

    # --- procurar
    def procurar(self, pediu=False):
        self.mostrar("Procurando...", ativo=False)

        def rodar():
            try:
                nova = atualizacao.procurar()
            except Exception as e:  # sem internet, GitHub fora do ar...
                self.falhou.emit(str(e), pediu)
            else:
                self.achou.emit(nova, pediu)
        threading.Thread(target=rodar, daemon=True, name="procurar atualização").start()

    def _achou(self, nova, pediu):
        self.nova = nova
        if nova is None:
            self.parado("Está atualizado" if pediu else "")
            return
        self._oferecer()
        eventos.log(f"[saiu a versão {nova.versao} do Leitor de Chat: clique em Atualizar, no menu do lado]")

    def _falhou(self, erro, pediu):
        self.parado()
        if pediu:
            eventos.log(f"*** Não consegui procurar atualização: {erro}")
            self.setText("Sem resposta")

    def _oferecer(self):
        self.mostrar(f"Atualizar para {self.nova.versao}",
                     f"Baixa a versão nova ({self.nova.tamanho / 1e6:.0f} MB) enquanto você usa o programa."
                     if atualizacao.pode_trocar() else "Abre a página da versão nova.", destaque=True)

    # --- baixar e instalar
    def baixar(self):
        self.mostrar("Baixando... 0%", ativo=False)

        def rodar():
            try:
                atualizacao.baixar(self.nova, self.andou.emit)
            except Exception as e:
                self.terminou.emit(str(e) or type(e).__name__)
            else:
                self.terminou.emit("")
        threading.Thread(target=rodar, daemon=True, name="baixar atualização").start()

    def _terminou(self, erro):
        if erro:
            self._oferecer()
            eventos.log(f"*** Não consegui baixar a versão nova ({erro}). Clique em Atualizar para tentar de novo, ou "
                        f"baixe em {self.nova.pagina}")
            return
        self.pronta = True
        self.mostrar("Reiniciar e atualizar", "A versão nova já foi baixada. Se preferir não reiniciar agora, ela é "
                                              "instalada quando você fechar o programa.", destaque=True)
        eventos.log(f"[a versão {self.nova.versao} está pronta: clique em Reiniciar e atualizar, ou feche o programa "
                    "quando quiser]")

    def reiniciar_agora(self):
        perdas = []
        if sessao.modo == "live":
            perdas.append("O chat deixa de ser lido por alguns segundos.")
        if pedidos.pedidos:
            perdas.append(f"A fila de pedidos ({len(pedidos.pedidos)}) é apagada.")
        if perdas and QMessageBox.question(self, "Reiniciar e atualizar", "O programa fecha e abre de novo.\n\n"
                                           + "\n".join(perdas) + "\n\nReiniciar agora?") != QMessageBox.Yes:
            return
        self.reiniciar = True
        self.window().close()

    def ao_fechar(self):
        """Depois que a janela fechou e tudo foi salvo: instala a versão baixada, se tiver."""
        if not self.pronta:
            return
        try:
            atualizacao.trocar()
        except OSError as e:
            QMessageBox.warning(None, "Atualização", f"Não consegui trocar o programa pela versão nova ({e}).\n\nEle "
                                f"continua na versão {VERSAO}. Você pode baixar a nova em {self.nova.pagina}")
        if self.reiniciar:
            instancia.soltar()  # senão o novo acharia que já tem um aberto
            atualizacao.reabrir()
