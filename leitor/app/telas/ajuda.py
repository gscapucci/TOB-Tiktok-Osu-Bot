"""Tela Ajuda: o guia de uso dentro do app. O texto é o mesmo do PDF e fica em leitor/guia.py."""

import re

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QTextBrowser, QVBoxLayout, QWidget

from leitor import guia
from leitor.app import tema

MONO = "font-family:Consolas"
CAIXAS = {"Dica": ("#1E2A3D", "#7CB0FF"), "Atenção": ("#352C1B", "#FFC96B")}  # título -> fundo e cor


def _texto(t: str) -> str:
    """O texto do guia no HTML do Qt, com cada "seção 4" virando um link."""
    t = re.sub(r'<font name="Mono"( color="[^"]*")?[^>]*>(.*?)</font>',
               lambda m: f'<span style="{MONO}; color:{tema.ROSA_CLARO if m[1] else tema.TEXTO}">{m[2]}</span>', t)
    return re.sub(r"seção (\d+)", rf'<a href="secao:\1" style="color:{tema.ROSA_CLARO}">seção \1</a>', t)


def _quadro(conteudo: str, fundo: str, borda: str) -> str:
    return (f'<table width="100%" cellspacing="0" cellpadding="0" style="margin-top:6px; margin-bottom:10px"><tr>'
            f'<td width="3" bgcolor="{borda}"></td>'
            f'<td bgcolor="{fundo}" style="padding:9px 12px">{conteudo}</td></tr></table>')


def _tabela(cabecalho, linhas, larguras) -> str:
    partes = ['<table width="100%" cellspacing="0" cellpadding="7" style="margin-top:4px; margin-bottom:10px"><tr>']
    partes += [f'<td width="{100 * w // sum(larguras)}%" bgcolor="{tema.REALCE}"><b>{_texto(c)}</b></td>'
               for c, w in zip(cabecalho, larguras)]
    partes.append("</tr>")
    for i, celulas in enumerate(linhas):
        fundo = tema.FUNDO if i % 2 else tema.CARTAO
        partes.append("<tr>" + "".join(f'<td bgcolor="{fundo}">{_texto(c)}</td>' for c in celulas) + "</tr>")
    return "".join(partes) + "</table>"


def _passos(lista) -> str:
    return '<table width="100%" cellspacing="0" cellpadding="6">' + "".join(
        f'<tr><td width="26" align="right" style="color:{tema.ROSA_CLARO}; font-size:18px; font-weight:700">{i}</td>'
        f'<td><b>{_texto(titulo)}</b><br/>{_texto(texto)}</td></tr>'
        for i, (titulo, texto) in enumerate(lista, 1)) + "</table>"


def _parte(parte) -> str:
    tipo, *v = parte
    if tipo == "p":
        texto, estilo = _texto(v[0]), v[1]
        if estilo == guia.h2:
            return (f'<p style="margin-top:20px; margin-bottom:6px; font-size:16px; font-weight:600; '
                    f'color:{tema.ROSA_CLARO}"><a name="{v[0]}"></a>{texto}</p>')
        if estilo == guia.sub:
            return f'<p style="color:{tema.APAGADO}; margin-bottom:12px">{texto}</p>'
        if estilo == guia.linha_codigo:
            return _quadro(texto, tema.CAMPO, tema.BORDA)
        return f'<p style="margin-top:4px; margin-bottom:8px">{texto}</p>'
    if tipo == "item":
        return f'<p style="margin-top:0; margin-bottom:6px; margin-left:16px; text-indent:-12px">•&nbsp; {_texto(v[0])}</p>'
    if tipo == "tabela":
        return _tabela(*v)
    if tipo == "caixa":
        fundo, cor = CAIXAS[v[0]]
        return _quadro(f'<span style="color:{cor}; font-weight:600">{v[0]}</span><br/>{_texto(v[1])}', fundo, cor)
    if tipo == "passos":
        return _passos(v[0])
    if tipo == "fala":
        return _quadro(f'<span style="color:{tema.APAGADO}">A voz fala:</span>&nbsp; <i>“{_texto(v[0])}”</i>',
                       "#3A2333", tema.ROSA)
    if tipo == "bloco":
        linhas = "<br/>".join(linha.replace(" ", "&nbsp;") for linha in v[0])
        return _quadro(f'<span style="{MONO}; font-size:12px">{linhas}</span>', tema.CAMPO, tema.BORDA)
    return ""  # espaços e páginas novas são só do PDF


def html_da_secao(titulo: str, partes) -> str:
    return (f'<p style="font-size:20px; font-weight:600; margin-bottom:4px">{titulo}</p>'
            + "".join(_parte(parte) for parte in partes))


def achar(assunto: str):
    """(número da seção na lista, título dentro dela) de um título do guia, ou None."""
    for i, (titulo, partes) in enumerate(guia.secoes()):
        if titulo.split(". ", 1)[1] == assunto:
            return i, ""
        if ("p", assunto, guia.h2) in partes:
            return i, assunto
    return None


class Ajuda(QWidget):
    def __init__(self):
        super().__init__()
        caixa = QVBoxLayout(self)
        caixa.setContentsMargins(0, 0, 12, 0)
        caixa.setSpacing(14)
        caixa.addLayout(tema.cabecalho("Ajuda", "Como configurar e usar o programa. É o mesmo texto do guia em PDF."))

        self.secoes = guia.secoes()
        self.lista = QListWidget()
        self.lista.setObjectName("topicos")
        self.lista.setFixedWidth(224)
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.lista.addItems([titulo for titulo, _ in self.secoes])
        self.texto = QTextBrowser()
        self.texto.setObjectName("guia")
        self.texto.setOpenLinks(False)
        self.texto.anchorClicked.connect(lambda url: self.lista.setCurrentRow(int(url.path()) - 1))
        lado_a_lado = QHBoxLayout()
        lado_a_lado.setSpacing(12)
        lado_a_lado.addWidget(self.lista)
        lado_a_lado.addWidget(self.texto, 1)
        caixa.addLayout(lado_a_lado, 1)

        self.lista.currentRowChanged.connect(lambda i: self.texto.setHtml(html_da_secao(*self.secoes[i])))
        self.lista.setCurrentRow(0)

    def abrir(self, assunto: str):
        """Mostra a parte do guia que tem esse título."""
        secao, dentro = achar(assunto) or (0, "")
        self.lista.setCurrentRow(secao)
        # depois que a tela aparece: antes disso o texto ainda não tem a largura certa, e pararia no lugar errado
        QTimer.singleShot(0, lambda: self.texto.scrollToAnchor(dentro) if dentro
                          else self.texto.verticalScrollBar().setValue(0))
