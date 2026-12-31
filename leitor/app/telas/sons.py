"""Tela Sons: os comandos de som (!ai), os presentes que tocam um som e as metas de curtidas."""

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QFileDialog, QGroupBox, QHBoxLayout,
                               QHeaderView, QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from leitor.app.campos import Formulario, Lista, Numero, explicacao
from leitor.nucleo import config, efeitos, esquema, eventos


def tabela(colunas, esticar=0) -> QTableWidget:
    t = QTableWidget(0, len(colunas))
    t.setHorizontalHeaderLabels(colunas)
    t.verticalHeader().hide()
    t.setSelectionMode(QAbstractItemView.NoSelection)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    cab = t.horizontalHeader()
    for i in range(len(colunas)):
        cab.setSectionResizeMode(i, QHeaderView.Stretch if i == esticar else QHeaderView.ResizeToContents)
    t.setMinimumHeight(160)
    return t


class Sons(QWidget):
    def __init__(self, ponte):
        super().__init__()
        fora = QVBoxLayout(self)
        fora.setContentsMargins(0, 0, 0, 0)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        fora.addWidget(rolagem)
        dentro = QWidget()
        caixa = QVBoxLayout(dentro)
        rolagem.setWidget(dentro)

        # --- sons
        grupo = QGroupBox("Sons")
        g = QVBoxLayout(grupo)
        g.addWidget(explicacao("Cada som vira um comando: quem escreve !ai no chat toca o som ai. "
                               "Use arquivos .mp3 ou .wav de até 5 MB (eles são copiados para a pasta sons)."))
        self.t_sons = tabela(["Comando", "Arquivo", "Volume", "Ligado", "", ""], esticar=1)
        g.addWidget(self.t_sons)
        b = QPushButton("Adicionar som...")
        b.clicked.connect(self.adicionar_som)
        self.faltando = QLabel()
        self.faltando.setProperty("estado", "erro")
        self.faltando.setWordWrap(True)
        g.addWidget(self.faltando)
        g.addWidget(b, alignment=Qt.AlignLeft)
        self.form_sons = Formulario([esquema.POR_CHAVE["espera_som"]])
        g.addWidget(self.form_sons)
        caixa.addWidget(grupo)

        # --- presentes
        grupo = QGroupBox("Presentes")
        g = QVBoxLayout(grupo)
        g.addWidget(explicacao("Um presente da live toca um dos sons. O nome é o que aparece no chat da tela Ao "
                               "vivo quando o presente chega (ex.: Rose). Na Twitch: Bits, Sub e Sub de presente."))
        self.t_presentes = tabela(["Presente", "Som", "", ""])
        g.addWidget(self.t_presentes)
        novo = QHBoxLayout()
        self.novo_presente = Lista()
        self.novo_presente.setEditable(True)
        self.novo_presente.lineEdit().setPlaceholderText("Nome do presente")
        self.novo_presente.setMinimumWidth(200)
        self.som_presente = Lista()
        b = QPushButton("Adicionar")
        b.clicked.connect(self.adicionar_presente)
        for w in (self.novo_presente, self.som_presente, b):
            novo.addWidget(w)
        novo.addStretch(1)
        g.addLayout(novo)
        caixa.addWidget(grupo)

        # --- metas de curtidas
        grupo = QGroupBox("Metas de curtidas (TikTok)")
        g = QVBoxLayout(grupo)
        g.addWidget(explicacao("A cada tantas curtidas na live, toca um som. Ex.: 1000 toca quando a live chega a "
                               "1.000, 2.000, 3.000 curtidas..."))
        self.t_metas = tabela(["A cada", "Som", "", ""])
        g.addWidget(self.t_metas)
        novo = QHBoxLayout()
        self.nova_meta = Numero()
        self.nova_meta.setRange(1, 10_000_000)
        self.nova_meta.setValue(1000)
        self.nova_meta.setSuffix(" curtidas")
        self.som_meta = Lista()
        b = QPushButton("Adicionar")
        b.clicked.connect(self.adicionar_meta)
        for w in (self.nova_meta, self.som_meta, b):
            novo.addWidget(w)
        novo.addStretch(1)
        g.addLayout(novo)
        caixa.addWidget(grupo)
        caixa.addStretch(1)

        ponte.config.connect(self.atualizar)
        self.atualizar()

    # --- fazer e avisar
    def fazer(self, funcao, *args):
        try:
            mensagem = funcao(*args)
        except ValueError as e:
            QMessageBox.warning(self, "Não deu", str(e))
            return False
        eventos.log(f"[{mensagem}]")
        return True

    def botao(self, texto, funcao, *args):
        b = QPushButton(texto)
        b.clicked.connect(lambda: self.fazer(funcao, *args))
        return b

    def atualizar(self):
        self.form_sons.atualizar()
        disponiveis = efeitos.sons_disponiveis()
        p = config.PREFIXO
        self.t_sons.setRowCount(len(config.SONS))
        for i, (nome, som) in enumerate(config.SONS.items()):
            self.t_sons.setItem(i, 0, QTableWidgetItem(p + nome))
            arquivo = QTableWidgetItem(som["arquivo"] + ("" if nome in disponiveis else "  (não achei o arquivo)"))
            self.t_sons.setItem(i, 1, arquivo)
            volume = Numero()
            volume.setRange(0, 100)
            volume.setValue(som["volume"])
            volume.setSuffix("%")
            volume.editingFinished.connect(lambda n=nome, v=volume: v.value() != config.SONS.get(n, {}).get("volume")
                                           and self.fazer(efeitos.mudar_som, n, v.value()))
            self.t_sons.setCellWidget(i, 2, volume)
            ligado = QCheckBox()
            ligado.setChecked(som["ligado"])
            ligado.toggled.connect(lambda v, n=nome: self.fazer(efeitos.mudar_som, n, None, v))
            self.t_sons.setCellWidget(i, 3, ligado)
            self.t_sons.setCellWidget(i, 4, self.botao("Tocar", efeitos.tocar, nome))
            apagar = QPushButton("Apagar")
            apagar.clicked.connect(lambda _=False, n=nome: self.apagar_som(n))
            self.t_sons.setCellWidget(i, 5, apagar)
        faltando = efeitos.sons_configurados()[1]
        self.faltando.setText("Sem arquivo: " + "; ".join(faltando) if faltando else "")
        self.faltando.setVisible(bool(faltando))

        nomes = list(config.SONS)
        self.t_presentes.setRowCount(len(config.PRESENTES))
        for i, (presente, som) in enumerate(config.PRESENTES.items()):
            self.t_presentes.setItem(i, 0, QTableWidgetItem(presente))
            escolha = Lista()
            for n in nomes:
                escolha.addItem(p + n, n)
            if som not in nomes:
                escolha.addItem(f"{p}{som} (apagado)", som)
            escolha.setCurrentIndex(escolha.findData(som))
            escolha.activated.connect(lambda j, pr=presente, e=escolha:
                                      self.fazer(efeitos.mudar_presente, pr, e.itemData(j)))
            self.t_presentes.setCellWidget(i, 1, escolha)
            self.t_presentes.setCellWidget(i, 2, self.botao("Testar", efeitos.tocar, som))
            self.t_presentes.setCellWidget(i, 3, self.botao("Tirar", efeitos.tirar_presente, presente))
        vistos = [x for x in reversed(efeitos.presentes_vistos) if not efeitos.presente_configurado(x)]
        texto = self.novo_presente.currentText()
        self.novo_presente.clear()
        self.novo_presente.addItems(vistos)
        self.novo_presente.setEditText(texto)

        self.t_metas.setRowCount(len(config.METAS_CURTIDAS))
        for i, (meta, som) in enumerate(sorted(config.METAS_CURTIDAS.items(), key=lambda x: int(x[0]))):
            self.t_metas.setItem(i, 0, QTableWidgetItem(f"{int(meta):,} curtidas".replace(",", ".")))
            escolha = Lista()
            for n in nomes:
                escolha.addItem(p + n, n)
            if som not in nomes:
                escolha.addItem(f"{p}{som} (apagado)", som)
            escolha.setCurrentIndex(escolha.findData(som))
            escolha.activated.connect(lambda j, m=meta, e=escolha: self.fazer(efeitos.mudar_meta, m, e.itemData(j)))
            self.t_metas.setCellWidget(i, 1, escolha)
            self.t_metas.setCellWidget(i, 2, self.botao("Testar", efeitos.tocar, som))
            self.t_metas.setCellWidget(i, 3, self.botao("Tirar", efeitos.tirar_meta, meta))

        for escolha in (self.som_presente, self.som_meta):
            atual = escolha.currentData()
            escolha.clear()
            for n in nomes:
                escolha.addItem(p + n, n)
            if atual in nomes:
                escolha.setCurrentIndex(escolha.findData(atual))

    def adicionar_som(self):
        arquivo, _ = QFileDialog.getOpenFileName(self, "Escolha o som", "", "Sons (*.mp3 *.wav)")
        if not arquivo:
            return
        sugestao = efeitos.nome_de_som(os.path.splitext(os.path.basename(arquivo))[0])[:20]
        nome, ok = QInputDialog.getText(self, "Nome do som", "Qual comando toca esse som? (sem o "
                                        f"{config.PREFIXO}, ex.: ai)", QLineEdit.Normal, sugestao)
        if ok and nome.strip():
            self.fazer(efeitos.adicionar_som, nome, arquivo)

    def apagar_som(self, nome):
        r = QMessageBox.question(self, "Apagar som", f"Apagar o som {config.PREFIXO}{nome}?\nOs presentes e as "
                                 "metas que tocam ele param de tocar.")
        if r == QMessageBox.Yes:
            self.fazer(efeitos.apagar_som, nome)

    def adicionar_presente(self):
        if self.fazer(efeitos.mudar_presente, self.novo_presente.currentText(), self.som_presente.currentData() or ""):
            self.novo_presente.setEditText("")

    def adicionar_meta(self):
        self.fazer(efeitos.mudar_meta, self.nova_meta.value(), self.som_meta.currentData() or "")
