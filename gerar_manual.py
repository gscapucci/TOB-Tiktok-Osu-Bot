"""
Gera o "Guia de uso - Leitor de Chat.pdf". O texto fica em leitor\\guia.py (o mesmo da tela Ajuda do app).

Uso:
    python gerar_manual.py
    (precisa de: pip install reportlab)
"""
import os
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))
SAIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PASTA, "Guia de uso - Leitor de Chat.pdf")
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

from leitor import guia

F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Segoe", F + "segoeui.ttf"))
pdfmetrics.registerFont(TTFont("Segoe-B", F + "segoeuib.ttf"))
pdfmetrics.registerFont(TTFont("Segoe-SB", F + "seguisb.ttf"))
pdfmetrics.registerFont(TTFont("Segoe-L", F + "segoeuil.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "consola.ttf"))
pdfmetrics.registerFontFamily("Segoe", normal="Segoe", bold="Segoe-B", italic="Segoe", boldItalic="Segoe-B")

ROSA = colors.HexColor("#E0457B")
ROSA_CLARO = colors.HexColor("#FDECF2")
TINTA = colors.HexColor("#1F2330")
CINZA = colors.HexColor("#5B6170")
LINHA = colors.HexColor("#E3E5EA")
FUNDO = colors.HexColor("#F6F7F9")
AZUL_CLARO = colors.HexColor("#EAF2FD")
AZUL = colors.HexColor("#2F6FD0")
AMARELO_CLARO = colors.HexColor("#FFF6E0")
AMARELO = colors.HexColor("#C98A00")

corpo = ParagraphStyle("corpo", fontName="Segoe", fontSize=10.5, leading=15.5, textColor=TINTA, spaceAfter=6)
h1 = ParagraphStyle("h1", fontName="Segoe-B", fontSize=20, leading=25, textColor=TINTA, spaceBefore=4, spaceAfter=4)
h2 = ParagraphStyle("h2", fontName="Segoe-SB", fontSize=13.5, leading=18, textColor=ROSA, spaceBefore=12, spaceAfter=5, keepWithNext=1)
rotulo = ParagraphStyle("rotulo", parent=corpo, keepWithNext=1)
sub = ParagraphStyle("sub", parent=corpo, textColor=CINZA, fontSize=11, leading=16, spaceAfter=10)
cel = ParagraphStyle("cel", parent=corpo, fontSize=9.5, leading=13, spaceAfter=0)
cel_b = ParagraphStyle("cel_b", parent=cel, fontName="Segoe-SB", textColor=colors.white)
item = ParagraphStyle("item", parent=corpo, leftIndent=14, bulletIndent=3, spaceAfter=3)
codigo = ParagraphStyle("codigo", parent=corpo, fontName="Mono", fontSize=9, leading=12.5,
                        backColor=FUNDO, borderPadding=8, leftIndent=8, rightIndent=8, spaceBefore=4, spaceAfter=12)
linha_codigo = ParagraphStyle("linha_codigo", parent=corpo, backColor=FUNDO, borderPadding=6, leftIndent=6)
ESTILOS = {"corpo": corpo, "h1": h1, "h2": h2, "sub": sub, "rotulo": rotulo, "linha_codigo": linha_codigo}
passo_n = ParagraphStyle("passo_n", fontName="Segoe-B", fontSize=15, leading=18, textColor=colors.white,
                         alignment=TA_CENTER)


def p(t, s=corpo):
    return Paragraph(t, s)


def tabela(cab, linhas, larguras):
    dados = [[p(c, cel_b) for c in cab]] + [[p(c, cel) for c in l] for l in linhas]
    t = Table(dados, colWidths=[w * mm for w in larguras], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TINTA),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FUNDO]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINHA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def caixa(titulo, texto, fundo=AZUL_CLARO, cor=AZUL):
    t = Table([[p(f'<font name="Segoe-SB" color="{cor.hexval().replace("0x", "#")}">{titulo}</font><br/>{texto}',
                  ParagraphStyle("cx", parent=corpo, spaceAfter=0))]], colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), fundo), ("LINEBEFORE", (0, 0), (0, -1), 3, cor),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return KeepTogether([Spacer(1, 4), t, Spacer(1, 8)])


def passos(lista):
    linhas = []
    for i, (titulo, texto) in enumerate(lista, 1):
        bolinha = Table([[p(str(i), passo_n)]], colWidths=[9 * mm], rowHeights=[9 * mm])
        bolinha.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ROSA),
                                     ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                     ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                     ("ROUNDEDCORNERS", [4.5 * mm] * 4)]))
        linhas.append([bolinha, p(f"<b>{titulo}</b><br/>{texto}", ParagraphStyle("ps", parent=corpo, spaceAfter=0))])
    t = Table(linhas, colWidths=[13 * mm, 157 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return t


def fala(t):
    """Balão com o que a voz fala."""
    tb = Table([[p(f'<font color="#5B6170">A voz fala:</font>  <i>“{t}”</i>',
                   ParagraphStyle("f", parent=corpo, spaceAfter=0, fontSize=10))]], colWidths=[170 * mm])
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ROSA_CLARO),
                            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("ROUNDEDCORNERS", [3, 3, 3, 3])]))
    return KeepTogether([tb, Spacer(1, 6)])


def capa(c, doc):
    w, h = A4
    c.saveState()
    c.setFillColor(TINTA)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(ROSA)
    c.circle(w - 40 * mm, h - 55 * mm, 70 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#2A2F3F"))
    c.circle(35 * mm, 40 * mm, 45 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Segoe-L", 15)
    c.drawString(25 * mm, 150 * mm, "GUIA DE USO")
    c.setFont("Segoe-B", 44)
    c.drawString(25 * mm, 132 * mm, "Leitor de Chat")
    c.setFont("Segoe", 15)
    c.setFillColor(colors.HexColor("#C9CDD8"))
    c.drawString(25 * mm, 120 * mm, "Chat do TikTok, da Twitch e do YouTube em voz alta,")
    c.drawString(25 * mm, 113 * mm, "comandos, pedidos e integração com o osu!")
    c.setFillColor(ROSA)
    c.rect(25 * mm, 104 * mm, 30 * mm, 1.5 * mm, stroke=0, fill=1)
    c.setFont("Segoe", 10)
    c.setFillColor(colors.HexColor("#8D93A3"))
    c.drawString(25 * mm, 25 * mm, "Janeiro de 2027")
    c.restoreState()


def rodape(c, doc):
    w, h = A4
    c.saveState()
    c.setFont("Segoe", 8.5)
    c.setFillColor(CINZA)
    c.drawString(20 * mm, 12 * mm, "Leitor de Chat — Guia de uso")
    c.drawRightString(w - 20 * mm, 12 * mm, str(doc.page - 1))
    c.setStrokeColor(LINHA)
    c.line(20 * mm, 16 * mm, w - 20 * mm, 16 * mm)
    c.restoreState()


def montar(parte):
    """Uma parte do guia (leitor\\guia.py) desenhada para o PDF."""
    tipo, *v = parte
    if tipo == "p":
        return p(v[0], ESTILOS[v[1]])
    if tipo == "item":
        return Paragraph(v[0], item, bulletText="•")
    if tipo == "tabela":
        return tabela(*v)
    if tipo == "caixa":
        return caixa(*v, AMARELO_CLARO, AMARELO) if v[0] == "Atenção" else caixa(*v)
    if tipo == "passos":
        return passos(v[0])
    if tipo == "fala":
        return fala(v[0])
    if tipo == "bloco":
        return p("<br/>".join(linha.replace(" ", "&nbsp;") for linha in v[0]), codigo)
    if tipo == "espaco":
        return Spacer(1, v[0])
    return PageBreak()


s = [PageBreak(), p("Sumário", h1), Spacer(1, 6),
     tabela(["", "Seção"], [titulo.split(". ", 1) for titulo, _ in guia.secoes()], [12, 158]), PageBreak()]
s += [montar(parte) for parte in guia.s]

doc = SimpleDocTemplate(SAIDA, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                        topMargin=18 * mm, bottomMargin=22 * mm, title="Leitor de Chat — Guia de uso",
                        author="Leitor de Chat", subject="Como usar o Leitor de Chat")
doc.build(s, onFirstPage=capa, onLaterPages=rodape)
print(f"PDF gerado: {SAIDA}")
