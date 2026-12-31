"""Chat das lives do YouTube. Roda numa thread própria; o estado vai para o app pelo evento ("estado", "youtube", texto).

Lê o chat do mesmo jeito que a janelinha do chat no navegador: sem conta, chave nem login (o jeito oficial exige uma
chave do Google de cada pessoa, com limite por dia). Não é uma forma oficial: se o YouTube mudar o site, pode parar.
"""

import gzip
import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from types import SimpleNamespace

from leitor.nucleo import chat
from leitor.nucleo import efeitos
from leitor.nucleo import eventos
from leitor.nucleo import fala
from leitor.nucleo import pedidos
from leitor.plataformas import tiktok

SITE = "www.youtube.com"
# o cookie só responde "não" à tela de cookies, que em alguns países aparece no lugar da página
CABECALHOS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                            "Chrome/130.0.0.0 Safari/537.36",
              "Accept-Language": "pt-BR,pt;q=0.9", "Accept-Encoding": "gzip", "Cookie": "SOCS=CAI"}
ESPERA_CHAT = 2.5        # segundos entre uma olhada no chat e outra
ESPERA_AGENDADA = 60     # numa live que ainda não começou: de quanto em quanto tempo confere se é ela mesmo
SILENCIO = 180           # sem mensagem nenhuma por isso tudo: confere se a live ainda é a mesma
ATRASO_MAXIMO = 120      # ao voltar de uma queda, lê só o que chegou nos últimos segundos
# o que conta como presente no YouTube (o nome é o que vai em "presentes" no config.json para tocar um som)
PRESENTE_SUPER_CHAT, PRESENTE_SUPER_STICKER = "Super Chat", "Super Sticker"
PRESENTE_MEMBRO, PRESENTE_MEMBRO_DE_PRESENTE = "Membro", "Membro de presente"
PRESENTES = (PRESENTE_SUPER_CHAT, PRESENTE_SUPER_STICKER, PRESENTE_MEMBRO, PRESENTE_MEMBRO_DE_PRESENTE)

_parar = threading.Event()
_conexao = None  # a conexão do chat: fechar ela faz a thread sair logo
_thread = None


class SemLive(Exception):
    """O canal existe, mas não está ao vivo."""


class CanalErrado(Exception):
    """Não existe canal com esse nome."""


class SemChat(Exception):
    """A live está no ar, mas com o chat desligado (ou é para crianças, que não tem chat)."""


def estado(texto: str):
    eventos.emitir("estado", "youtube", texto)


# ---------------- achar a live ----------------
def endereco_do_canal(canal: str) -> str:
    """ "fulano" -> ".../@fulano"; "UC..." (o código do canal) -> ".../channel/UC..."; "c/fulano" fica assim."""
    if chat.CODIGO_YOUTUBE.fullmatch(canal):
        caminho = "channel/" + canal
    elif "/" in canal:
        caminho = canal
    else:
        caminho = "@" + canal
    return f"https://{SITE}/" + urllib.parse.quote(caminho, safe="/@")


def abrir_pagina(url: str) -> tuple:
    """(o texto da página, a hora do servidor)"""
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECALHOS), timeout=15) as r:
        dados = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            dados = gzip.decompress(dados)
        return dados.decode("utf-8", "replace"), hora_do_servidor(r.headers)


def hora_do_servidor(cabecalhos) -> float:
    """A hora vem do YouTube: o relógio do computador pode estar errado."""
    try:
        return parsedate_to_datetime(cabecalhos["Date"]).timestamp()
    except (TypeError, ValueError):
        return datetime.now(timezone.utc).timestamp()


def live_da_pagina(pagina: str) -> tuple:
    """A página do canal com /live no fim é a da live, se tiver uma: (código do vídeo, já começou)."""
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/watch\?v=([\w-]{11})"', pagina)
    if not m:
        raise SemLive()
    return m.group(1), '"isLiveNow":true' in pagina


def achar_live(canal: str) -> tuple:
    """(código do vídeo, já começou, hora do servidor)"""
    try:
        pagina, hora = abrir_pagina(endereco_do_canal(canal) + "/live")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise CanalErrado() from None
        raise
    return (*live_da_pagina(pagina), hora)


def chat_da_pagina(pagina: str) -> tuple:
    """(versão do site, por onde começar a ler). A última opção do menu do chat é a que mostra todas as mensagens;
    a primeira ("Principais mensagens") esconde algumas."""
    opcoes = re.findall(r'"reloadContinuationData":\{"continuation":"([^"]+)"', pagina)
    versao = re.search(r'"INNERTUBE_CONTEXT_CLIENT_VERSION":"([^"]+)"', pagina)
    if not opcoes or not versao:
        raise SemChat()
    return versao.group(1), opcoes[-1]


# ---------------- entender as mensagens ----------------
def texto_da_mensagem(mensagem: dict) -> str:
    """Junta os pedaços da mensagem. Emoji comum vira o próprio emoji; as figurinhas do canal não são para ler."""
    partes = []
    for pedaco in (mensagem or {}).get("runs", []):
        if "text" in pedaco:
            partes.append(link_inteiro(pedaco) or pedaco["text"])
        elif "emoji" in pedaco and not pedaco["emoji"].get("isCustomEmoji"):
            partes.append(pedaco["emoji"].get("emojiId", ""))
    return "".join(partes) or (mensagem or {}).get("simpleText", "")


def link_inteiro(pedaco: dict) -> str:
    """O YouTube corta os links compridos ("https://osu.ppy.sh/beatm..."): o inteiro vai dentro do endereço do clique."""
    url = pedaco.get("navigationEndpoint", {}).get("urlEndpoint", {}).get("url", "")
    if not url:
        return ""
    partes = urllib.parse.urlsplit(url)
    if partes.path == "/redirect":
        return urllib.parse.parse_qs(partes.query).get("q", [""])[0]
    return url if partes.scheme in ("http", "https") else ""


def pessoa_do_youtube(item: dict, canal: str):
    """Quem mandou. O usuário é o @ da pessoa, que é único; sem @, o código do canal dela (nomes se repetem)."""
    nome = (item.get("authorName") or {}).get("simpleText", "").strip()
    codigo = item.get("authorExternalChannelId", "")
    usuario = nome[1:] if nome.startswith("@") else codigo
    selos = [s.get("liveChatAuthorBadgeRenderer", {}).get("icon", {}).get("iconType")
             for s in item.get("authorBadges", [])]
    if "OWNER" in selos or (codigo and codigo == canal):
        usuario = canal  # você, mesmo com o canal configurado pelo código ou por um nome antigo
    return SimpleNamespace(unique_id=chat.YOUTUBE + usuario.lower() if usuario else "",
                           nick_name=nome.lstrip("@") or usuario)


def quantos_de_presente(item: dict) -> int:
    """ "Fulano deu 5 assinaturas..." -> 5"""
    m = re.search(r"\d+", texto_da_mensagem(item.get("primaryText")))
    return max(1, int(m.group())) if m else 1


def item_da_acao(acao: dict) -> tuple:
    """(tipo, item) de uma mensagem nova, ou ("", {}). As retidas pelo YouTube para conferir chegam vazias e
    são trocadas pela de verdade depois."""
    item = (acao.get("addChatItemAction", {}).get("item")
            or acao.get("replaceChatItemAction", {}).get("replacementItem") or {})
    for tipo, dados in item.items():
        if tipo != "liveChatPlaceholderItemRenderer" and isinstance(dados, dict):
            return tipo, dados
    return "", {}


def tratar_acao(acao: dict, canal: str, dono: str, desde: float):
    """Uma novidade do chat: mensagem, Super Chat, Super Sticker, membro novo ou membros de presente."""
    tipo, item = item_da_acao(acao)
    if tipo not in TRATAR:
        return
    if int(item.get("timestampUsec") or 0) / 1e6 < desde and item.get("timestampUsec"):
        return
    msg_id = item.get("id")
    if msg_id:
        if msg_id in chat.lidos:
            return
        chat.lidos.add(msg_id)
    presente, quantos, texto = TRATAR[tipo], 1, texto_da_mensagem(item.get("message")).strip()
    if tipo == "liveChatSponsorshipsGiftPurchaseAnnouncementRenderer":
        codigo = item.get("authorExternalChannelId", "")
        item = {"authorExternalChannelId": codigo,
                **item.get("header", {}).get("liveChatSponsorshipsHeaderRenderer", {})}
        quantos, texto = quantos_de_presente(item), ""
    user = pessoa_do_youtube(item, canal)
    if not user.unique_id:
        return
    if presente:
        efeitos.receber_presente(user, presente, None, False, quantos, dono)
    if texto:
        chat.processar_comentario(user, texto, dono)


# tipo de item do chat -> o presente que ele vale ("" = só mensagem). Os outros tipos (avisos do YouTube) não contam;
# quem ganhou um membro de presente também não: o presente é de quem deu.
TRATAR = {"liveChatTextMessageRenderer": "",
          "liveChatPaidMessageRenderer": PRESENTE_SUPER_CHAT,
          "liveChatPaidStickerRenderer": PRESENTE_SUPER_STICKER,
          "liveChatMembershipItemRenderer": PRESENTE_MEMBRO,
          "liveChatSponsorshipsGiftPurchaseAnnouncementRenderer": PRESENTE_MEMBRO_DE_PRESENTE}


# ---------------- ficar no chat ----------------
def olhar_chat(versao: str, continuacao: str) -> tuple:
    """(novidades, por onde continuar). Sem por onde continuar = o chat fechou (a live acabou)."""
    global _conexao
    if _conexao is None:
        _conexao = http.client.HTTPSConnection(SITE, timeout=15)
    corpo = json.dumps({"context": {"client": {"clientName": "WEB", "clientVersion": versao, "hl": "pt", "gl": "BR"}},
                        "continuation": continuacao})
    _conexao.request("POST", "/youtubei/v1/live_chat/get_live_chat", corpo,
                     {**CABECALHOS, "Content-Type": "application/json"})
    r = _conexao.getresponse()
    dados = r.read()
    if r.status != 200:
        raise ConnectionError(f"o YouTube respondeu {r.status}")
    if r.headers.get("Content-Encoding") == "gzip":
        dados = gzip.decompress(dados)
    parte = json.loads(dados).get("continuationContents", {}).get("liveChatContinuation", {})
    proxima = next((v.get("continuation", "") for c in parte.get("continuations", []) for v in c.values()), "")
    return parte.get("actions", []), proxima


def fechar_conexao():
    global _conexao
    c, _conexao = _conexao, None
    if c is not None:
        try:
            c.close()
        except OSError:
            pass


def acompanhar(canal: str, dono: str, video: str, comecou: bool, versao: str, continuacao: str, desde: float,
               parar: threading.Event):
    """Lê o chat da live até ela acabar (ou o canal passar para outra live)."""
    conferido = time.monotonic()
    while not parar.is_set():
        try:
            acoes, continuacao = olhar_chat(versao, continuacao)
        except (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError):
            if parar.is_set():
                return
            fechar_conexao()  # o servidor fecha a conexão de vez em quando: abre outra e pede de novo
            acoes, continuacao = olhar_chat(versao, continuacao)
        for acao in acoes:
            if parar.is_set():
                return
            try:
                with chat.trava_chat:
                    tratar_acao(acao, canal, dono, desde)
            except Exception as e:  # uma mensagem num formato novo não pode derrubar o resto do chat
                eventos.log(f"[YouTube: não entendi uma mensagem ({type(e).__name__}: {e})]")
        if not continuacao:
            return
        if acoes and comecou:
            conferido = time.monotonic()
        elif time.monotonic() - conferido > (SILENCIO if comecou else ESPERA_AGENDADA):
            conferido = time.monotonic()
            agora, comecou, _ = achar_live(canal)
            if agora != video:
                return
            estado(texto_do_estado(canal, comecou))
        parar.wait(ESPERA_CHAT)


def texto_do_estado(canal: str, comecou: bool) -> str:
    nome = canal if "/" in canal or chat.CODIGO_YOUTUBE.fullmatch(canal) else "@" + canal
    return f"lendo {nome}" if comecou else f"lendo {nome} (a live ainda não começou)"


def ficar_no_youtube(canal: str, parar: threading.Event):
    """Thread que espera a live começar, lê o chat dela e volta sozinha se a conexão cair."""
    dono = chat.YOUTUBE + canal.lower()
    desde = None              # as mensagens de antes de conectar não são lidas
    video_atual, caiu = "", False
    erros, ultimo_aviso = 0, ""
    while not parar.is_set():
        aviso, espera = "", tiktok.ESPERA_RECONEXAO[0]
        if not video_atual:
            estado("conectando ao YouTube...")
        try:
            video, comecou, hora = achar_live(canal)
            desde = hora if desde is None else max(desde, hora - ATRASO_MAXIMO)
            versao, continuacao = chat_da_pagina(abrir_pagina(f"https://{SITE}/live_chat?is_popout=1&v={video}")[0])
            if parar.is_set():
                break
            estado(texto_do_estado(canal, comecou))
            if video != video_atual:
                eventos.log("Conectado ao chat do YouTube! Lendo o chat...\n")
                fala.falar("Conectado ao chat do YouTube.")
                if chat.plataformas == {"youtube"}:  # com outra plataforma, é a live dela que conta
                    with chat.trava_chat:
                        pedidos.avisar_geral(pedidos.comecou_live(f"youtube-{video}"))
            elif caiu:
                eventos.log("Voltei para o chat do YouTube!\n")
                fala.falar("Voltei a ler o chat do YouTube.")
            video_atual, caiu, ultimo_aviso = video, False, ""
            acompanhar(canal, dono, video, comecou, versao, continuacao, desde, parar)
            erros = 0
        except (SemLive, SemChat) as e:
            if video_atual:  # logo depois do fim, a página ainda pode ser a da live, já sem chat
                eventos.log("A live do YouTube acabou. Se começar outra, eu conecto sozinho.")
                fala.falar("A live do YouTube acabou.")
                video_atual = ""
            elif isinstance(e, SemChat):
                aviso = "A live do YouTube está com o chat desligado (ou é para crianças). Vou continuar tentando."
            else:
                aviso = "O canal do YouTube não está ao vivo agora. Assim que a live começar, eu conecto sozinho."
            estado("a live está sem chat" if aviso.startswith("A live") else "não está ao vivo (esperando a live começar)")
            espera, erros, caiu = tiktok.ESPERA_LIVE_OFFLINE, 0, False
        except CanalErrado:
            aviso = f"Não achei o canal {endereco_do_canal(canal)}. Confira em Configurações."
            estado("não achei o canal (nome errado?)")
            espera, erros = tiktok.ESPERA_LIVE_OFFLINE, 0
        except Exception as e:
            if parar.is_set():
                break
            estado("sem conexão (tentando de novo)")
            if video_atual and not caiu:
                caiu = True
                eventos.log("Caiu a conexão com o chat do YouTube. Tentando voltar...")
                fala.falar("Caiu a conexão com o YouTube. Tentando voltar.")
            elif not video_atual:
                aviso = f"Não consegui conectar ao YouTube ({type(e).__name__}: {e}). Tentando de novo..."
            espera = tiktok.ESPERA_RECONEXAO[min(erros, len(tiktok.ESPERA_RECONEXAO) - 1)]
            erros += 1
        finally:
            if parar is _parar:  # já pode ter outra thread no lugar desta, usando a conexão
                fechar_conexao()
        if aviso and aviso != ultimo_aviso:
            eventos.log(aviso)
            ultimo_aviso = aviso
        parar.wait(espera)
    if parar is _parar:  # já pode ter outra thread no lugar desta
        estado("desligado")


def iniciar(canal: str):
    """Começa a ler o chat do YouTube numa thread."""
    global _parar, _thread
    parar()
    _parar = threading.Event()
    _thread = threading.Thread(target=ficar_no_youtube, args=(canal, _parar), daemon=True, name="youtube")
    _thread.start()


def parar(esperar: float = 5):
    _parar.set()
    fechar_conexao()
    if _thread is not None and _thread.is_alive() and _thread is not threading.current_thread():
        _thread.join(esperar)
