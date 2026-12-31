"""osu!: tosu, chat do osu! (IRC) e os pedidos de mapas."""


import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta

from leitor.jogos.base import Chamada, Comando, ModuloJogo, Opcao
from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import config
from leitor.nucleo import fala
from leitor.nucleo import pedidos


def link_do_pedido(texto: str) -> str:
    """Link do beatmap, se a pessoa mandou um link ou código; senão, a busca do osu! com o que ela escreveu.
    Código: só o número ou "s" + número = set (beatmapsets/123); "d" ou "b" + número = uma dificuldade
    específica (beatmaps/123), o "b" como nos links osu.ppy.sh/b/123 do site."""
    m = re.search(r"osu\.ppy\.sh/\S+", texto)
    if m:
        return "https://" + m.group(0)
    m = re.fullmatch(r"([dbs]?)\s*(\d+)", texto.strip(), re.IGNORECASE)
    if m:
        return f"https://osu.ppy.sh/{'b' if m.group(1).lower() in ('d', 'b') else 's'}/{m.group(2)}"
    # s=any: a busca do site, sem isso, só mostra mapas com placar (ranqueados, loved...)
    return "https://osu.ppy.sh/beatmapsets?q=" + urllib.parse.quote(texto) + "&s=any"


# Chat do osu! pelo IRC (irc.ppy.sh). Entra uma vez, no primeiro envio, e fica conectado até o programa
# fechar: entrar e sair a cada pedido são muitos logins seguidos na sua conta, e o osu! pode te deslogar.
irc = None              # a conexão aberta (None = desconectado)
irc_nick = ""           # com que nome ela entrou
irc_senha = ""          # e com que senha
irc_ultimo_envio = 0.0
trava_irc = threading.Lock()  # um envio de cada vez


def fechar_irc():
    global irc
    if irc is not None:
        try:
            irc.sendall(b"QUIT\r\n")
            irc.close()
        except OSError:
            pass
        irc = None


def conectar_irc(nick: str) -> str:
    """Entra no IRC do osu! (com a trava_irc já pega). Devolve "" se entrou, senão o motivo."""
    global irc, irc_nick, irc_senha
    import socket
    try:
        s = socket.create_connection(("irc.ppy.sh", 6667), timeout=10)
    except OSError as e:
        return f"não consegui conectar no chat do osu! ({e})"
    try:
        def enviar(linha):
            s.sendall((linha + "\r\n").encode("utf-8"))
        enviar(f"PASS {MODULO.opcao("osu_irc_senha").strip()}")
        enviar(f"NICK {nick}")
        enviar(f"USER {nick} 0 * :{nick}")
        resto, fim = b"", time.time() + 15
        while time.time() < fim:
            dados = s.recv(4096)
            if not dados:
                s.close()
                return "o osu! fechou a conexão (nome ou senha de IRC errados?)"
            resto += dados
            *linhas, resto = resto.split(b"\r\n")
            for linha in linhas:
                partes = linha.decode("utf-8", "replace").split()
                if partes[:1] == ["PING"]:
                    enviar("PONG " + " ".join(partes[1:]))
                elif partes[1:2] == ["464"]:
                    s.close()
                    return "o osu! recusou a senha de IRC"
                elif partes[1:2] == ["001"]:  # entrou
                    s.settimeout(None)
                    irc, irc_nick, irc_senha = s, nick, MODULO.opcao("osu_irc_senha").strip()
                    threading.Thread(target=ouvir_irc, args=(s,), daemon=True).start()
                    eventos.log("[conectado ao chat do osu!]")
                    return ""
        s.close()
        return "o osu! demorou demais para responder"
    except OSError as e:
        s.close()
        return f"não consegui conectar no chat do osu! ({e})"


def ouvir_irc(s):
    """Thread que responde aos PINGs do osu! (sem isso ele derruba a conexão) e percebe quando ela cai."""
    global irc
    resto = b""
    try:
        while True:
            dados = s.recv(4096)
            if not dados:
                break
            resto += dados
            *linhas, resto = resto.split(b"\r\n")
            for linha in linhas:
                if linha.startswith(b"PING"):
                    s.sendall(b"PONG" + linha[4:] + b"\r\n")
    except OSError:
        pass
    with trava_irc:
        if irc is not s:
            return  # fechada de propósito (fechar_irc)
        irc = None  # o próximo envio conecta de novo
    eventos.log("[a conexão com o chat do osu! caiu; volta sozinha no próximo pedido]")


def mandar_no_osu(texto: str) -> str:
    """Manda uma mensagem privada para você mesmo no chat do osu!. Devolve "" se deu certo, senão o motivo."""
    global irc_ultimo_envio
    nick = MODULO.opcao("osu_usuario").strip().replace(" ", "_")  # no IRC do osu! os espaços do nome viram _
    with trava_irc:
        if irc is not None and (irc_nick, irc_senha) != (nick, MODULO.opcao("osu_irc_senha").strip()):
            # trocou o nome ou a senha no app: entra de novo com os novos
            fechar_irc()
        for _ in range(2):  # se a conexão tinha caído sem avisar, entra de novo e tenta mais uma vez
            if irc is None:
                erro = conectar_irc(nick)
                if erro:
                    return erro
            espera = irc_ultimo_envio + 1 - time.time()  # o osu! limita mensagens seguidas demais
            if espera > 0:
                time.sleep(espera)
            try:
                irc.sendall(f"PRIVMSG {nick} :{texto}\r\n".encode("utf-8"))
                irc_ultimo_envio = time.time()
                return ""
            except OSError:
                fechar_irc()
        return "não consegui mandar no chat do osu!"


def abrir_pedido(p: dict, navegador: bool = True):
    """Manda o pedido no seu chat do osu! (se configurado). Senão, ou se der erro: abre no navegador
    (!proximo) ou guarda na fila (fila desligada, para não abrir o navegador no meio do mapa)."""
    if MODULO.opcao("osu_usuario").strip() and MODULO.opcao("osu_irc_senha").strip():
        # no chat do osu!, [link texto] vira o texto clicável. Colchetes no texto quebrariam o link.
        rotulo = p["texto"] if "beatmapsets?q=" in p["url"] else "abrir o mapa"  # link ou código: sem texto útil
        limpo = lambda t: re.sub(r"[\[\]\r\n]", "", t)
        erro = mandar_no_osu(f"Pedido de {limpo(p['nome'])}: [{p['url']} {limpo(rotulo)}]")
        if not erro:
            eventos.log("  (mandado no seu chat do osu!)")
            return
        if not navegador:
            eventos.log(f"*** {erro}. Guardei o pedido na fila: ele sai com o {config.PREFIXO}proximo.")
            pedidos.guardar_pedido(p)
            return
        eventos.log(f"*** {erro}. Abrindo no navegador.")
    elif not navegador:
        eventos.log(f"  (guardei na fila: ele sai com o {config.PREFIXO}proximo. Para os pedidos irem direto para o osu!, "
              "preencha o nome e a senha de IRC nas opções do osu!)")
        pedidos.guardar_pedido(p)
        return
    webbrowser.open(p["url"])


# ---------------- osu! via tosu ----------------
osu = None              # últimos dados do tosu (None = tosu fechado)
JOGANDO = 2             # número do estado "play" no tosu
recorde = None          # melhor jogada da live: {"pp", "mapa", "mods"}


tosu_aberto = None  # o tosu que o programa abriu (o que você abriu na mão não é fechado)


def fechar_tosu():
    global tosu_aberto
    if tosu_aberto is not None and tosu_aberto.poll() is None:
        try:
            tosu_aberto.terminate()
            eventos.log("[tosu fechado]")
        except OSError:
            pass
    tosu_aberto = None


def preparar_tosu(pasta: str):
    """Passa a opção "abrir_painel_tosu" para o tosu.env, que o tosu lê quando abre. O resto do arquivo
    fica como está; o que falta nele (ou o arquivo todo, na primeira vez) o tosu completa."""
    arquivo = os.path.join(pasta, "tosu.env")
    linha = f"OPEN_DASHBOARD_ON_STARTUP={'true' if MODULO.opcao('abrir_painel_tosu') else 'false'}"
    try:
        texto = ""
        if os.path.exists(arquivo):
            with open(arquivo, encoding="utf-8", newline="") as f:
                texto = f.read()
        novo, achou = re.subn(r"(?m)^OPEN_DASHBOARD_ON_STARTUP=[^\r\n]*", linha, texto)
        if not achou:
            novo = f"{linha}\n{texto}"
        if novo != texto:
            with open(arquivo, "w", encoding="utf-8", newline="") as f:
                f.write(novo)
    except (OSError, ValueError) as e:  # ValueError: o arquivo não está em UTF-8
        eventos.log(f"[não consegui mudar o tosu.env ({e}): o painel do tosu pode abrir no navegador]")


def abrir_tosu():
    """Abre o tosu\\tosu.exe em segundo plano, se ele estiver na pasta e ainda não estiver aberto."""
    exe = os.path.join(config.pasta_tosu(), "tosu.exe")
    if not os.path.exists(exe):
        eventos.log("[tosu não encontrado na pasta tosu: os comandos do osu! não vão responder]")
        return
    try:
        # em bytes: a resposta vem acentuada ("INFORMAÇÕES: ...") numa codificação que muda de PC para PC
        lista = subprocess.run(["tasklist", "/fi", "imagename eq tosu.exe", "/fo", "csv", "/nh"],
                               capture_output=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("ascii", "ignore")
    except (OSError, subprocess.SubprocessError):
        lista = ""
    if "tosu.exe" in lista.lower():
        return  # já está aberto (por você ou por outra vez que o programa abriu)
    try:
        # sem janela, para ninguém fechar sem querer no meio da live. O que ele escreve fica no tosu\logs
        global tosu_aberto
        preparar_tosu(os.path.dirname(exe))
        tosu_aberto = subprocess.Popen([exe], cwd=os.path.dirname(exe), creationflags=subprocess.CREATE_NO_WINDOW,
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL)
        eventos.log("[tosu aberto em segundo plano]")
    except OSError as e:
        eventos.log(f"*** Não consegui abrir o tosu ({e}). Abra o tosu\\tosu.exe na mão.")


def descrever_mapa(d) -> str:
    b = d["beatmap"]
    texto = f"{b['artist']} - {b['title']}, dificuldade {b['version']}, " \
            f"{chat.numero(b['stats']['stars']['total'], 1)} estrelas"
    mods = d["play"]["mods"]["name"] if d["state"]["number"] == JOGANDO else ""
    return texto + (f", com {separar_mods(mods)}" if mods else "")


def separar_mods(mods: str) -> str:
    """'HDDT' -> 'HD DT', para a voz soletrar cada mod."""
    return " ".join(mods[i:i + 2] for i in range(0, len(mods), 2))


def score_desta_live(criado) -> bool:
    """Se o score foi feito depois que o programa abriu (um score antigo do ranking também abre a
    tela de resultado). Data que não dá para ler conta como desta live, para o recorde não parar."""
    try:
        data = datetime.fromisoformat(str(criado).replace("Z", "+00:00"))
    except ValueError:
        return True
    if data.tzinfo is None:
        data = data.astimezone()  # sem fuso: hora do computador
    return data >= chat.INICIO - timedelta(minutes=1)  # folga para o relógio do servidor do osu!


def vigia_osu(parar: threading.Event):
    """Thread que lê o tosu a cada 2 segundos: avisa mapa novo e recorde de PP da live. Para quando
    outro jogo é escolhido (parar)."""
    global osu, recorde
    ultimo_mapa = None
    jogado = None           # id do último mapa jogado, até o resultado dele ser contado
    ultimo_resultado = None
    while not parar.is_set():
        try:
            with urllib.request.urlopen(MODULO.opcao("tosu_url"), timeout=2) as r:
                osu = json.loads(r.read().decode("utf-8"))
            res = osu["resultsScreen"]
            if osu["state"]["number"] == JOGANDO:
                jogado = osu["beatmap"]["id"]
            # sem o id do mapa na chave: se você troca de mapa ainda na tela de resultado, o tosu
            # recalcula o PP do resultado antigo no mapa novo, e isso não pode virar recorde
            chave = (res["score"], res["createdAt"])
            # a tela de resultado só aparece quando você passa o mapa (fail não conta). Só vale a do
            # mapa que você acabou de jogar: trocou de mapa antes do PP aparecer, o PP já é do outro
            if "result" in osu["state"]["name"].lower() and res["score"] and chave != ultimo_resultado \
                    and osu["beatmap"]["id"] == jogado and score_desta_live(res["createdAt"]):
                pp = res["pp"]["current"]
                if pp > 0:
                    ultimo_resultado = chave  # só depois que o tosu calculou o PP
                    jogado = None
                if pp > 0 and (recorde is None or pp > recorde["pp"]):
                    recorde = {"pp": pp, "mapa": osu["beatmap"]["title"], "mods": res["mods"]["name"]}
                    com = f", com {separar_mods(recorde['mods'])}" if recorde["mods"] else ""
                    eventos.log(f"[recorde da live: {pp:.0f} PP em {recorde['mapa']}{com}]")
                    if MODULO.opcao("avisar_recorde") and not fala.pausado:
                        fala.falar(f"Novo recorde da live! {chat.numero(pp)} PP em {recorde['mapa']}{com}.")
            if osu["state"]["number"] == JOGANDO and osu["beatmap"]["id"] != ultimo_mapa:
                ultimo_mapa = osu["beatmap"]["id"]
                eventos.log(f"[mapa: {descrever_mapa(osu)}]\n  https://osu.ppy.sh/b/{ultimo_mapa}")
                if MODULO.opcao("avisar_mapa") and not fala.pausado:
                    fala.falar("Agora: " + descrever_mapa(osu) + ".")
        except Exception:
            osu = None
        parar.wait(2)
    osu = None


# ---------------- Comandos do osu! ----------------
def cmd_recorde(c: Chamada):
    if recorde:
        com = f", com {separar_mods(recorde['mods'])}" if recorde["mods"] else ""
        c.dizer(f"O recorde da live é {chat.numero(recorde['pp'])} PP em {recorde['mapa']}{com}.")
    else:
        c.dizer("Ainda não tem recorde nesta live.")


def cmd_tosu(qual: str):
    """!np, !pp e !rank: leem o que o tosu está mostrando agora."""
    def comando(c: Chamada):
        d = osu
        if not d:
            c.dizer("Não consegui ver o osu agora.")
        elif qual == "np":
            c.dizer("Agora: " + descrever_mapa(d) + ".")
            eventos.log(f"  https://osu.ppy.sh/b/{d['beatmap']['id']}")
        elif qual == "pp":
            pp = d["performance"]["accuracy"]  # o tosu já calcula com os mods selecionados
            mods = d["play"]["mods"]["name"]
            com = f"com {separar_mods(mods)}" if mods else "sem mods"
            c.dizer(f"SS {com} vale {chat.numero(pp['100'])} PP. "
                    f"Com 98 por cento, {chat.numero(pp['98'])}, e com 95, {chat.numero(pp['95'])}.")
        else:
            p = d["profile"]
            c.dizer(f"{p['name']} está em número {chat.numero(p['globalRank'])} no mundo, "
                    f"com {chat.numero(p['pp'])} PP e {chat.numero(p['accuracy'], 2)} por cento de precisão.")
    return comando


def cmd_avisos(c: Chamada):
    qual = {"mapa": "avisar_mapa", "recorde": "avisar_recorde"}.get(c.arg.lower())
    if not qual:
        c.dizer(f"Aviso de mapa {'ligado' if MODULO.opcao('avisar_mapa') else 'desligado'}, aviso de recorde "
                f"{'ligado' if MODULO.opcao('avisar_recorde') else 'desligado'}. "
                "Use: exclamação avisos mapa, ou exclamação avisos recorde, para ligar ou desligar.")
        return
    MODULO.mudar({qual: not MODULO.opcao(qual)})
    c.dizer(f"Aviso de {c.arg.lower()} {'ligado' if MODULO.opcao(qual) else 'desligado'}.")


class Osu(ModuloJogo):
    id = "osu"
    nome = "osu!"
    nome_falado = "osu"
    verbo = "pedir"
    item = ("mapa", "mapas")
    de_item = " de mapa"
    dica_pedido = "o link, o nome ou o código do mapa"
    formato_pedido = "id/link/nome"
    manda_direto = True
    destino_direto = "o chat do osu"
    descricoes = {
        "pedir": "Pede um mapa: pelo link, pelo nome, pelo código do set (123456 ou s123456) ou da dificuldade "
                 "(d1234567 ou b1234567). Pelo nome, a busca mostra mapas de qualquer status, ranqueados ou não.",
        "proximo": "Manda o próximo pedido no seu chat do osu! (ou abre no navegador) e fala de quem é.",
        "remover": "Tira da fila o pedido daquela posição (ex.: remover 3), sem abrir o mapa.",
        "filapedidos": "Liga ou desliga a fila. Desligada, cada pedido vai direto para o seu chat do osu!; se não "
                       "conseguir mandar, ele fica guardado na fila.",
    }
    opcoes = [
        Opcao("avisar_mapa", True, "Avisar mapa novo",
              "Fala \"Agora: Artista - Música\" quando você começa um mapa. No chat: !avisos mapa."),
        Opcao("avisar_recorde", True, "Avisar recorde de PP da live",
              "Fala quando você bate o maior PP desta live. No chat: !avisos recorde."),
        Opcao("tosu_url", "http://127.0.0.1:24050/json/v2", "Endereço do tosu",
              "De onde o programa lê os dados do osu! (!np, !pp, !rank, avisos). Só mude se tiver mudado no tosu."),
        Opcao("abrir_painel_tosu", False, "Abrir o painel do tosu no navegador",
              "Quando o programa abre o tosu, abre também a página dele no navegador. Vale da próxima vez que o "
              "programa abrir."),
        Opcao("osu_usuario", "", "Seu nome no osu!",
              "Com ele e a senha de IRC, o !proximo manda o pedido no seu chat do osu!."),
        Opcao("osu_irc_senha", "", "Senha de IRC do osu!",
              "Não é a senha da conta: é a de osu.ppy.sh > Configurações > Legacy API.", secreta=True),
    ]

    def __init__(self):
        self._parar = None

    def comandos(self) -> list:
        return [
            Comando("np", "Fala o mapa que você está jogando: música, dificuldade, estrelas e mods.", cmd_tosu("np"),
                    apelidos=("mapa",)),
            Comando("pp", "Fala quanto PP vale o SS do mapa atual com os mods selecionados, e também com 98% e 95%.",
                    cmd_tosu("pp")),
            Comando("rank", "Fala o seu rank global, o PP e a precisão.", cmd_tosu("rank")),
            Comando("recorde", "Fala o maior PP que você fez nesta live e em qual mapa.", cmd_recorde,
                    apelidos=("rec",)),
            Comando("avisos", "Com mapa ou recorde, liga ou desliga esse aviso. Sozinho, fala como os avisos estão.",
                    cmd_avisos, so_mods=True),
        ]

    def iniciar(self):
        abrir_tosu()
        self._parar = threading.Event()
        threading.Thread(target=vigia_osu, args=(self._parar,), daemon=True, name="tosu").start()

    def parar(self):
        if self._parar is not None:
            self._parar.set()
        fechar_irc()
        fechar_tosu()  # só se foi o programa que abriu

    def entender_pedido(self, texto: str) -> dict:
        return {"url": link_do_pedido(texto)}

    def abrir_pedido(self, pedido: dict, navegador: bool = True):
        abrir_pedido(pedido, navegador)

    def status(self) -> str:
        if osu:
            return "tosu conectado"
        if not os.path.exists(os.path.join(config.pasta_tosu(), "tosu.exe")):
            return "tosu não encontrado na pasta tosu"
        return "tosu fechado (ou o osu! não está aberto)"


MODULO = Osu()
