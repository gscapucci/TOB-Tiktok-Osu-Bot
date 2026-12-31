"""Chat da Twitch. Roda numa thread própria; o estado vai para o app pelo evento ("estado", "twitch", texto)."""


import re
import threading
from datetime import datetime

from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import efeitos
from leitor.nucleo import fala
from leitor.nucleo import pedidos
from leitor.plataformas import tiktok


# ---------------- Twitch ----------------
# O chat da Twitch é um IRC. Entrando como "justinfan" + número (o visitante anônimo da Twitch), dá para ler o
# chat, os bits e os subs sem conta, senha nem token: o programa só lê, as respostas são faladas.
TWITCH_IRC = ("irc.chat.twitch.tv", 6697)
ESPERA_SALA_TWITCH = 15  # segundos esperando a Twitch confirmar a entrada no canal antes de avisar
SILENCIO_TWITCH = 400    # a Twitch manda PING a cada ~5 minutos: sem nada por mais que isso, a conexão caiu
# o que conta como presente na Twitch (o nome é o que vai em "presentes" no config.json para tocar um som)
PRESENTE_BITS, PRESENTE_SUB, PRESENTE_SUB_DE_PRESENTE = "Bits", "Sub", "Sub de presente"
_parar = threading.Event()
_conexao = None  # o socket aberto: fechar ele faz a thread sair na hora
_thread = None


def estado(texto: str):
    eventos.emitir("estado", "twitch", texto)


class TwitchReconectar(Exception):
    """A Twitch pediu para reconectar (manutenção do servidor dela): volta na hora, sem aviso."""


def ler_linha_irc(linha: str) -> tuple:
    """ "@a=1;b=2 :fulano!fulano@fulano.tmi.twitch.tv PRIVMSG #canal :oi" ->
    ({"a": "1", "b": "2"}, "fulano", "PRIVMSG", ["#canal"], "oi")."""
    tags = {}
    if linha.startswith("@"):
        bruto, _, linha = linha[1:].partition(" ")
        for par in bruto.split(";"):
            chave, _, valor = par.partition("=")
            valor = re.sub(r"\\(.)", lambda m: {"s": " ", ":": ";", "\\": "\\", "r": "\r", "n": "\n"}.get(
                m.group(1), m.group(1)), valor)
            tags[chave] = valor
    origem = ""
    if linha.startswith(":"):
        origem, _, linha = linha[1:].partition(" ")
        origem = origem.split("!", 1)[0]
    linha, _, final = linha.partition(" :")
    partes = linha.split()
    return tags, origem, (partes[0].upper() if partes else ""), partes[1:], final


def pessoa_da_twitch(tags: dict, login: str):
    from types import SimpleNamespace
    login = (tags.get("login") or login or "").lower()
    return SimpleNamespace(unique_id=chat.TWITCH + login if login else "", nick_name=tags.get("display-name") or login)


def mensagem_da_twitch(tags: dict, login: str, texto: str, dono: str):
    """Uma mensagem do chat da Twitch (PRIVMSG). Com bits, é também um presente."""
    msg_id = tags.get("id")
    if msg_id:
        if msg_id in chat.lidos:
            return
        chat.lidos.add(msg_id)
    if texto.startswith("\x01ACTION ") and texto.endswith("\x01"):  # o /me
        texto = texto[8:-1]
    user = pessoa_da_twitch(tags, login)
    if not user.unique_id:
        return
    if tags.get("bits"):
        efeitos.receber_presente(user, PRESENTE_BITS, None, False, 1, dono)
        # "Cheer100 boa live" -> "boa live": os emotes de bits não são para ler
        texto = " ".join(p for p in texto.split() if not re.fullmatch(r"[A-Za-z]+\d+", p))
    if texto.strip():
        chat.processar_comentario(user, texto, dono)


def aviso_da_twitch(tags: dict, texto: str, dono: str):
    """Sub, resub e sub de presente (USERNOTICE): viram presentes, como os do TikTok."""
    msg_id = tags.get("id")
    if msg_id:
        if msg_id in chat.lidos:
            return
        chat.lidos.add(msg_id)
    tipo = tags.get("msg-id", "")
    user = pessoa_da_twitch(tags, "")
    if not user.unique_id:
        return
    if tipo in ("sub", "resub"):
        efeitos.receber_presente(user, PRESENTE_SUB, None, False, 1, dono)
    elif tipo == "submysterygift":  # "Fulano deu 5 subs": depois a Twitch manda um subgift para cada um
        try:
            quantos = max(1, int(tags.get("msg-param-mass-gift-count") or 1))
        except ValueError:
            quantos = 1
        efeitos.receber_presente(user, PRESENTE_SUB_DE_PRESENTE, None, False, quantos, dono)
    elif tipo == "subgift" and not tags.get("msg-param-community-gift-id"):  # os de um pacote já contaram
        efeitos.receber_presente(user, PRESENTE_SUB_DE_PRESENTE, None, False, 1, dono)
    else:
        return
    if texto.strip():  # a mensagem que a pessoa escreveu junto com o resub
        chat.processar_comentario(user, texto, dono)


def conversar_com_twitch(canal: str, dono: str, ao_entrar):
    """Uma conexão com o chat da Twitch, até ela cair. ao_entrar() é chamada quando a Twitch confirma o canal."""
    import random
    import socket
    import ssl
    bruto = socket.create_connection(TWITCH_IRC, timeout=ESPERA_SALA_TWITCH)
    s = ssl.create_default_context().wrap_socket(bruto, server_hostname=TWITCH_IRC[0])
    global _conexao
    _conexao = s
    try:
        def enviar(linha):
            s.sendall((linha + "\r\n").encode("utf-8"))
        enviar("CAP REQ :twitch.tv/tags twitch.tv/commands")
        enviar(f"NICK justinfan{random.randint(10000, 99999)}")
        enviar(f"JOIN #{canal}")
        entrou, avisou, resto = False, False, b""
        while True:
            try:
                dados = s.recv(4096)
            except socket.timeout:
                if entrou or avisou:
                    raise ConnectionError("a Twitch parou de responder")
                eventos.log(f"*** A Twitch não confirmou o canal twitch.tv/{canal}. Se o nome estiver errado, "
                            "troque em Configurações.")
                estado(f"a Twitch não confirmou twitch.tv/{canal} (nome errado?)")
                avisou = True  # avisa uma vez só e continua esperando
                s.settimeout(SILENCIO_TWITCH)
                continue
            if not dados:
                raise ConnectionError("a Twitch fechou a conexão")
            resto += dados
            *linhas, resto = resto.split(b"\r\n")
            for linha in linhas:
                tags, origem, comando, params, texto = ler_linha_irc(linha.decode("utf-8", "replace"))
                if comando == "PING":
                    enviar("PONG :" + (texto or "tmi.twitch.tv"))
                elif comando == "RECONNECT":
                    raise TwitchReconectar()
                elif comando == "ROOMSTATE" and not entrou:  # ela manda de novo quando o canal muda o modo do chat
                    entrou = True
                    s.settimeout(SILENCIO_TWITCH)
                    ao_entrar()
                elif comando == "NOTICE" and texto:
                    eventos.log(f"[Twitch: {texto}]")
                elif comando == "PRIVMSG":
                    with chat.trava_chat:
                        mensagem_da_twitch(tags, origem, texto, dono)
                elif comando == "USERNOTICE":
                    with chat.trava_chat:
                        aviso_da_twitch(tags, texto, dono)
    finally:
        try:
            s.close()
        except OSError:
            pass


def ficar_na_twitch(canal: str, parar: threading.Event):
    """Thread que fica no chat da Twitch: se a conexão cair, volta sozinha (esperando cada vez mais, até 60s)."""
    dono = chat.TWITCH + canal
    erros, ja_conectou, nesta, ultimo_aviso = 0, False, False, ""

    def ao_entrar():
        nonlocal ja_conectou, nesta, erros
        erros, nesta = 0, True
        estado(f"lendo twitch.tv/{canal}")
        if ja_conectou:
            eventos.log(f"Voltei para o chat de twitch.tv/{canal}!\n")
            fala.falar("Voltei a ler o chat da Twitch.")
        else:
            eventos.log(f"Conectado ao chat de twitch.tv/{canal}! Lendo o chat...\n")
            fala.falar("Conectado ao chat da Twitch.")
            if "tiktok" not in chat.plataformas:
                # sem o TikTok, não tem como saber quando começa uma live nova: cada dia conta como uma
                with chat.trava_chat:
                    pedidos.avisar_geral(pedidos.comecou_live(f"twitch-{datetime.now():%Y-%m-%d}"))
        ja_conectou = True

    while not parar.is_set():
        nesta = False
        estado(f"conectando a twitch.tv/{canal}...")
        try:
            conversar_com_twitch(canal, dono, ao_entrar)
        except TwitchReconectar:
            eventos.log("[a Twitch pediu para reconectar]")
            continue
        except Exception as e:
            if parar.is_set():
                break
            estado("sem conexão (tentando de novo)")
            if nesta:
                aviso = "Caiu a conexão com o chat da Twitch. Tentando voltar..."
                fala.falar("Caiu a conexão com a Twitch. Tentando voltar.")
            else:
                aviso = f"Não consegui conectar ao chat da Twitch ({type(e).__name__}: {e}). Tentando de novo..."
            if aviso != ultimo_aviso:
                eventos.log(aviso)
            ultimo_aviso = aviso
        parar.wait(tiktok.ESPERA_RECONEXAO[min(erros, len(tiktok.ESPERA_RECONEXAO) - 1)])
        erros += 1
    estado("desligado")


def iniciar(canal: str):
    """Começa a ler o chat da Twitch numa thread."""
    global _parar, _thread
    parar()
    _parar = threading.Event()
    _thread = threading.Thread(target=ficar_na_twitch, args=(canal, _parar), daemon=True, name="twitch")
    _thread.start()


def parar(esperar: float = 5):
    _parar.set()
    s = _conexao
    if s is not None:
        try:
            s.close()  # o recv da thread desiste na hora
        except OSError:
            pass
    if _thread is not None and _thread.is_alive() and _thread is not threading.current_thread():
        _thread.join(esperar)
