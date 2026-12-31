"""Tela Comandos: liga e desliga cada comando do chat, e os atalhos de teclado."""

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QGroupBox, QHBoxLayout, QHeaderView,
                               QKeySequenceEdit, QLabel, QMessageBox, QPushButton, QScrollArea, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from leitor.app.campos import Lista, explicacao
from leitor.nucleo import atalhos, comandos, config, eventos, painel


class Comandos(QWidget):
    def __init__(self, ponte):
        super().__init__()
        fora = QVBoxLayout(self)
        fora.setContentsMargins(0, 0, 0, 0)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        fora.addWidget(rolagem)
        dentro = QWidget()
        self.caixa = QVBoxLayout(dentro)
        rolagem.setWidget(dentro)

        # --- atalhos de teclado
        grupo = QGroupBox("Atalhos de teclado")
        g = QVBoxLayout(grupo)
        g.addWidget(explicacao("Uma tecla manda um comando como se fosse você no chat, mesmo com o jogo em tela "
                               "cheia. Ex.: Ctrl+Alt+N para o próximo pedido. Use teclas com Ctrl, Alt ou Shift "
                               "(ou F13 a F24, Pause), para não atrapalhar o jogo."))
        self.t_atalhos = QTableWidget(0, 3)
        self.t_atalhos.setHorizontalHeaderLabels(["Tecla", "Comando", ""])
        self.t_atalhos.verticalHeader().hide()
        self.t_atalhos.setSelectionMode(QAbstractItemView.NoSelection)
        self.t_atalhos.setEditTriggers(QAbstractItemView.NoEditTriggers)
        cab = self.t_atalhos.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        cab.setSectionResizeMode(1, QHeaderView.Stretch)
        cab.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.t_atalhos.setMinimumHeight(140)
        g.addWidget(self.t_atalhos)
        novo = QHBoxLayout()
        self.tecla = QKeySequenceEdit()
        self.tecla.setMaximumSequenceLength(1)
        self.tecla.setClearButtonEnabled(True)
        self.tecla.setMaximumWidth(200)
        self.comando = Lista()
        self.comando.setEditable(True)
        self.comando.setMinimumWidth(220)
        self.comando.lineEdit().setPlaceholderText("Comando (ex.: proximo, volume 50)")
        b = QPushButton("Adicionar")
        b.clicked.connect(self.adicionar_atalho)
        novo.addWidget(QLabel("Clique e aperte a tecla:"))
        for w in (self.tecla, self.comando, b):
            novo.addWidget(w)
        novo.addStretch(1)
        g.addLayout(novo)
        self.caixa.addWidget(grupo)

        # --- comandos (montados em atualizar: mudam com o jogo)
        self.grupo_cmds = QGroupBox("Comandos do chat")
        self.cmds = QVBoxLayout(self.grupo_cmds)
        self.caixa.addWidget(self.grupo_cmds)
        self.caixa.addStretch(1)
        self._montado = None

        ponte.config.connect(self.atualizar)
        ponte.estado.connect(lambda chave, _: self.atualizar() if chave == "jogo" else None)
        self.atualizar()

    def atualizar(self):
        p = config.PREFIXO
        self.t_atalhos.setRowCount(len(config.ATALHOS))
        for i, (tecla, cmd) in enumerate(config.ATALHOS.items()):
            self.t_atalhos.setItem(i, 0, QTableWidgetItem(tecla))
            existe = (atalhos.comando_base(cmd) in comandos.todos_comandos()
                      or atalhos.comando_base(cmd) in config.SONS)
            item = QTableWidgetItem(p + cmd + ("" if existe else "   (não existe esse comando nem esse som)"))
            self.t_atalhos.setItem(i, 1, item)
            b = QPushButton("Tirar")
            b.clicked.connect(lambda _=False, t=tecla: self.tirar_atalho(t))
            self.t_atalhos.setCellWidget(i, 2, b)
        texto = self.comando.currentText()
        self.comando.clear()
        self.comando.addItems(["proximo", "pular", "mudo", "voltar", "limpar", "remover 1", "abrirpedidos", "fecharpedidos"]
                              + [s for s in config.SONS])
        self.comando.setEditText(texto)

        # a lista de comandos depende do jogo e dos desligados: remonta só quando muda
        chave = (config.JOGO, p, tuple(config.COMANDOS_DESATIVADOS))
        if chave == self._montado:
            return
        self._montado = chave
        while self.cmds.count():
            w = self.cmds.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        self.cmds.addWidget(explicacao("Desmarque um comando para desligar ele no chat (para todo mundo, até "
                                       "para você). Os moderadores também ligam e desligam pelo chat: "
                                       f"{p}desligar top, {p}ligar top."))
        self.caixas = {}
        for titulo, lista in painel.grupos_de_comandos():
            r = QLabel(f"<b>{titulo}</b>")
            r.setContentsMargins(0, 8, 0, 0)
            self.cmds.addWidget(r)
            for cmd in lista:
                outros = painel.apelidos_de(cmd)
                texto = p + cmd + (f"  (ou {', '.join(p + a for a in outros)})" if outros else "")
                caixa = QCheckBox(texto)
                caixa.setChecked(not comandos.desativado(cmd))
                if cmd in painel.SEMPRE_LIGADOS:
                    caixa.setEnabled(False)
                caixa.toggled.connect(lambda v, c=cmd: self.ligar(c, v))
                self.cmds.addWidget(caixa)
                d = explicacao(comandos.descricao(cmd))
                d.setContentsMargins(24, 0, 0, 4)
                self.cmds.addWidget(d)
                self.caixas[cmd] = caixa

    def ligar(self, cmd, ligado):
        outros = [c for c in config.COMANDOS_DESATIVADOS if c != cmd]
        config.mudar_config({"comandos_desativados": outros + ([] if ligado else [cmd])})

    def adicionar_atalho(self):
        seq = self.tecla.keySequence()
        if seq.isEmpty():
            QMessageBox.information(self, "Atalho", "Clique no campo da tecla e aperte a combinação "
                                    "(ex.: Ctrl+Alt+N).")
            return
        texto = seq.toString(QKeySequence.PortableText)
        tecla = atalhos.nome_do_atalho(texto)
        if not tecla:
            QMessageBox.warning(self, "Atalho", f"Essa tecla ({texto}) não dá para usar. Use letras, números, "
                                "F1 a F24 ou teclas como Pause e Insert, com Ctrl, Alt ou Shift.")
            return
        cmd = atalhos.comando_do_atalho(self.comando.currentText())
        if not cmd:
            QMessageBox.information(self, "Atalho", "Escolha ou escreva o comando que a tecla manda.")
            return
        if tecla in config.ATALHOS:
            r = QMessageBox.question(self, "Atalho", f"A tecla {tecla} já manda {config.PREFIXO}"
                                     f"{config.ATALHOS[tecla]}. Trocar?")
            if r != QMessageBox.Yes:
                return
        config.mudar_config({"atalhos": {**config.ATALHOS, tecla: cmd}})
        eventos.log(f"[atalho {tecla}: {config.PREFIXO}{cmd}]")
        self.tecla.clear()
        self.comando.setEditText("")

    def tirar_atalho(self, tecla):
        config.mudar_config({"atalhos": {t: c for t, c in config.ATALHOS.items() if t != tecla}})

