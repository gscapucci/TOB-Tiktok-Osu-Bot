"""
Gera o "Guia de uso - Leitor de Chat.pdf" a partir deste script.

Uso:
    python gerar_manual.py
    (precisa de: pip install reportlab)
"""
import os
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))
PROGRAMA = os.path.join(PASTA, "leitor", "nucleo", "config.py")  # os valores padrão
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
passo_n = ParagraphStyle("passo_n", fontName="Segoe-B", fontSize=15, leading=18, textColor=colors.white,
                         alignment=TA_CENTER)


def cmd(t):
    return f'<font name="Mono" color="#B0305E">{t}</font>'


def p(t, s=corpo):
    return Paragraph(t, s)


def itens(lista):
    return [Paragraph(t, item, bulletText="•") for t in lista]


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


def dica(t):
    return caixa("Dica", t)


def atencao(t):
    return caixa("Atenção", t, AMARELO_CLARO, AMARELO)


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
    c.drawString(25 * mm, 25 * mm, "Dezembro de 2026")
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


s = [PageBreak()]

# ---------- Sumário ----------
s += [p("Sumário", h1), Spacer(1, 6)]
secoes = ["O que o app faz", "Primeira vez: preparando tudo", "Passo a passo de cada live",
          "Comandos para o chat", "Comandos de moderação", "Pedidos do chat",
          "osu! ao vivo", "Ligando e desligando funções", "O arquivo config.json", "Arquivos criados pelo app", "Problemas comuns"]
s.append(tabela(["", "Seção"], [[str(i), t] for i, t in enumerate(secoes, 1)], [12, 158]))
s.append(PageBreak())

# ---------- 1 ----------
s += [p("1. O que o app faz", h1),
      p("O <b>Leitor de Chat</b> acompanha a sua live do TikTok, da Twitch e do YouTube e fala em voz alta tudo o que o "
        "chat escreve. O público também pode usar comandos e fazer pedidos. Funciona com <b>qualquer jogo</b>, e "
        "com o osu! tem recursos a mais.", sub)]
s.append(tabela(["Recurso", "O que faz"], [
    ["<b>Leitura do chat</b>", "Fala cada mensagem: “Fulano disse: ...”, com voz natural em português."],
    ["<b>Comandos</b>", f"O chat pode usar {cmd('!np')}, {cmd('!pp')}, {cmd('!top')}, {cmd('!mensagens')} e outros. As respostas são faladas."],
    ["<b>Moderação</b>", f"Você pode silenciar a voz, mudar volume e velocidade e bloquear palavras pelo próprio chat."],
    ["<b>Pedidos</b>", "O chat pede o que quiser (no osu!, mapas), os pedidos entram numa fila e você atende um por um."],
    ["<b>osu! ao vivo</b>", "Anuncia o mapa que você começou e o recorde de PP da live."],
    ["<b>Registro da live</b>", "Planilha com quem entrou, a que horas e quantas mensagens mandou."],
    ["<b>TikTok, Twitch e YouTube</b>", "Lê uma só ou várias ao mesmo tempo, com tudo funcionando igual."],
], [42, 128]))
s.append(dica("O app <b>não escreve</b> no chat da live, ele só lê. Por isso todas as respostas "
              "aos comandos são dadas <b>pela voz</b>."))

# ---------- 2 ----------
s += [p("2. Primeira vez: preparando tudo", h1),
      p("Isso só precisa ser feito uma vez.", sub)]
s.append(passos([
    ("Extraia o zip", "Clique com o botão direito no <b>LeitorChat.zip</b> e escolha <b>Extrair tudo</b>. "
                      "Não abra o programa de dentro do zip, senão ele não consegue salvar arquivos."),
    ("Confira os arquivos", "A pasta <b>LeitorChat</b> deve ter: <b>LeitorChat.exe</b>, "
                            "<b>LEIA-ME.txt</b>, <b>LICENSE</b>, este guia e as pastas <b>tosu</b> e <b>licencas</b> "
                            "(as licenças do tosu e das bibliotecas que o programa usa). "
                            "O <b>config.json</b> aparece sozinho na primeira vez que o programa abre."),
    ("Libere no Windows", "Na primeira vez que abrir o <b>LeitorChat.exe</b>, o Windows "
                          "pode mostrar “O Windows protegeu o computador”. Clique em <b>Mais informações</b> "
                          "e depois em <b>Executar assim mesmo</b>. O firewall também pode pedir permissão para o tosu: permita."),
    ("Diga onde você faz live", "O programa pergunta o seu <b>usuário do TikTok</b> (sem o @), o seu <b>canal da "
                               "Twitch</b> (o que vem depois de twitch.tv/), o seu <b>canal do YouTube</b> (o @) e o <b>jogo</b>. "
                               "Preencha só os que você usa e "
                               "clique em <b>Conectar</b>. Fica guardado, e dá para mudar depois em Configurações."),
    ("Tenha internet", "A voz padrão e a conexão com a live precisam de internet."),
]))
s.append(dica("Não precisa instalar Python nem nada mais. O osu! só é "
              "necessário para os recursos de osu!."))

s.append(p("As telas do programa", h2))
s.append(p("O menu do lado esquerdo tem cinco telas. O que você muda nelas <b>grava sozinho</b> e vale na hora."))
s.append(tabela(["Tela", "O que tem"], [
    ["<b>Ao vivo</b>", "Como estão as conexões, o chat acontecendo e os botões Conectar, Modo de teste, Mudo, Pular esta fala, Pular o que "
                       "falta falar e Testar a voz. Os avisos de erro também aparecem aqui."],
    ["<b>Pedidos</b>", "A fila, os botões para atender, a Janela da fila e as opções dos pedidos."],
    ["<b>Sons e presentes</b>", "Os comandos de som, os presentes que tocam um som e as metas de curtidas."],
    ["<b>Comandos e atalhos</b>", "Os atalhos de teclado, os comandos que você cria e uma chave para ligar e desligar cada comando."],
    ["<b>Configurações</b>", "Suas lives, o jogo, a voz, a leitura do chat e a moderação."],
], [42, 128]))

# ---------- 3 ----------
s += [PageBreak(), p("3. Passo a passo de cada live", h1),
      p("Siga estes passos sempre que for fazer live.", sub)]
s.append(passos([
    ("Abra o LeitorChat.exe", "Ele conecta sozinho na live que ficou guardada. Com o osu! escolhido em Configurações, ele "
                              "também abre o <b>tosu</b>, em segundo plano, sem janela."),
    ("Abra o jogo", "Antes ou depois do programa, tanto faz. No osu!, pode ser o stable ou o lazer."),
    ("Comece a live", "No TikTok, na Twitch ou no YouTube. Pode ser antes ou depois de abrir o programa: se a live ainda não começou, "
                      "ele espera e conecta sozinho."),
    ("Pronto!", "A voz fala “Conectado ao chat da live.” e começa a ler as mensagens. A tela <b>Ao vivo</b> mostra "
                "como está cada conexão."),
]))
s.append(p("Para encerrar", h2))
s.append(p("Feche a janela do programa. Ele salva a planilha da live, sai das lives e fecha o tosu, se foi ele que abriu."))
s.append(dica("Se a conexão com a live cair, a voz avisa “Caiu a conexão com a live. Tentando voltar.” "
              "e o programa volta sozinho (“Voltei a ler o chat da live.”). Não precisa fazer nada."))
s.append(dica("Só um Leitor de Chat pode ficar aberto por vez, senão o chat seria lido duas vezes."))
s.append(atencao("Se aparecer <b>Não achei a live de @fulano</b>, o usuário pode estar errado: troque em "
                 "<b>Configurações</b> e clique em <b>Conectar de novo</b>. Quem nunca fez live também vê essa "
                 "mensagem até começar a primeira."))

s.append(p("Twitch", h2))
s.append(p("O programa também lê o chat da <b>Twitch</b>, sozinho ou junto com as outras, para quem faz live em mais de "
           "um lugar ao mesmo tempo. Preencha o canal (o que vem depois de twitch.tv/) na primeira vez ou em "
           "<b>Configurações</b>, e deixe vazio o que você não usa. Não precisa de conta, senha nem token: o programa só lê o chat."))
s += itens([
    "Tudo funciona igual em todas: voz, comandos, sons, pedidos, presentes e planilha.",
    "Quem é da Twitch aparece como <b>twitch:fulano</b>. O fulano do TikTok e o da Twitch são pessoas "
    f"diferentes. Num comando como {cmd('!mod fulano')}, o nome vale para a plataforma de onde o comando veio; "
    "para outra, escreva <b>twitch:fulano</b>, <b>youtube:fulano</b> ou <b>tiktok:fulano</b>.",
    "Os moderadores do seu canal na Twitch não viram moderadores do programa sozinhos: use "
    f"{cmd('!mod fulano')} no chat da Twitch.",
    "Presentes da Twitch: <b>Bits</b>, <b>Sub</b> (sub e resub) e <b>Sub de presente</b> (seção 4).",
    "Com mais de uma ligada, a tela Ao vivo mostra <b>[Twitch]</b>, <b>[TikTok]</b> ou <b>[YouTube]</b> antes de cada mensagem. Para a "
    f"voz falar também (“Fulano, na Twitch, disse: oi”), use {cmd('!plataforma')} ou ligue em Configurações.",
])

s.append(p("YouTube", h2))
s.append(p("O chat das lives do <b>YouTube</b> também é lido, sozinho ou junto com as outras. Coloque o <b>@</b> do seu canal "
           "(ou o link do canal, não o de um vídeo) na primeira vez ou em <b>Configurações</b>. Não precisa de senha nem "
           "de chave, e o programa acha a live sozinho quando ela começa."))
s += itens([
    "Quem é do YouTube aparece como <b>youtube:fulano</b>, com as mesmas regras da Twitch.",
    "Presentes do YouTube: <b>Super Chat</b>, <b>Super Sticker</b>, <b>Membro</b> e <b>Membro de presente</b> (seção 4).",
    "A live precisa ser <b>pública</b> e ter o <b>chat ligado</b>. Live privada, não listada ou para crianças não funciona.",
    "As mensagens chegam uns 3 segundos depois de escritas.",
])
s.append(atencao("O programa lê o chat pelo site do YouTube, que não é uma forma oficial. Se o YouTube mudar o site, a leitura "
                 "pode parar até sair uma versão nova do programa."))

s.append(p("Como a voz lê o chat", h2))
s += itens([
    "Só são lidas as mensagens escritas <b>depois</b> que o programa abriu. As mais antigas do chat "
    "ficam de fora, e nenhuma mensagem é lida duas vezes, mesmo se a conexão cair e voltar.",
    "Cada mensagem é falada como <b>“Fulano disse: mensagem”</b>.",
    "Links viram a palavra <b>“link”</b>.",
    "Letras repetidas são encurtadas: “kkkkkkkk” vira “kkk”.",
    "Mensagens muito longas são cortadas.",
    "Se o chat estiver rápido demais, a voz pula as mensagens mais antigas para não ficar atrasada.",
])

s.append(p("Servidor da voz", h2))
s.append(p("Em <b>Configurações</b>, na parte <b>Voz</b>, você escolhe quem gera a voz. O botão <b>Testar a voz</b> "
           "fala uma frase com o que está salvo. Se o escolhido falhar, a mensagem sai na voz do Windows."))
s.append(tabela(["Servidor", "Precisa de", "Como é"], [
    ["<b>Microsoft grátis</b> (padrão)", "Nada", "As vozes de sempre (Francisca, Antonio...). Falha de vez em quando: o programa tenta de novo sozinho."],
    ["<b>Piper</b>", "Nada: roda no seu PC", "Nunca dá erro de rede. Leve, mas um pouco robótica. Vozes: faber, cadu e jeff."],
    ["<b>Kokoro</b>", "Nada: roda no seu PC", "Nunca dá erro de rede e soa quase tão natural quanto as da internet, mas usa bastante o processador. Vozes: dora, alex e santa."],
    ["<b>Azure</b>", "A sua chave da Microsoft Azure", "As mesmas vozes do grátis, pelo serviço oficial, que não fica falhando."],
    ["<b>Google</b>, <b>ElevenLabs</b>, <b>OpenAI</b>", "A sua chave", "Vozes de cada serviço, escolhidas em Configurações."],
], [34, 36, 100]))
s.append(dica("O Piper e o Kokoro baixam a voz na primeira vez que são escolhidos (Piper: uns 60 MB por voz; "
              "Kokoro: uns 120 MB), na pasta <b>vozes</b>. Enquanto baixa, sai a voz do Windows. Nos servidores "
              "com chave, a cobrança é na conta dona da chave (todos têm uma cota grátis por mês), e o programa "
              "nunca mostra a chave salva."))

s.append(p("Testando sem live", h2))
s.append(p("Para experimentar a voz, os comandos e as configurações antes da live, clique em <b>Modo de teste</b>, na tela "
           "<b>Ao vivo</b>. O programa não conecta na live: o que você escrever na caixa de baixo entra como mensagem do chat. "
           "Para voltar à live, clique em <b>Desconectar</b> e depois em <b>Conectar</b>."))
s.append(tabela(["Você digita", "O que acontece"], [
    ["oi gente", "Mensagem sua. Você é o dono da live, então os comandos de moderação funcionam."],
    [f"Fulano: {cmd('!top')}", "Mensagem de outra pessoa, chamada Fulano. Bom para testar o que o público vê."],
    ["twitch Fulano: oi", "O mesmo, mas vindo da Twitch (<b>twitch oi</b> é você na Twitch)."],
    ["youtube Fulano: oi", "O mesmo, vindo do YouTube (<b>youtube Fulano: #presente Super Chat</b> também vale)."],
    ["#curtidas 150", "Chegam 150 curtidas, para testar as metas de curtidas."],
    ["#presente Rose", "Você manda uma Rose (<b>Fulano: #presente Rose</b> também vale)."],
], [45, 125]))
s.append(Spacer(1, 6))
s.append(atencao(f"No teste, {cmd('!apelido')} e {cmd('!pedir')} gravam de verdade no apelidos.txt e no "
                 f"pedidos.txt. Depois, use {cmd('!zerarpedidos')} e apague os apelidos de teste. "
                 "A planilha da live não é criada no modo de teste."))

# ---------- 4 ----------
s += [PageBreak(), p("4. Comandos para o chat", h1),
      p(f"Qualquer pessoa da live pode usar. Todo comando começa com {cmd('!')} no início da "
        f"mensagem. Maiúsculas não importam: {cmd('!NP')} funciona igual a {cmd('!np')}. "
        f"Vários comandos têm um atalho mais curto, como {cmd('!msg')} (veja o fim da seção 5).", sub)]
s.append(tabela(["Comando", "O que faz"], [
    [cmd("!comandos"), f"Fala a lista de comandos. {cmd('!ajuda')} faz o mesmo. Para você e os "
                       "moderadores, fala a lista dos comandos de moderação; <b>!comandos chat</b> fala os de "
                       "todo mundo e <b>!comandos todos</b> fala todos."],
    [cmd("!mensagens"), "Quantas mensagens a pessoa mandou nesta live."],
    [cmd("!top"), "As 3 pessoas que mais mandaram mensagem."],
    [cmd("!sons"), "Fala a lista de sons."],
    [cmd("!ai"), "Toca o som <b>ai</b>. Cada som que você cria vira um comando (veja Sons, logo abaixo)."],
    [cmd("!np"), f"<b>Só com o osu!.</b> O mapa do osu! que você está jogando. {cmd('!mapa')} faz o mesmo."],
    [cmd("!pp"), "<b>Só com o osu!.</b> Quanto PP o mapa vale com os mods atuais."],
    [cmd("!rank"), "<b>Só com o osu!.</b> Seu rank global, PP e precisão."],
    [cmd("!recorde"), "<b>Só com o osu!.</b> O recorde de PP desta live."],
    [cmd("!pedir texto"), "Faz um pedido; no osu!, pede um mapa (veja a seção 6)."],
    [cmd("!pedidos"), "Quantos pedidos tem na fila e a posição da pessoa."],
    [cmd("!cancelar"), "Tira da fila o pedido de quem usou o comando, para corrigir um pedido errado."],
], [38, 132]))
s.append(Spacer(1, 8))
s.append(p("Exemplo", h2))
s.append(p(f"<b>Lucas</b> escreve {cmd('!mensagens')}"))
s.append(fala("Lucas, você mandou 12 mensagens nesta live."))
s.append(atencao("Cada pessoa só pode usar <b>um comando a cada 15 segundos</b>. Os comandos a mais "
                 "são ignorados, para ninguém lotar a voz. Você e os moderadores não têm esse limite."))
s.append(p("Comandos personalizados", h2))
s.append(p("Você cria comandos que falam o que você quiser. Por exemplo, com o texto "
           "<b>{nome}, o link do Discord está na bio!</b>, a <b>Ana</b> escreve "
           f"{cmd('!discord')} e a voz responde:"))
s.append(fala("Ana, o link do Discord está na bio!"))
s.append(passos([
    ("Clique em Criar comando", "Fica em <b>Comandos e atalhos</b>, na parte <b>Meus comandos</b>."),
    ("Escreva o nome e o que a voz fala", "O botão <b>Testar</b> fala o texto antes de salvar. Se quiser, escolha um som "
                                          "para tocar antes da fala."),
    ("Escolha quem usa e salve", "Todo mundo, ou só você e os moderadores. Já vale na hora."),
]))
s.append(tabela(["No texto", "Vira"], [
    ["<b>{nome}</b>", "Quem usou o comando."],
    ["<b>{texto}</b>", "O que a pessoa escreveu depois do comando. Ex.: <b>{nome} deu um abraço em {texto}!</b>"],
    ["<b>{contador}</b>", "Quantas vezes o comando já foi usado. Ex.: <b>Já morri {contador} vezes.</b> Continua de uma live "
                          "para a outra; em <b>Editar</b> dá para mudar o número."],
    ["<b>{sorteio:sim|não|talvez}</b>", "Uma das opções, sorteada na hora. Separe as suas com |."],
], [55, 115]))
s.append(dica(f"Num contador como o {cmd('!mortes')}, deixe só você e os moderadores usarem, e ponha o comando numa "
              "tecla (<b>Atalhos de teclado</b>, no fim da seção 5): assim você conta sem sair do jogo."))
s.append(p("Sons", h2))
s.append(p(f"Você cria comandos que tocam um áudio: o som <b>ai</b> toca quando alguém escreve {cmd('!ai')}. "
           "O som entra na fila da voz, então nunca toca por cima de uma fala. Os sons ficam no config.json, "
           "em <b>sons</b> (o comando, o arquivo, o volume e se está ligado), e os arquivos na pasta <b>sons</b>. "
           "Tem dois jeitos de criar:"))
s.append(passos([
    ("Pelo programa", "Em <b>Sons e presentes</b>, clique em <b>Adicionar som</b>, escolha o arquivo (.mp3 ou .wav, até "
                      "5 MB) e escreva o nome do comando. O arquivo é copiado para a pasta sons e já vale. Ali também dá "
                      "para tocar, apagar, ligar e desligar cada som e mudar o volume dele."),
    ("Pelo config.json", "Coloque o arquivo na pasta <b>sons</b> e acrescente uma linha em <b>\"sons\"</b>, "
                         "por exemplo <b>\"zap\": {\"arquivo\": \"zap.mp3\", \"volume\": 40, \"ligado\": true}</b> (seção 9). "
                         "Vale quando o programa abre de novo."),
]))
s.append(dica(f"O programa já vem com 7 sons: {cmd('!ai')}, {cmd('!ban')} e {cmd('!banido')}, {cmd('!cano')} e "
              f"{cmd('!quecano')}, {cmd('!zap')} e {cmd('!fah')}. Os que você acrescentar não vêm no zip, então extrair uma "
              "versão nova por cima não apaga os seus."))
s.append(atencao(f"Depois de um som, os outros esperam <b>10 segundos</b> ({cmd('!esperasom 5')} muda), para o "
                 "chat não virar uma mesa de som. Você e os mods não esperam. No !mudo, os sons não tocam. "
                 f"{cmd('!desligar zap')} desliga um som (e {cmd('!ligar zap')} liga de novo). Um som "
                 "com o nome de um comando do programa (como pedir) fica de fora."))
s.append(p("Presentes", h2))
s.append(p("Um presente da live pode tocar um dos sons: por exemplo, quando alguém manda uma <b>Rose</b>, toca o "
           f"{cmd('!fah')}. Em <b>Sons e presentes</b>, na parte <b>Presentes</b>, escreva o nome do presente, escolha o som e clique "
           "em <b>Adicionar</b>. Ali também dá para trocar o som, testar e tirar. No config.json fica em "
           "<b>presentes</b>, por exemplo <b>\"presentes\": {\"Rose\": \"fah\"}</b>."))
s.append(dica("O nome do presente é o que aparece na tela Ao vivo quando alguém manda um, como "
              "<b>[presente Rose de Fulano]</b>. Os que já chegaram na live aparecem como sugestão. "
              "Maiúsculas e espaços tanto faz."))
s.append(dica("Na Twitch, os presentes se chamam <b>Bits</b> (cada vez que alguém manda bits), <b>Sub</b> (sub e "
              "resub) e <b>Sub de presente</b> (alguém dá subs: o som toca uma vez, e cada sub vale um pedido no "
              "pedido por presente). No YouTube: <b>Super Chat</b>, <b>Super Sticker</b>, <b>Membro</b> (membro novo, ou a "
              "mensagem de quem já é) e <b>Membro de presente</b>."))
s.append(atencao("Numa sequência de presentes (combo), o som toca uma vez, no começo. O som do presente não espera "
                 "os 10 segundos entre sons e toca mesmo com o som desligado (o desligado vale só para o comando "
                 "do chat). No !mudo, e para as pessoas silenciadas, não toca."))
s.append(p("Metas de curtidas", h2))
s.append(p("Só no TikTok. A cada tantas curtidas na live, toca um dos sons: com uma meta de <b>100</b>, toca nas 100, "
           "200, 300 curtidas, e assim por diante. Dá para ter várias metas, cada uma com o seu som, por exemplo o "
           f"{cmd('!ai')} a cada 100 e o {cmd('!fah')} a cada 1000. Em <b>Sons e presentes</b>, na parte <b>Metas de curtidas</b>, "
           "escreva de quantas em quantas curtidas, escolha o som e clique em <b>Adicionar</b>. No config.json fica em "
           "<b>metas_curtidas</b>, por exemplo <b>\"metas_curtidas\": {\"100\": \"ai\"}</b>."))
s.append(dica("Se duas metas baterem juntas (nas 1000 curtidas, a de 100 e a de 1000), toca só a da maior. As curtidas "
              "que a live já tinha quando o programa conectou não contam, e no !mudo não toca."))

# ---------- 5 ----------
s += [PageBreak(), p("5. Comandos de moderação", h1),
      p("Só funcionam para <b>você</b> (o dono da live) e para quem estiver na lista de moderadores. "
        "Se outra pessoa tentar, o comando é ignorado em silêncio.", sub)]
s.append(p("Controlando a live", h2))
s.append(tabela(["Comando", "O que faz"], [
    [cmd("!mudo"), "Para de ler o chat. Os avisos automáticos do osu! e as respostas dos comandos do "
                   f"público (como {cmd('!np')} e {cmd('!top')}) também param, mas os pedidos "
                   "continuam entrando na fila, em silêncio."],
    [cmd("!voltar"), "Volta a ler o chat."],
    [cmd("!pular"), "Corta a mensagem (ou o som) que a voz está falando agora e vai para a próxima. "
                   "O atalho <b>Ctrl+Alt+P</b> faz o mesmo."],
    [cmd("!limpar"), "Apaga as mensagens que estavam esperando para serem lidas."],
    [cmd("!apelido fulano Aninha"), "A voz passa a chamar o usuário fulano de Aninha. O público não pode "
                                    "escolher o próprio apelido, senão a voz falaria qualquer coisa."],
    [cmd("!copiar texto"), "Copia o texto para o seu Ctrl+C. É só dar Ctrl+V onde quiser. É só de você e dos "
                           "moderadores, para ninguém trocar o que você copiou."],
    [cmd("!proximo"), "Atende o próximo pedido (seção 6)."],
    [cmd("!remover 3"), "Tira da fila o pedido da posição 3, sem atender."],
    [cmd("!fecharpedidos"), "Para de aceitar pedidos."],
    [cmd("!abrirpedidos"), "Volta a aceitar pedidos."],
    [cmd("!zerarpedidos"), "Apaga a fila de pedidos inteira."],
], [42, 128]))
s.append(Spacer(1, 4))
s.append(p("Estes valem até fechar o programa, menos o apelido, que fica gravado no <b>apelidos.txt</b> "
           "para as próximas lives (seção 10)."))
s.append(p("Mudando as configurações", h2))
s.append(p("Estes ficam <b>gravados no config.json</b>, como se você tivesse mudado nas telas do "
           "programa. Assim os moderadores conseguem ajustar tudo de qualquer lugar, só pelo chat."))
s.append(tabela(["Comando", "O que faz"], [
    [cmd("!voz antonio"), "Troca a voz: francisca, thalita, antonio, raquel, duarte ou maria (do Windows, "
                          f"funciona sem internet). Com sotaque de gringo: ava, emma, brian, william, vivienne, remy, seraphina, florian, giuseppe ou hyunsu. "
                          f"No Piper: faber, cadu ou jeff. No Kokoro: dora, alex ou santa. Só {cmd('!voz')} fala a lista."],
    [cmd("!velocidade 5"), "Muda a velocidade da voz, de -10 (lenta) a 10 (rápida)."],
    [cmd("!volume 70"), f"Muda o volume, de 0 a 100. {cmd('!volume +10')} e {cmd('!volume -10')} sobem e "
                        "descem a partir do volume de agora."],
    [cmd("!nomes"), "Liga ou desliga o “Fulano disse:” antes das mensagens."],
    [cmd("!plataforma"), "Liga ou desliga a voz falar de onde veio a mensagem: “Fulano, na Twitch, disse:”."],
    [cmd("!bloquear palavra"), "Mensagens com essa palavra deixam de ser lidas. A voz não repete a palavra."],
    [cmd("!desbloquear palavra"), "Volta a ler mensagens com essa palavra."],
    [cmd("!silenciar Fulano"), "A voz para de ler a pessoa e os comandos dela são ignorados. Aceita o nome que "
                               "aparece no chat ou o usuário. A voz não repete quem foi. Não vale para você e os mods."],
    [cmd("!liberar Fulano"), "Tira a pessoa dos silenciados."],
    [cmd("!desligar copiar"), f"Desliga um comando (o nome vai sem o !). {cmd('!ligar copiar')} liga de novo."],
    [cmd("!avisos mapa"), f"Liga ou desliga o aviso de mapa novo. {cmd('!avisos recorde')} faz o mesmo com o "
                          f"aviso de recorde. Só {cmd('!avisos')} fala como estão."],
    [cmd("!espera 10"), "Segundos que cada pessoa espera entre um comando e outro."],
    [cmd("!esperasom 5"), "Segundos entre um som e outro, para o chat todo."],
    [cmd("!tamanho 150"), "Quantas letras de cada mensagem são lidas."],
    [cmd("!fila 10"), "Quantas mensagens podem ficar esperando a voz."],
    [cmd("!limitepedidos 20"), "Quantos pedidos cabem na fila."],
    [cmd("!porpessoa 2"), "Quantos pedidos cada pessoa pode ter na fila (0 = sem limite)."],
    [cmd("!filapedidos"), "Liga ou desliga a fila de pedidos. Só com o osu!: desligada, cada pedido vai direto para o "
                          "seu chat do osu!, sem a voz anunciar (seção 6)."],
    [cmd("!pedidopresente"), "Liga ou desliga o pedido por presente: cada presente vale um pedido (seção 6)."],
], [42, 128]))
s.append(dica(f"Valores fora da faixa usam o limite mais próximo: {cmd('!volume 150')} vira volume 100. "
              f"O {cmd('!ligar')} e o {cmd('!desligar')} não podem ser desligados pelo chat, senão não "
              "daria para religar."))
s.append(p("Só para você", h2))
s.append(tabela(["Comando", "O que faz"], [
    [cmd("!mod usuario"), "Torna alguém moderador (o usuário, sem o @; para outra plataforma, twitch:usuario, youtube:usuario ou tiktok:usuario)."],
    [cmd("!desmod usuario"), "Tira alguém dos moderadores."],
], [42, 128]))
s.append(p("Atalhos", h2))
s.append(p("Os comandos mais compridos também funcionam com um nome curto. O atalho faz exatamente o "
           "mesmo que o comando completo, e quem não pode usar o comando também não pode usar o atalho. "
           "Desligar um comando desliga os atalhos dele junto."))
s.append(tabela(["Atalho", "É o mesmo que", "Quem pode"], [
    [f"{cmd('!ajuda')} {cmd('!cmd')}", cmd("!comandos"), "Todo mundo"],
    [cmd("!mapa"), cmd("!np"), "Todo mundo"],
    [cmd("!rec"), cmd("!recorde"), "Todo mundo"],
    [cmd("!msg"), cmd("!mensagens"), "Todo mundo"],
    [cmd("!ap fulano Aninha"), cmd("!apelido fulano Aninha"), "Você e mods"],
    [cmd("!pula"), cmd("!pular"), "Você e mods"],
    [cmd("!vel 5"), cmd("!velocidade 5"), "Você e mods"],
    [cmd("!vol 70"), cmd("!volume 70"), "Você e mods"],
    [f"{cmd('!bl')} {cmd('!dbl')}", f"{cmd('!bloquear')} {cmd('!desbloquear')}", "Você e mods"],
    [f"{cmd('!prox')} {cmd('!próx')}", cmd("!proximo"), "Você e mods"],
    [f"{cmd('!fechar')} {cmd('!abrir')}", f"{cmd('!fecharpedidos')} {cmd('!abrirpedidos')}", "Você e mods"],
    [cmd("!zerar"), cmd("!zerarpedidos"), "Você e mods"],
    [cmd("!limite 20"), cmd("!limitepedidos 20"), "Você e mods"],
], [50, 80, 40]))
s.append(p("Atalhos de teclado", h2))
s.append(p("Você pode pôr qualquer comando numa tecla. Apertar a tecla faz o mesmo que você mandar o comando "
           "no chat, mesmo com o jogo na frente, sem sair do jogo. Já vêm dois: <b>Ctrl+Alt+N</b> faz o "
           f"{cmd('!proximo')} e <b>Ctrl+Alt+P</b> faz o {cmd('!pular')}."))
s.append(passos([
    ("Abra Comandos e atalhos", "Os atalhos ficam no topo da tela."),
    ("Escolha a tecla", "Clique no campo da tecla e aperte a combinação, sozinha (Pause, F13) ou com Ctrl, Alt e Shift "
                        "(Ctrl+Alt+M)."),
    ("Escolha o comando", f"Escolha na lista ou escreva qualquer comando, com o que vem depois dele "
                          f"({cmd('mudo')}, {cmd('volume +10')}, {cmd('fecharpedidos')}), ou um som ({cmd('ai')})."),
    ("Clique em Adicionar", "Já vale na hora. <b>Tirar</b> apaga o atalho."),
]))
s.append(atencao("O jogo não recebe essas teclas: escolha as que você não usa nele. Se outro programa já usar "
                 "a tecla, a tela Ao vivo avisa. Um comando desligado também não funciona pelo atalho. "
                 "Só no Windows."))
s.append(Spacer(1, 4))
s.append(p("Os moderadores não podem criar outros moderadores: assim, se um deles fizer besteira, não "
           "consegue dar acesso a mais ninguém. O prefixo e o endereço do tosu também "
           "não mudam pelo chat, porque um erro de digitação no meio da live quebraria os comandos."))
s.append(p("Outros jeitos de adicionar moderadores", h2))
s.append(p("Em <b>Configurações</b>, na parte <b>Comandos e moderação</b>: escreva os usuários, sem o @, um por linha, "
           "no campo <b>Moderadores</b>. Vale assim que você sair do campo."))
s.append(p("Ou abra o <b>config.json</b> com o Bloco de Notas, procure a linha <b>moderadores</b> e "
           "coloque os usuários, entre aspas:"))
s.append(p('<font name="Mono">"moderadores": ["usuario1", "usuario2"],</font>',
           ParagraphStyle("code", parent=corpo, backColor=FUNDO, borderPadding=6, leftIndent=6)))
s.append(Spacer(1, 4))
s.append(p("Salve o arquivo e abra o programa de novo. A seção 9 explica o arquivo em detalhes."))

# ---------- 6 ----------
s += [PageBreak(), p("6. Pedidos do chat", h1),
      p("O chat faz pedidos, eles entram numa fila e você atende um de cada vez.", sub)]
s.append(p("Com qualquer jogo", h2))
s.append(p(f"Sem jogo escolhido, o {cmd('!pedir')} aceita qualquer texto: uma música, uma fase, um desafio. O "
           f"{cmd('!proximo')} tira o primeiro da fila e a voz fala quem pediu e o quê."))
s.append(p("Na tela <b>Pedidos</b> você vê a fila e tem os botões <b>Próximo</b>, <b>Remover</b> (clique antes no pedido), "
           "<b>Fechar os pedidos</b> e <b>Zerar a fila</b>. Eles fazem o mesmo que os comandos do chat."))
s.append(p("Mostrando a fila na live", h2))
s.append(passos([
    ("Clique em Janela da fila", "Na tela <b>Pedidos</b>. Abre uma janelinha com a fila em letra grande e "
                                  "como pedir. O texto você troca em <b>Texto da Janela da fila</b>, na mesma tela."),
    ("Capture a janela", "No TikTok LIVE Studio ou no OBS, adicione uma <b>captura de janela</b> e escolha "
                         "<b>Fila de pedidos</b>."),
    ("Ajuste o tamanho", "Arraste na tela da live. A fila se atualiza sozinha e mostra os 8 próximos."),
]))
s.append(dica("Abra a Janela da fila de novo a cada live. Ela pode ficar atrás de outras janelas, mas não minimizada."))
s.append(p("Com o osu!: pedidos de mapas", h2))
s.append(p("Em <b>Configurações</b>, na parte <b>Jogo</b>, escolha <b>osu!</b>. A partir daí os pedidos são mapas."))
s.append(p("Como o chat pede", h2))
s += itens([
    f"Pelo link: {cmd('!pedir https://osu.ppy.sh/beatmapsets/...')}",
    f"Pelo nome: {cmd('!pedir Freedom Dive')}. Útil porque o TikTok costuma bloquear links no chat. "
    "A busca mostra mapas de qualquer status, ranqueados ou não.",
    f"Pelo código do set: {cmd('!pedir 123456')}. É o número depois de <b>beatmapsets/</b> no link "
    f"({cmd('!pedir s123456')} faz o mesmo).",
    f"Por uma dificuldade específica: {cmd('!pedir d1234567')}. É o número depois de <b>#osu/</b> no link, "
    f"com um <b>d</b> ou um <b>b</b> na frente ({cmd('!pedir b1234567')} faz o mesmo).",
])
s.append(fala("Pedido de Caio anotado, posição 3."))
s.append(p("Como você abre os mapas", h2))
s.append(passos([
    (f"Escreva {cmd('!proximo')} no chat", "A voz fala de quem é o pedido. Se você configurou o chat do osu! "
                                           "(veja abaixo), o pedido chega numa mensagem sua para você mesmo, "
                                           "dentro do jogo. Se não, abre no navegador."),
    ("Ou aperte Ctrl+Alt+N", "Faz o mesmo que o !proximo, sem sair do jogo, e já vem ligado. Para trocar a "
                              "tecla, ou pôr outros comandos em teclas, veja <b>Atalhos de teclado</b>, no fim "
                              "da seção 5."),
    ("Abra o mapa", "No chat do osu!, clique no pedido: pedido com link abre o mapa <b>direto no jogo</b>. "
                    "Pedido com nome abre a busca do site do osu! no navegador."),
    ("Baixe, se precisar", "Pelo navegador, você precisa estar logado no site. No lazer, dê dois cliques no "
                           "arquivo <b>.osz</b> baixado."),
]))
s.append(p("Mandando os pedidos para o chat do osu!", h2))
s.append(passos([
    ("Pegue a senha de IRC", "No site do osu!, clique no seu avatar, <b>Configurações</b>, e role até "
                             "<b>Legacy API</b>, parte <b>IRC</b>. Ela <b>não é</b> a senha da sua conta."),
    ("Coloque no programa", "Em <b>Configurações</b>, na parte <b>Jogo</b>, preencha o seu nome no osu! e a "
                            "<b>senha de IRC</b>. Também dá para pôr no config.json (seção 9)."),
    ("Pronto", f"O próximo {cmd('!proximo')} já chega no seu chat do osu!."),
]))
s.append(atencao("Não mostre a senha de IRC na live: com ela, qualquer um escreve no chat do osu! "
                 "no seu nome. Por isso o programa nunca mostra a senha salva: o campo fica em "
                 "branco e só precisa ser preenchido para trocar. Se ela vazar, "
                 "gere outra no site do osu!."))
s.append(dica("Se a senha estiver errada ou o osu! não responder, a tela Ao vivo avisa e o "
              "pedido abre no navegador, como antes."))
s.append(p("Regras da fila", h2))
s += itens([
    f"Cada pessoa pode ter <b>um pedido por vez</b> na fila. Para deixar mais, use {cmd('!porpessoa 3')} "
    "(0 = sem limite). Você e os moderadores não têm esse limite.",
    f"Errou? {cmd('!cancelar')} tira o pedido (com mais de um, o mais recente), e dá para "
    f"pedir de novo. Você e os moderadores tiram qualquer um com {cmd('!remover 3')} (a posição na fila).",
    f"A fila aceita até <b>30 pedidos</b>. Você ou um moderador pode mudar com {cmd('!limitepedidos 20')}.",
    "A fila aparece no arquivo <b>pedidos.txt</b>, atualizado na hora. Dá para deixar aberto durante a live.",
    "A fila <b>zera</b> quando o programa é fechado.",
])
s.append(p("Pedir só com presente", h2))
s.append(p(f"Vem desligado. Com {cmd('!pedidopresente')} (você ou um moderador), a caixinha <b>Pedir só com "
           "presente</b> da tela Pedidos ou <b>pedir_com_presente</b> no config.json, cada presente que a pessoa manda "
           f"vale <b>um pedido</b>. Quem usa o {cmd('!pedir')} sem ter mandado presente ouve como fazer."))
s += itens([
    "Numa sequência, cada presente conta: 5 rosas valem 5 pedidos. O limite de pedidos por pessoa continua "
    "valendo, então ela pede um, espera ser atendida e pede o próximo.",
    f"Se o pedido sair da fila sem ser atendido ({cmd('!cancelar')}, {cmd('!remover')} ou {cmd('!zerarpedidos')}), "
    "a pessoa pode pedir de novo.",
    f"O {cmd('!pedidos')} fala quantos a pessoa ainda pode pedir. Isso fica guardado no arquivo "
    "<b>pedidos_por_presente.json</b>, mesmo fechando o programa ou numa outra live. O pedido que ainda estava na "
    "fila quando o programa fechou também volta: a pessoa pode pedir de novo.",
    "Com <b>Lives até ir para o geral</b> na tela Pedidos (<b>presente_geral_lives</b>), quem passa esse número de lives "
    f"sem pedir tem os pedidos mandados para o <b>geral</b>: qualquer um usa com o {cmd('!pedir')}. A live em que o "
    "presente chegou não conta, e fazer um pedido recomeça a contagem. Vem 0: nunca vão.",
    "Só contam os presentes que chegam com a opção ligada. Você e os moderadores pedem sem presente.",
])
s.append(p("Sem fila: pedidos direto no osu!", h2))
s.append(p("Só com o osu! escolhido."))
s.append(p(f"Com {cmd('!filapedidos')} (você ou um moderador), a fila é desligada: cada {cmd('!pedir')} vai "
           "<b>na hora</b> para o seu chat do osu!, e a voz <b>não anuncia</b> os pedidos. Não tem limite de "
           f"um pedido por pessoa nem de tamanho, mas o {cmd('!fecharpedidos')}, as palavras bloqueadas e os "
           f"15 segundos entre comandos continuam valendo. {cmd('!filapedidos')} de novo liga a fila. "
           "Fica gravado (opção <b>fila_pedidos</b>)."))
s.append(atencao("Sem fila, os pedidos só aparecem se o chat do osu! estiver configurado (veja acima). "
                 f"Se o envio falhar, a voz avisa e o pedido fica guardado na fila, para sair com o {cmd('!proximo')}: "
                 "o navegador não abre sozinho no meio da partida."))

# ---------- 7 ----------
s += [PageBreak(), p("7. osu! ao vivo", h1),
      p("Escolha <b>osu!</b> em Configurações, na parte Jogo. Estes recursos precisam do <b>tosu</b> aberto junto com o osu! (o programa abre ele sozinho). "
        "Se o tosu estiver fechado, "
        "o chat funciona normal e estes comandos respondem “Não consegui ver o osu agora.”", sub)]
s.append(p("Comandos", h2))
s.append(p(f"{cmd('!np')} — mapa atual"))
s.append(fala("Agora: Rhapsody - Emerald Sword, dificuldade Paladin, 6,5 estrelas, com HD DT."))
s.append(p(f"{cmd('!pp')} — PP do SS com os mods selecionados"))
s.append(fala("SS com HD DT HR vale 1.773 PP. Com 98 por cento, 1.630, e com 95, 1.471."))
s.append(p(f"{cmd('!rank')} — seu perfil"))
s.append(fala("capucci está em número 124.519 no mundo, com 4.796 PP e 97,36 por cento de precisão."))
s.append(p(f"{cmd('!recorde')} — melhor jogada da live"))
s.append(fala("O recorde da live é 513 PP em Chronostasis, com HD DT."))
s.append(dica(f"O {cmd('!pp')} acompanha os mods na hora: trocou os mods na lista de músicas, "
              f"o próximo {cmd('!pp')} já usa os novos."))
s.append(p("Avisos automáticos", h2))
s.append(tabela(["Aviso", "Quando acontece"], [
    ["<b>Mapa novo</b><br/><i>“Agora: Artista - Música, dificuldade X, 5,6 estrelas.”</i>",
     "Quando você <b>começa a jogar</b> um mapa diferente do anterior. Não fala enquanto você só navega pela lista de músicas."],
    ["<b>Recorde da live</b><br/><i>“Novo recorde da live! 513 PP em Chronostasis, com HD DT.”</i>",
     "Quando você <b>passa</b> um mapa com mais PP que todas as jogadas anteriores da live. Fail não conta."],
], [85, 85]))
s.append(Spacer(1, 6))
s.append(p("O recorde começa do zero toda vez que o programa é aberto."))
s.append(dica("Para conferir se o tosu está funcionando, abra <b>http://127.0.0.1:24050</b> no navegador "
              "com o osu! aberto."))

# ---------- 8 ----------
s += [PageBreak(), p("8. Ligando e desligando funções", h1),
      p("Existem três jeitos: pelas telas do programa; pelo chat, durante a live (seção 5); ou "
        "editando o config.json à mão. Os dois primeiros valem na hora e ficam gravados.", sub)]
s.append(p("Pelas telas do programa (o jeito mais fácil)", h2))
s.append(passos([
    ("Escolha a tela no menu", "Quase tudo fica em <b>Configurações</b>. As opções dos pedidos ficam em <b>Pedidos</b>, os "
                               "sons em <b>Sons e presentes</b> e os comandos em <b>Comandos e atalhos</b>."),
    ("Mude o que quiser", "Cada opção tem a explicação do que faz. Não tem botão Salvar: grava sozinho quando você termina "
                          "de mexer e vale <b>na hora</b>."),
    ("Trocou de live?", "Depois de mudar o usuário do TikTok ou o canal da Twitch ou do YouTube, clique em <b>Conectar de novo</b>."),
]))
s.append(p("Pelo config.json", h2))
s.append(p("Abra o <b>config.json</b> (na pasta do programa) com o Bloco de Notas, mude o que quiser, "
           "<b>salve e abra o programa de novo</b>. A seção 9 explica cada opção. Regras para editar:"))
s += itens([
    "<b>true</b> = ligado, <b>false</b> = desligado (tudo minúsculo).",
    "Textos ficam entre aspas duplas: <b>\"assim\"</b>.",
    "Listas ficam entre colchetes: <b>[\"copiar\", \"top\"]</b>.",
    "Uma <b>vírgula</b> no fim de cada linha, menos na última.",
    "Para desligar um comando, coloque o nome dele, sem o !, em <b>comandos_desativados</b>. "
    "Ele passa a ser ignorado em silêncio e some do !comandos.",
])
s.append(Spacer(1, 4))
s.append(atencao("Se o arquivo tiver algum erro de digitação, o programa avisa <b>a linha do problema</b> "
                 "ao abrir e usa as configurações padrão, sem fechar. Se apagar o config.json, ele cria um novo."))
s.append(p("Resumo", h2))
s.append(p("Tudo o que está na coluna “No config.json” também pode ser mudado nas telas do programa. "
           "Os comandos de chat que mudam uma configuração também gravam no config.json."))
s.append(tabela(["Função", "Durante a live", "No config.json"], [
    ["Ler o chat", f"{cmd('!mudo')} / {cmd('!voltar')}", "—"],
    ["“Fulano disse:”", cmd("!nomes"), '"ler_nome": true / false'],
    ["De onde veio (TikTok, Twitch, YouTube)", cmd("!plataforma"), '"ler_plataforma": true / false'],
    ["Velocidade da voz", cmd("!velocidade 5"), '"velocidade": 5'],
    ["Volume", cmd("!volume 70"), '"volume": 70'],
    ["Palavras bloqueadas", f"{cmd('!bloquear')} / {cmd('!desbloquear')}", '"palavras_bloqueadas": ["palavra"]'],
    ["Pessoas silenciadas", f"{cmd('!silenciar')} / {cmd('!liberar')}", '"usuarios_silenciados": ["usuario"]'],
    ["Qualquer comando", f"{cmd('!desligar')} / {cmd('!ligar')}", '"comandos_desativados": ["copiar"]'],
    ["Aceitar pedidos", f"{cmd('!fecharpedidos')} / {cmd('!abrirpedidos')}", "—"],
    ["Fila de pedidos", cmd("!filapedidos"), '"fila_pedidos": true / false'],
    ["Pedir só com presente", cmd("!pedidopresente"), '"pedir_com_presente": true / false'],
    ["Atalhos de teclado", "—", '"atalhos": {"ctrl+alt+n": "proximo"}'],
    ["Comandos personalizados", f"{cmd('!ligar')} / {cmd('!desligar')}", '"meus_comandos" (seção 9)'],
    ["Aviso de mapa novo", cmd("!avisos mapa"), '"avisar_mapa": true / false'],
    ["Aviso de recorde", cmd("!avisos recorde"), '"avisar_recorde": true / false'],
    ["Moderadores", f"{cmd('!mod')} / {cmd('!desmod')} (só você)", '"moderadores": ["usuario"]'],
    ["Tempo entre comandos", cmd("!espera 15"), '"espera_comando": 15'],
    ["Tempo entre sons", cmd("!esperasom 10"), '"espera_som": 10'],
    ["Tamanho das mensagens", cmd("!tamanho 200"), '"tamanho_maximo": 200'],
    ["Fila de fala", cmd("!fila 15"), '"fila_maxima": 15'],
    ["Tamanho da fila de pedidos", cmd("!limitepedidos 30"), '"pedidos_maximos": 30'],
    ["Pedidos por pessoa", cmd("!porpessoa 1"), '"pedidos_por_pessoa": 1'],
    ["Voz", cmd("!voz francisca"), '"voz": "pt-BR-FranciscaNeural"'],
    ["Jogo", "—", '"jogo": "nenhum" ou "osu"'],
], [45, 50, 75]))

# ---------- 9 (config.json) ----------
import ast as _ast
import json as _json


def padroes() -> dict:
    """Os valores padrão, lidos do leitor\\nucleo\\config.py (o config.json é de quem usa, não serve de padrão)."""
    arvore = _ast.parse(open(PROGRAMA, encoding="utf-8").read())
    valores, ordem = {}, []
    for no in arvore.body:
        if isinstance(no, _ast.Assign) and isinstance(no.targets[0], _ast.Name):
            nome = no.targets[0].id
            if nome == "OPCOES":  # a ordem das opções, igual à do config.json que o programa grava
                ordem = [c.value for c in _ast.walk(no.value) if isinstance(c, _ast.Constant)
                         and isinstance(c.value, str) and c.value.isupper()]
            else:
                try:
                    valores[nome] = _ast.literal_eval(no.value)
                except ValueError:
                    pass
    return {nome.lower(): valores[nome] for nome in ordem}


_cfg = padroes()
_completo = dict(_cfg)
_cfg.update(_cfg["jogos"]["osu"])  # para a tabela das opções do osu!
codigo = ParagraphStyle("codigo", parent=corpo, fontName="Mono", fontSize=9, leading=12.5,
                        backColor=FUNDO, borderPadding=8, leftIndent=8, rightIndent=8, spaceBefore=4, spaceAfter=12)


def bloco(linhas):
    return p("<br/>".join(l.replace(" ", "&nbsp;") for l in linhas), codigo)


def j(v):
    return _json.dumps(v, ensure_ascii=False)


def opcoes(linhas):
    return tabela(["Opção", "Padrão", "O que faz"],
                  [[f'<font name="Mono" size="8.5">{n}</font>',
                    PADRAO_TEXTO[n] if n in PADRAO_TEXTO else f'<font name="Mono" size="8.5">{j(_cfg[n])}</font>', t]
                   for n, t in linhas], [42, 44, 84])


# valores longos demais para a coluna: descritos em palavras
PADRAO_TEXTO = {"tosu_url": "<i>o endereço padrão do tosu</i>", "sons": "<i>os 7 sons padrão</i>",
                "chave_... / voz_...": "<i>chaves vazias e uma voz de cada servidor</i>"}


s += [PageBreak(), p("9. O arquivo config.json", h1),
      p("O <b>config.json</b> guarda todas as configurações do app. Ele fica na mesma pasta do "
        "LeitorChat.exe e é lido <b>toda vez que o programa abre</b>. Ele não vem no zip: o programa "
        "cria na primeira vez, e por isso uma versão nova extraída por cima não apaga as suas configurações.", sub)]
s.append(p("Como mudar uma configuração", h2))
s.append(passos([
    ("Feche o LeitorChat", "As mudanças só valem quando o programa abre."),
    ("Abra o config.json", "Clique com o botão direito no arquivo, <b>Abrir com</b> e <b>Bloco de Notas</b>."),
    ("Mude o valor e salve", "Troque só o valor, do lado direito dos dois-pontos. Salve com <b>Ctrl+S</b>."),
    ("Abra o LeitorChat de novo", "Se tiver algum erro no arquivo, ele avisa logo ao abrir."),
]))
s.append(dica("Pelas telas do programa (seção 8) não precisa fechar nada nem se preocupar "
              "com vírgulas e aspas: ele grava o config.json certinho para você."))
s.append(p("O arquivo completo", h2))
s.append(p("É assim que ele vem, com os valores padrão:"))
s.append(bloco(_json.dumps(_completo, ensure_ascii=False, indent=2).splitlines()))
s.append(p("Cada linha tem o <b>nome da opção</b> entre aspas, dois-pontos e o <b>valor</b>. "
           "Os nomes nunca mudam; você só mexe nos valores."))

s.append(PageBreak())
s.append(p("Regras do formato", h2))
s.append(tabela(["Tipo de valor", "Como escrever", "Exemplo"], [
    ["<b>Texto</b>", "Entre aspas duplas", '<font name="Mono">"windows"</font>'],
    ["<b>Número</b>", "Sem aspas e sem vírgula decimal", '<font name="Mono">80</font>'],
    ["<b>Ligado / desligado</b>", "<b>true</b> ou <b>false</b>, tudo minúsculo e sem aspas", '<font name="Mono">true</font>'],
    ["<b>Lista</b>", "Entre colchetes, itens entre aspas e separados por vírgula", '<font name="Mono">["ana", "caio"]</font>'],
    ["<b>Lista vazia</b>", "Só os colchetes", '<font name="Mono">[]</font>'],
], [40, 75, 55]))
s.append(Spacer(1, 6))
s += itens([
    "Cada linha termina com <b>vírgula</b>, <b>menos a última</b> antes do <b>}</b>.",
    "O arquivo começa com <b>{</b> e termina com <b>}</b>.",
    "Não dá para escrever comentários ou anotações no arquivo.",
    "Não precisa ter todas as opções: as que faltarem usam o valor padrão.",
])

s.append(p("Todas as opções", h2))
s.append(p("<b>Live</b>", rotulo))
s.append(opcoes([
    ("tiktok_usuario", "Seu usuário do TikTok, sem o @. É guardado na primeira vez que o programa abre."),
    ("twitch_canal", "Seu canal da Twitch, o que vem depois de twitch.tv/. Vazio: sem Twitch."),
    ("youtube_canal", "O @ do seu canal do YouTube, ou o link do canal. Vazio: sem YouTube."),
]))
s.append(Spacer(1, 8))
s.append(p("<b>Voz e leitura do chat</b>", rotulo))
s.append(opcoes([
    ("voz", "Qual voz fala. Opções: <b>\"pt-BR-FranciscaNeural\"</b> (feminina), "
            "<b>\"pt-BR-ThalitaMultilingualNeural\"</b> (feminina), <b>\"pt-BR-AntonioNeural\"</b> (masculina), "
            "<b>\"pt-PT-RaquelNeural\"</b> (Portugal, feminina), <b>\"pt-PT-DuarteNeural\"</b> (Portugal, masculina) "
            "ou <b>\"windows\"</b> (voz do Windows, funciona sem internet). Também há vozes de outros países que falam "
            "português com sotaque, como <b>\"en-US-AvaMultilingualNeural\"</b> e <b>\"it-IT-GiuseppeMultilingualNeural\"</b> "
            "(a lista completa aparece em Configurações)."),
    ("servidor_voz", "Quem gera a voz: <b>\"gratis\"</b> (padrão), <b>\"piper\"</b>, <b>\"kokoro\"</b>, "
                     "<b>\"azure\"</b>, <b>\"google\"</b>, <b>\"elevenlabs\"</b> ou <b>\"openai\"</b>."),
    ("voz_piper", "A voz do Piper: <b>\"faber\"</b>, <b>\"cadu\"</b> ou <b>\"jeff\"</b>."),
    ("voz_kokoro", "A voz do Kokoro: <b>\"pf_dora\"</b> (feminina), <b>\"pm_alex\"</b> ou <b>\"pm_santa\"</b> (masculinas)."),
    ("chave_... / voz_...", "A chave e a voz de cada servidor pago: <b>chave_azure</b> e <b>regiao_azure</b>, "
                            "<b>chave_google</b> e <b>voz_google</b>, <b>chave_elevenlabs</b> e <b>voz_elevenlabs</b> (o Voice ID), "
                            "<b>chave_openai</b> e <b>voz_openai</b>. Mais fácil em Configurações, que explica onde pegar cada chave."),
    ("velocidade", "Velocidade da voz, de <b>-10</b> (bem lenta) a <b>10</b> (bem rápida)."),
    ("volume", "Volume da voz, de <b>0</b> a <b>100</b>."),
    ("ler_nome", "<b>true</b>: fala “Fulano disse: mensagem”. <b>false</b>: fala só a mensagem."),
    ("ler_plataforma", "<b>true</b>: fala de onde veio a mensagem, “Fulano, na Twitch, disse: mensagem”."),
    ("tamanho_maximo", "Quantos caracteres de cada mensagem são lidos. O resto é cortado."),
    ("fila_maxima", "Quantas mensagens podem ficar esperando a voz. Se o chat passar disso, "
                    "as mais antigas são puladas, para a voz não ficar atrasada."),
    ("palavras_bloqueadas", "Mensagens com qualquer uma dessas palavras não são lidas. "
                            "Se o nome da pessoa tiver uma delas, a voz fala “Alguém”. "
                            "Ex.: <b>[\"spam\", \"feio\"]</b>."),
    ("usuarios_silenciados", "Usuários, sem @ (os da Twitch como twitch:fulano e os do YouTube como youtube:fulano), que a voz não lê e cujos comandos são ignorados."),
]))
s.append(Spacer(1, 8))
s.append(p("<b>Comandos</b>", rotulo))
s.append(opcoes([
    ("prefixo", "O símbolo que marca um comando no começo da mensagem."),
    ("moderadores", "Usuários, sem o @ (os da Twitch como twitch:fulano e os do YouTube como youtube:fulano), que podem usar os comandos de moderação. "
                    "Você, o dono da live, já pode sempre. Ex.: <b>[\"ana\", \"caio\"]</b>."),
    ("espera_comando", "Segundos que cada pessoa espera entre um comando e outro (anti-spam). "
                       "Não vale para você e os moderadores."),
    ("espera_som", "Segundos entre um som e outro, para o chat todo. Não vale para você e os moderadores."),
    ("sons", "Os comandos de som: o comando, sem o !, o arquivo da pasta sons, o volume do som, de 0 a 100 "
             "(uma parte do volume geral: 100 = igual à voz), e se ele está ligado (true ou false). "
             "Ex.: <b>{\"zap\": {\"arquivo\": \"zap.mp3\", \"volume\": 40, \"ligado\": true}}</b>. "
             "Mais fácil no programa, em Sons e presentes."),
    ("meus_comandos", "Os comandos que você criou: o texto que a voz fala, um som, se é só para os mods e se está "
                      "ligado. Ex.: <b>{\"oi\": {\"texto\": \"Oi, {nome}!\", \"som\": \"\", \"so_mods\": false, "
                      "\"ligado\": true}}</b>. Mais fácil no programa, em Comandos e atalhos."),
    ("presentes", "Qual som toca quando alguém manda cada presente: o nome do presente e o som, sem o !. "
                  "Ex.: <b>{\"Rose\": \"fah\"}</b>. Mais fácil no programa, em Sons e presentes."),
    ("metas_curtidas", "Só no TikTok: qual som toca a cada tantas curtidas na live. "
                       "Ex.: <b>{\"100\": \"ai\"}</b>. Mais fácil no programa, em Sons e presentes."),
    ("comandos_desativados", "Comandos desligados, sem o !. Eles passam a ser ignorados em silêncio "
                             "e saem do !comandos. Ex.: <b>[\"copiar\", \"top\"]</b>."),
]))
s.append(Spacer(1, 8))
s.append(p("<b>Pedidos, atalhos e jogo</b>", rotulo))
s.append(opcoes([
    ("texto_fila", "O texto em destaque na Janela da fila. Vazio = o do jogo escolhido."),
    ("pedidos_maximos", "Quantos pedidos cabem na fila. Quando enche, o !pedir responde que a fila está cheia."),
    ("pedidos_por_pessoa", "Quantos pedidos cada pessoa pode ter na fila ao mesmo tempo. <b>0</b> = sem limite. "
                           "Não vale para você e os moderadores."),
    ("fila_pedidos", "<b>true</b>: os pedidos entram na fila e você atende com o !proximo. <b>false</b> (só com o osu!): cada "
                     "pedido vai direto para o seu chat do osu!, sem a voz anunciar."),
    ("pedir_com_presente", "<b>true</b>: cada presente que a pessoa manda vale um !pedir. Não vale para você "
                           "e os moderadores."),
    ("presente_geral_lives", "Depois de quantas lives sem a pessoa pedir os pedidos dela vão para o geral, e qualquer "
                             "um usa com o !pedir. <b>0</b> = nunca."),
    ("atalhos", "Teclas que fazem o mesmo que um comando no chat, mesmo com o jogo na frente: "
                "<b>{\"tecla\": \"comando\"}</b>. Vem <b>{\"ctrl+alt+n\": \"proximo\", \"ctrl+alt+p\": \"pular\"}</b>; ex.: "
                "<b>\"ctrl+alt+m\": \"mudo\"</b>, <b>\"ctrl+alt+cima\": \"volume +10\"</b>, <b>\"ctrl+alt+a\": \"ai\"</b>. "
                "O jogo não recebe essas teclas: escolha as que você não usa nele. Só no Windows."),
    ("jogo", "<b>\"nenhum\"</b>: qualquer jogo. <b>\"osu\"</b>: liga os recursos do osu!."),
]))
s.append(Spacer(1, 8))
s.append(p("<b>osu!</b> (ficam dentro de <b>\"jogos\"</b>, em <b>\"osu\"</b>)", rotulo))
s.append(opcoes([
    ("avisar_mapa", "<b>true</b>: a voz anuncia quando você começa a jogar um mapa novo."),
    ("avisar_recorde", "<b>true</b>: a voz anuncia quando você bate o recorde de PP da live."),
    ("tosu_url", "Endereço onde o app busca os dados do tosu: <b>http://127.0.0.1:24050/json/v2</b>. "
                 "Só mude se você trocou a porta nas configurações do tosu."),
    ("abrir_painel_tosu", "<b>true</b>: abre o painel do tosu no navegador quando o programa abre o tosu. "
                          "Vale da próxima vez que o programa abrir."),
    ("osu_usuario", "Seu nome no osu!. Com ele e a senha de IRC, o !proximo manda o pedido no seu chat "
                    "do osu! (seção 6)."),
    ("osu_irc_senha", "A senha de IRC do osu! (Configurações, Legacy API, no site). <b>Não é</b> a senha "
                      "da conta. Vazio: o !proximo abre no navegador."),
]))
s.append(p("Exemplos prontos", h2))
s.append(p("Copie só as linhas que interessam para dentro do seu config.json, trocando os valores "
           "que já estão lá. Lembre da vírgula no fim de cada linha, menos na última."))
s.append(p("<b>Voz masculina, um pouco mais rápida e mais baixa</b>", rotulo))
s.append(bloco(['"voz": "pt-BR-AntonioNeural",', '"velocidade": 3,', '"volume": 70,']))
s.append(p("<b>Ler só a mensagem, sem o nome de quem mandou</b>", rotulo))
s.append(bloco(['"ler_nome": false,']))
s.append(p("<b>Dois moderadores e sem o !copiar</b>", rotulo))
s.append(bloco(['"moderadores": ["ana", "caio"],', '"comandos_desativados": ["copiar"],']))
s.append(p("<b>Só ler o chat, sem pedidos</b>", rotulo))
s.append(bloco(['"jogo": "nenhum",', '"comandos_desativados": ["pedir", "pedidos", "cancelar", "remover", "proximo",',
                '                         "fecharpedidos", "abrirpedidos", "zerarpedidos"],']))

s.append(p("Avisos ao abrir o programa", h2))
s.append(p("Se algo estiver errado no config.json, o programa mostra um aviso com <b>***</b> na tela Ao vivo "
           "e continua funcionando:"))
s.append(tabela(["O aviso diz", "O que aconteceu", "O que fazer"], [
    ["ERRO no config.json, perto da linha X",
     "O arquivo tem um erro de formato. O programa usa <b>todas</b> as configurações padrão.",
     "Veja a linha indicada e a de cima: falta ou sobra vírgula? true/false com maiúscula? Aspas faltando?"],
    ["não conheço a opção \"...\"", "Um nome de opção está escrito errado. Só essa linha é ignorada.",
     "Corrija o nome, comparando com a lista de opções."],
    ["\"...\" deveria ser ...", "O valor é do tipo errado, como um texto onde devia ter número. "
                              "Só essa opção usa o padrão.", "Corrija o valor seguindo as regras do formato."],
    ["\"...\" vai de X a Y", "O número passou do limite, como um volume 150. O programa usa o limite mais próximo.",
     "Coloque um número dentro da faixa."],
    ["\"prefixo\" não pode ficar vazio", "Sem prefixo, qualquer mensagem viraria comando. Fica o anterior.",
     "Coloque um símbolo, como <b>\"!\"</b>."],
], [48, 62, 60]))
s.append(Spacer(1, 6))
s.append(dica("Se bagunçar o arquivo e quiser começar de novo, <b>apague o config.json</b>. "
              "Na próxima vez que abrir, o programa cria um novo com os valores padrão."))

# ---------- 10 ----------
s += [PageBreak(), p("10. Arquivos criados pelo app", h1),
      p("Todos ficam na mesma pasta do programa.", sub)]
s.append(tabela(["Arquivo", "O que tem"], [
    ["<b>registros\\live_DATA_HORA.csv</b>", "Planilha (abre no Excel) com quem entrou na live, a que horas e "
                                            "quantas mensagens mandou. Salva sozinha a cada 5 segundos. As de mais de "
                                            "<b>7 dias</b> são apagadas sozinhas quando o programa abre: "
                                            "copie para outra pasta a que quiser guardar."],
    ["<b>tosu\\logs\\</b>", "Os logs do tosu, um por vez que ele abre (numa live chega a 7 MB). Os de mais de "
                            "<b>7 dias</b> também são apagados sozinhos quando o programa abre."],
    ["<b>apelidos.txt</b>", "Os apelidos usados pela voz. Pode editar durante a live, vale na hora."],
    ["<b>pedidos.txt</b>", "A fila de pedidos, atualizada na hora."],
    ["<b>contadores.json</b>", "Os contadores dos comandos que você criou."],
    ["<b>registros\\erros.log</b>", "Erros do programa, se acontecerem. Mande este arquivo se precisar de ajuda."],
    ["<b>vozes\\</b>", "As vozes do Piper e do Kokoro, se você usar."],
    ["<b>sons\\</b>", "Os arquivos dos sons. Qual comando toca cada um fica no config.json, em sons."],
    ["<b>config.json</b>", "As configurações (seção 9). O programa cria na primeira vez que abre; "
                           "se apagar, ele cria de novo com os valores padrão."],
], [55, 115]))
s.append(Spacer(1, 8))
s.append(p("Editando apelidos à mão", h2))
s.append(p("Um apelido por linha, no formato:"))
s.append(p('<font name="Mono">usuario_do_tiktok = Apelido</font>',
           ParagraphStyle("code2", parent=corpo, backColor=FUNDO, borderPadding=6, leftIndent=6)))
s.append(Spacer(1, 4))
s.append(atencao("Se a planilha estiver aberta no Excel, o programa não consegue salvar. Feche o Excel "
                 "antes de encerrar o programa para salvar a versão final."))

# ---------- 10 ----------
s += [p("11. Problemas comuns", h1), Spacer(1, 4)]
s.append(tabela(["Problema", "Solução"], [
    ["“@fulano não está ao vivo agora”", "Normal: o programa espera e conecta sozinho quando a live começar."],
    ["“O Leitor de Chat já está aberto”", "Já tem um aberto neste PC. Use ele, ou feche antes de abrir outro."],
    ["“O Windows protegeu o computador”", "Clique em <b>Mais informações</b> e depois em <b>Executar assim mesmo</b>."],
    ["A voz não fala nada", f"Veja se alguém usou {cmd('!mudo')} e se apareceu algum erro de voz na tela Ao vivo. Sem internet, o programa já passa sozinho para a voz do Windows."],
    ["A voz mudou para a do Windows sozinha", "A voz da internet falhou (conexão ou serviço fora do ar). O programa tenta de novo a cada minuto e volta sozinho. "
                                              "Se acontece muito, escolha o Piper ou o Kokoro, que rodam no PC."],
    ["“A voz da Azure (ou do Google...) não funcionou”", "A tela Ao vivo mostra o motivo: chave errada, sem saldo, cota acabou ou voz errada. "
                                                         "Corrija em Configurações e use <b>Testar a voz</b>."],
    [f"{cmd('!np')} e {cmd('!pp')} não fazem nada", "Escolha <b>osu!</b> em Configurações, na parte Jogo."],
    [f"{cmd('!np')}, {cmd('!pp')} ou {cmd('!rank')} respondem “Não consegui ver o osu agora”",
     "Veja se o osu! está aberto e se http://127.0.0.1:24050 abre no navegador. Se não abrir, o tosu está fechado (ele roda sem janela): "
     "abra o <b>tosu\\tosu.exe</b> ou reinicie o programa."],
    ["Aparece “tosu não encontrado na pasta tosu”", "Falta o <b>tosu.exe</b> dentro da pasta <b>tosu</b>, "
     "ao lado do LeitorChat.exe. Extraia o zip de novo. O chat funciona; só os comandos do osu! não respondem."],
    ["Aparece “o relógio do computador está X minutos adiantado” (ou atrasado)",
     "O programa já usa a hora da internet e funciona normal. Para acertar o relógio do Windows: "
     "Configurações → Hora e idioma → Data e hora → <b>Sincronizar agora</b>."],
    ["Mudei o config.json e nada mudou", "Feche e abra o programa de novo. Veja se apareceu algum aviso de erro do config.json ao abrir."],
    ["Quero testar sem estar ao vivo", "Clique em <b>Modo de teste</b>, na tela Ao vivo (seção 3)."],
    ["A planilha não salvou", "Feche o Excel e encerre o programa de novo."],
    ["Um comando não responde", "Pode ser o limite de 15 segundos por pessoa, ou o comando está em comandos_desativados."],
], [60, 110]))

doc = SimpleDocTemplate(SAIDA, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                        topMargin=18 * mm, bottomMargin=22 * mm, title="Leitor de Chat — Guia de uso",
                        author="Leitor de Chat", subject="Como usar o Leitor de Chat")
doc.build(s, onFirstPage=capa, onLaterPages=rodape)
print(f"PDF gerado: {SAIDA}")
