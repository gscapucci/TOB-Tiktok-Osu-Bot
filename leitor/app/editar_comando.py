"""A janelinha de criar ou editar um comando personalizado (tela Comandos)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

from leitor.app import tema
from leitor.app.campos import Lista, Numero, explicacao
from leitor.nucleo import config, eventos, personalizados

PEDACOS = (("{nome}", "Quem usou o comando"),
           ("{texto}", "O que a pessoa escreveu depois do comando"),
           ("{contador}", "Quantas vezes o comando já foi usado"),
           ("{sorteio:sim|não|talvez}", "Uma das opções, sorteada na hora. Troque pelas suas, separadas por |"))


class EditarComando(QDialog):
    def __init__(self, pai, nome=""):
        super().__init__(pai)
        self.antigo = nome
        atual = config.MEUS_COMANDOS.get(nome, personalizados.PADRAO)
        self.setWindowTitle("Editar comando" if nome else "Criar comando")
        self.setMinimumWidth(560)
        tema.barra_escura(self)
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(24, 20, 24, 20)
        caixa.setSpacing(8)

        self.nome = QLineEdit(nome)
        self.nome.setMaxLength(personalizados.TAMANHO_NOME)
        self.nome.setPlaceholderText("discord")
        self.nome.setMaximumWidth(240)
        linha = QHBoxLayout()
        linha.addWidget(QLabel(config.PREFIXO))
        linha.addWidget(self.nome)
        linha.addStretch(1)
        caixa.addWidget(self.titulo("Nome do comando"))
        caixa.addLayout(linha)

        caixa.addSpacing(6)
        caixa.addWidget(self.titulo("O que a voz fala"))
        self.texto = QPlainTextEdit(atual["texto"])
        self.texto.setPlaceholderText("{nome}, o link do Discord está na bio!")
        self.texto.setTabChangesFocus(True)
        self.texto.setFixedHeight(84)
        caixa.addWidget(self.texto)
        caixa.addWidget(explicacao("Clique para pôr no texto:"))
        linha = QHBoxLayout()
        linha.setSpacing(6)
        for pedaco, dica in PEDACOS:
            b = tema.botao(pedaco if ":" not in pedaco else "{sorteio}", dica=dica)
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, x=pedaco: self.por(x))
            linha.addWidget(b)
        linha.addStretch(1)
        caixa.addLayout(linha)

        self.linha_contador = QWidget()
        linha = QHBoxLayout(self.linha_contador)
        linha.setContentsMargins(0, 6, 0, 0)
        self.contador = Numero()
        self.contador.setRange(0, 1_000_000)
        self.contador.setValue(personalizados.contador(nome) if nome else 0)
        self.contador_antes = self.contador.value()
        linha.addWidget(QLabel("O contador está em"))
        linha.addWidget(self.contador)
        linha.addWidget(explicacao("O próximo uso fala um a mais."), 1)
        caixa.addWidget(self.linha_contador)

        caixa.addSpacing(6)
        caixa.addWidget(self.titulo("Som (opcional)"))
        self.som = Lista()
        self.som.setMaximumWidth(240)
        self.som.addItem("Nenhum", "")
        for s in config.SONS:
            self.som.addItem(s, s)
        if atual["som"] and atual["som"] not in config.SONS:
            self.som.addItem(f"{atual['som']} (apagado)", atual["som"])
        self.som.setCurrentIndex(self.som.findData(atual["som"]))
        caixa.addWidget(self.som)

        caixa.addSpacing(6)
        self.so_mods = tema.Chave("Só você e os moderadores podem usar")
        self.so_mods.setChecked(atual["so_mods"])
        caixa.addWidget(self.so_mods, alignment=Qt.AlignLeft)

        self.erro = QLabel()
        self.erro.setTextFormat(Qt.PlainText)
        self.erro.setWordWrap(True)
        self.erro.setProperty("estado", "erro")
        self.erro.hide()
        caixa.addWidget(self.erro)
        caixa.addSpacing(8)
        linha = QHBoxLayout()
        testar = tema.botao("Testar", "tocar", self.testar, dica="Fala o texto agora, sem salvar")
        cancelar = tema.botao("Cancelar", ao_clicar=self.reject)
        salvar = tema.botao("Salvar", ao_clicar=self.salvar, principal=True)
        testar.setAutoDefault(False)
        cancelar.setAutoDefault(False)
        salvar.setDefault(True)
        linha.addWidget(testar)
        linha.addStretch(1)
        linha.addWidget(cancelar)
        linha.addWidget(salvar)
        caixa.addLayout(linha)

        self.texto.textChanged.connect(self.mudou_texto)
        self.mudou_texto()
        (self.texto if nome else self.nome).setFocus()

    @staticmethod
    def titulo(texto):
        t = QLabel(texto)
        t.setStyleSheet("font-weight: 600")
        return t

    def por(self, pedaco):
        self.texto.insertPlainText(pedaco)
        self.texto.setFocus()

    def mudou_texto(self):
        self.linha_contador.setVisible(personalizados.usa_contador(self.texto.toPlainText()))

    def tentar(self, funcao, *args) -> bool:
        try:
            mensagem = funcao(*args)
        except ValueError as e:
            self.erro.setText(str(e))
            self.erro.show()
            return False
        self.erro.hide()
        eventos.log(f"[{mensagem}]")
        return True

    def testar(self):
        self.tentar(personalizados.testar, self.texto.toPlainText(), self.som.currentData(), self.contador.value())

    def salvar(self):
        if not self.tentar(personalizados.salvar, self.nome.text(), self.texto.toPlainText(), self.som.currentData(),
                           self.so_mods.isChecked(), self.antigo):
            return
        # só se a pessoa mexeu: o chat pode ter usado o comando com a janela aberta
        if self.contador.value() != self.contador_antes:
            personalizados.mudar_contador(personalizados.efeitos.nome_de_som(self.nome.text()), self.contador.value())
        self.accept()
