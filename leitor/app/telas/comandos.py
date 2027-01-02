"""Tela Comandos: os atalhos de teclado, os comandos personalizados, e ligar e desligar cada comando do chat."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QGroupBox, QHBoxLayout, QKeySequenceEdit, QLabel, QMessageBox, QTableWidgetItem, \
    QVBoxLayout, QWidget

from leitor.app import tema
from leitor.app.campos import Lista, explicacao, tela_que_rola
from leitor.app.editar_comando import EditarComando
from leitor.nucleo import atalhos, comandos, config, eventos, painel, personalizados


class Comandos(QWidget):
    def __init__(self, ponte):
        super().__init__()
        self.caixa = tela_que_rola(self)
        self.caixa.addLayout(tema.cabecalho("Comandos e atalhos", "Teclas para usar durante o jogo, e o que o "
                                            "chat pode ou não usar.", tema.botao_ajuda("Comandos personalizados")))

        # --- atalhos de teclado
        grupo = QGroupBox("Atalhos de teclado")
        g = QVBoxLayout(grupo)
        g.addWidget(explicacao("Uma tecla manda um comando como se fosse você no chat, mesmo com o jogo em tela "
                               "cheia. Ex.: Ctrl+Alt+N para o próximo pedido. Use teclas com Ctrl, Alt ou Shift "
                               "(ou F13 a F24, Pause), para não atrapalhar o jogo."))
        self.t_atalhos = tema.Tabela(["Tecla", "Comando", ""], esticar=1, vazia="Nenhum atalho ainda.")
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
        b = tema.botao("Adicionar", "mais", principal=True)
        b.clicked.connect(self.adicionar_atalho)
        novo.addWidget(QLabel("Clique e aperte a tecla:"))
        for w in (self.tecla, self.comando, b):
            novo.addWidget(w)
        novo.addStretch(1)
        g.addLayout(novo)
        self.caixa.addWidget(grupo)

        # --- comandos personalizados
        grupo = QGroupBox("Meus comandos")
        g = QVBoxLayout(grupo)
        g.addWidget(explicacao("Crie comandos que falam o que você quiser: um !discord que avisa onde está o link, um "
                               "!mortes que conta... Também dá para usar numa tecla, em Atalhos de teclado."))
        self.t_meus = tema.Tabela(["Comando", "O que faz", "Quem usa", "Ligado", "", ""], esticar=1,
                                  vazia="Nenhum comando seu ainda.")
        g.addWidget(self.t_meus)
        b = tema.botao("Criar comando...", "mais", principal=True)
        b.clicked.connect(lambda _=False: self.editar_comando())
        g.addWidget(b, alignment=Qt.AlignLeft)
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
            b = tema.botao("Tirar", "apagar", discreto=True)
            b.clicked.connect(lambda _=False, t=tecla: self.tirar_atalho(t))
            self.t_atalhos.setCellWidget(i, 2, tema.celula(b))
        self.t_meus.setRowCount(len(config.MEUS_COMANDOS))
        for i, (nome, meu) in enumerate(config.MEUS_COMANDOS.items()):
            self.t_meus.setItem(i, 0, QTableWidgetItem(p + nome))
            som = f"som {meu['som']}" + ("" if meu["som"] in config.SONS else " (apagado)") if meu["som"] else ""
            faz = " + ".join(x for x in (meu["texto"], som) if x)
            if not personalizados.achar(nome):
                faz = "(o programa já tem um comando com esse nome: edite e troque)"
            item = QTableWidgetItem(faz)
            item.setToolTip(faz)
            self.t_meus.setItem(i, 1, item)
            self.t_meus.setItem(i, 2, QTableWidgetItem("Você e mods" if meu["so_mods"] else "Todo mundo"))
            ligado = tema.Chave()
            ligado.setChecked(meu["ligado"])
            ligado.toggled.connect(lambda v, n=nome: self.ligar_meu(n, v))
            self.t_meus.setCellWidget(i, 3, tema.celula(ligado))
            editar = tema.botao("Editar", "editar")
            editar.clicked.connect(lambda _=False, n=nome: self.editar_comando(n))
            self.t_meus.setCellWidget(i, 4, tema.celula(editar))
            apagar = tema.botao("Apagar", "apagar", discreto=True)
            apagar.clicked.connect(lambda _=False, n=nome: self.apagar_meu(n))
            self.t_meus.setCellWidget(i, 5, tema.celula(apagar))
        texto = self.comando.currentText()
        self.comando.clear()
        self.comando.addItems(["proximo", "pular", "mudo", "voltar", "limpar", "remover 1", "abrirpedidos", "fecharpedidos"]
                              + personalizados.nomes() + [s for s in config.SONS])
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
        self.cmds.addWidget(explicacao("Desligue aqui um comando que o chat não deve usar (vale para todo mundo, até "
                                       "para você). Os moderadores também ligam e desligam pelo chat: "
                                       f"{p}desligar top, {p}ligar top."))
        self.caixas = {}
        for titulo, lista in painel.grupos_de_comandos():
            r = QLabel(titulo)
            r.setProperty("secao", True)
            r.setContentsMargins(0, 14, 0, 4)
            self.cmds.addWidget(r)
            for cmd in lista:
                outros = painel.apelidos_de(cmd)
                texto = p + cmd + (f"  (ou {', '.join(p + a for a in outros)})" if outros else "")
                caixa = tema.Chave(texto)
                caixa.setChecked(not comandos.desativado(cmd))
                if cmd in painel.SEMPRE_LIGADOS:
                    caixa.setEnabled(False)
                caixa.toggled.connect(lambda v, c=cmd: self.ligar(c, v))
                self.cmds.addWidget(caixa)
                d = explicacao(comandos.descricao(cmd))
                d.setContentsMargins(51, 0, 0, 8)
                self.cmds.addWidget(d)
                self.caixas[cmd] = caixa

    def editar_comando(self, nome=""):
        EditarComando(self, nome).exec()

    def ligar_meu(self, nome, ligado):
        eventos.log(f"[{personalizados.ligar(nome, ligado)}]")

    def apagar_meu(self, nome):
        r = QMessageBox.question(self, "Apagar comando", f"Apagar o comando {config.PREFIXO}{nome}?")
        if r == QMessageBox.Yes:
            eventos.log(f"[{personalizados.apagar(nome)}]")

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

