"""O chat: plataformas, apelidos, limpeza das mensagens, moderadores e silenciados."""


import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from leitor.nucleo import eventos
from leitor.nucleo import comandos
from leitor.nucleo import config
from leitor.nucleo import fala
from leitor.nucleo import registros


# ---------------- TikTok, Twitch e YouTube ----------------
# Quem vem da Twitch é "twitch:fulano" para o programa, e do YouTube, "youtube:fulano" (o ":" não existe em nome de
# usuário de nenhuma delas): o "joao" do TikTok e o "joao" da Twitch são pessoas diferentes, e ninguém vira mod criando
# uma conta com o nome de um mod da outra. Os do TikTok continuam sem nada na frente (como sempre foram).
TWITCH, YOUTUBE = "twitch:", "youtube:"
plataformas = set()  # as lives que o programa está lendo agora: "tiktok", "twitch" e/ou "youtube"
NOME_PLATAFORMA = {"tiktok": "TikTok", "twitch": "Twitch", "youtube": "YouTube"}
NA_PLATAFORMA = {"tiktok": "no TikTok", "twitch": "na Twitch", "youtube": "no YouTube"}
NA_FRENTE = {"tiktok": "", "twitch": TWITCH, "youtube": YOUTUBE}  # o que vai na frente do usuário
CODIGO_YOUTUBE = re.compile(r"UC[\w-]{22}")  # o código de um canal do YouTube (maiúsculas contam)


def canal_da_twitch(texto: str) -> str:
    """ "https://www.twitch.tv/Fulano/" ou "@Fulano" -> "fulano"."""
    texto = texto.strip().lower()
    texto = re.sub(r"^(https?://)?(www\.|m\.)?twitch\.tv/", "", texto)
    return texto.strip("/").lstrip("@#").strip()


def canal_do_youtube(texto: str) -> str:
    """ "https://www.youtube.com/@Fulano/live" ou "@Fulano" -> "fulano"; ".../channel/UC..." -> "UC...";
    ".../c/Fulano" -> "c/Fulano". O link de um vídeo não diz o canal: ""."""
    texto = urllib.parse.unquote(texto.strip())
    limpo = re.sub(r"^(https?://)?((www|m|studio)\.)?youtube\.com/", "", texto, flags=re.IGNORECASE)
    veio_de_link = limpo != texto
    limpo = re.split(r"[?#]", limpo)[0].strip("/")
    m = re.match(r"channel/(UC[\w-]{22})", limpo)
    if m or CODIGO_YOUTUBE.fullmatch(limpo):
        return m.group(1) if m else limpo
    m = re.match(r"(c|user)/([^/\s]+)", limpo)
    if m:
        return m.group(0)
    if "youtu.be/" in texto.lower() or (veio_de_link and re.match(r"(watch|live|shorts|playlist)\b", limpo)):
        return ""
    return limpo.split("/")[0].lstrip("@").strip().lower()


def plataforma_de(uid: str) -> str:
    return next((p for p, frente in NA_FRENTE.items() if frente and uid.lower().startswith(frente)), "tiktok")


def usuario_sem_plataforma(uid: str) -> str:
    return uid[len(NA_FRENTE[plataforma_de(uid)]):]


def usuario_escrito(texto: str) -> str:
    """Um usuário escrito à mão nas configurações: "@Fulano" -> "fulano", "youtube:@Fulano" -> "youtube:fulano"."""
    return texto.strip().lstrip("@").lower().replace(":@", ":")


def uid_citado(texto: str, plataforma: str) -> str:
    """O usuário que alguém citou num comando: "joao" é da mesma plataforma de quem mandou o comando;
    "twitch:joao", "youtube:joao" e "tiktok:joao" escolhem a plataforma."""
    alvo = texto.strip().lstrip("@").lower()
    for nome, frente in NA_FRENTE.items():
        if alvo.startswith(nome + ":"):
            return frente + alvo[len(nome) + 1:].strip().lstrip("@")
    return NA_FRENTE[plataforma] + alvo


ARQUIVO_APELIDOS = os.path.join(config.PASTA, "apelidos.txt")


def carregar_apelidos() -> dict:
    """Lê apelidos.txt a cada mensagem, para valer mesmo se editado durante a live."""
    apelidos = {}
    try:
        with open(ARQUIVO_APELIDOS, encoding="utf-8-sig") as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith("#") or "=" not in linha:
                    continue
                usuario, apelido = linha.split("=", 1)
                apelidos[usuario_escrito(usuario)] = apelido.strip()
    except (FileNotFoundError, UnicodeDecodeError):
        pass
    return apelidos


def limpar(texto: str) -> str:
    texto = re.sub(r"https?://\S+", "link", texto)
    texto = re.sub(r"(.)\1{4,}", r"\1\1\1", texto)  # "kkkkkkkkk" -> "kkk"
    return texto[:config.TAMANHO_MAXIMO].strip()


def tem_palavra_bloqueada(texto: str) -> bool:
    return any(p.lower() in texto.lower() for p in config.PALAVRAS_BLOQUEADAS)


def nome_para_falar(nome: str) -> str:
    """O nome do TikTok também é lido em voz alta e aparece na fila: com palavra bloqueada, não sai."""
    return "Alguém" if tem_palavra_bloqueada(nome) else nome


def lista_silenciados() -> set:
    return {usuario_escrito(u) for u in config.USUARIOS_SILENCIADOS}


def salvar_apelido(uid: str, apelido: str):
    """Grava (ou troca) o apelido da pessoa no apelidos.txt."""
    linhas = []
    try:
        with open(ARQUIVO_APELIDOS, encoding="utf-8-sig") as f:
            linhas = [l for l in f.read().splitlines()
                      if usuario_escrito(l.split("=", 1)[0]) != uid]
    except FileNotFoundError:
        pass
    linhas.append(f"{uid} = {apelido}")
    with open(ARQUIVO_APELIDOS, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


def copiar_texto(texto: str):
    """Copia o texto para a área de transferência do Windows (o mesmo do Ctrl+C)."""
    import ctypes
    from ctypes import wintypes
    k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = wintypes.LPVOID
    k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    u32.SetClipboardData.restype = wintypes.HANDLE
    u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    dados = texto.encode("utf-16-le") + b"\0\0"
    for _ in range(10):  # outro programa pode estar usando a área de transferência
        if u32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise OSError("área de transferência ocupada")
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(dados))  # GMEM_MOVEABLE
        ctypes.memmove(k32.GlobalLock(h), dados, len(dados))
        k32.GlobalUnlock(h)
        u32.SetClipboardData(13, h)  # CF_UNICODETEXT
    finally:
        u32.CloseClipboard()
INICIO = datetime.now(timezone.utc)  # scores e mensagens de antes disto não contam (acertado em acertar_inicio)


def acertar_inicio():
    """Acerta o INICIO pela hora da internet: com o relógio do computador errado, todas as
    mensagens e scores pareceriam de antes (ou de depois) de o programa abrir."""
    global INICIO
    from email.utils import parsedate_to_datetime
    try:
        pedido = urllib.request.Request("https://www.tiktok.com", method="HEAD",
                                        headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(pedido, timeout=5) as r:
            internet = parsedate_to_datetime(r.headers["Date"])
    except Exception:
        return  # sem internet não tem TikTok nem voz mesmo; fica o relógio do computador
    diferenca = internet - datetime.now(timezone.utc)
    INICIO += diferenca
    if abs(diferenca) > timedelta(minutes=2):
        minutos = round(diferenca.total_seconds() / 60)
        eventos.log(f"[o relógio do computador está {abs(minutos)} minutos "
              f"{'atrasado' if minutos > 0 else 'adiantado'}: usando a hora da internet]")


def numero(n, casas=0) -> str:
    """Formata no jeito brasileiro: 124519 -> 124.519, 6.55 -> 6,6."""
    return f"{n:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


donos = set()  # você em cada live: "seu_tiktok", "twitch:seu_canal", "youtube:seu_canal" (acertado em sessao)


def eh_moderador(uid: str, dono: str) -> bool:
    return uid == dono.lower() or uid in donos or uid in [usuario_escrito(m) for m in config.MODERADORES]


def silenciado(uid: str, dono: str) -> bool:
    return uid in lista_silenciados() and not eh_moderador(uid, dono)


def achar_pessoa(texto: str, plataforma: str) -> tuple:
    """O usuário de quem o mod citou, pelo @ ou pelo nome que aparece no chat (o mod só vê o nome).
    O usuário é procurado na plataforma de quem mandou o comando (ou na escrita: twitch:fulano); o nome, em todas.
    Devolve (usuário em minúsculo ou "", visto nesta live ou nos apelidos, tem mais de uma pessoa com o nome)."""
    usuario = uid_citado(texto, plataforma)
    alvo = texto.strip().lstrip("@").lower()
    apelidos = carregar_apelidos()
    with registros.trava:
        vistos = {uid.lower(): p["nome"] for uid, p in registros.pessoas.items()}
    if usuario in vistos or usuario in apelidos:
        return usuario, True, False
    achados = {uid for uid, nome in vistos.items() if nome.lower() == alvo}
    achados |= {uid for uid, apelido in apelidos.items() if apelido.lower() == alvo}
    if len(achados) > 1:
        return "", False, True
    if achados:
        return achados.pop(), True, False
    return ("" if " " in alvo else usuario), False, False


def processar_comentario(user, comentario: str, dono: str):
    """Um comentário do chat: comando ou mensagem para ler em voz alta."""
    nome = user.nick_name or user.unique_id
    uid = (user.unique_id or "").lower()
    nome = carregar_apelidos().get(uid, nome)
    msg = limpar(comentario)
    registros.registrar(user, mensagem=True)
    plataforma = plataforma_de(uid)
    # com mais de uma live ligada, a janela sempre mostra de onde veio
    origem = f"[{NOME_PLATAFORMA[plataforma]}] " if len(plataformas) > 1 else ""
    if silenciado(uid, dono):
        eventos.log(f"{origem}{nome} (silenciado): {comentario}", "chat")
        return
    eventos.log(f"{origem}{nome}: {comentario}", "chat")
    nome = nome_para_falar(nome)
    if comandos.tratar_comando(user, nome, comentario.strip(), dono):
        return
    if fala.pausado or not msg or tem_palavra_bloqueada(msg):
        return
    if config.LER_PLATAFORMA:
        onde = NA_PLATAFORMA[plataforma]
        texto = f"{nome}, {onde}, disse: {msg}" if config.LER_NOME else f"{onde[0].upper()}{onde[1:]}: {msg}"
    else:
        texto = f"{nome} disse: {msg}" if config.LER_NOME else msg
    fala.falar_chat(uid, texto)


lidos = set()  # ids das mensagens já lidas: se a conexão cai e volta, o TikTok pode mandar de novo


def comentario_repetido_ou_antigo(event) -> bool:
    """Mensagem que já foi lida, ou que foi escrita antes de o programa abrir."""
    common = getattr(event, "common", None)
    msg_id = getattr(common, "msg_id", 0)
    if msg_id:
        if msg_id in lidos:
            return True
        lidos.add(msg_id)
    criada = getattr(common, "create_time", 0) or 0
    if criada > 10 ** 11:  # o TikTok manda em milissegundos
        criada /= 1000
    # folga de 1 minuto para o relógio do computador não bater certinho com o do TikTok
    return 0 < criada < INICIO.timestamp() - 60
trava_chat = threading.RLock()  # TikTok, Twitch, YouTube e os atalhos chegam cada um na sua thread: um de cada vez
