"""Atalhos de teclado (Windows)."""


import sys
import threading

from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import comandos
from leitor.nucleo import config


# ---------------- Atalhos de teclado (Windows) ----------------
# Cada tecla dos ATALHOS faz o mesmo que você mandar um comando no chat. Ela é registrada no Windows
# (RegisterHotKey): funciona com o osu! ou qualquer outra janela na frente. O Windows entrega a tecla só para
# o programa, então o jogo não a recebe: escolha as que você não usa nele.
MODIFICADORES = {"ctrl": 0x2, "alt": 0x1, "shift": 0x4, "win": 0x8}
TECLAS_ESPECIAIS = {"espaco": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "insert": 0x2D,
                    "delete": 0x2E, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
                    "cima": 0x26, "baixo": 0x28, "esquerda": 0x25, "direita": 0x27, "pause": 0x13,
                    "scrolllock": 0x91, "printscreen": 0x2C,
                    **{f"f{n}": 0x6F + n for n in range(1, 25)},
                    **{f"num{n}": 0x60 + n for n in range(10)}}
OUTROS_NOMES_TECLA = {"space": "espaco", "espaço": "espaco", "up": "cima", "down": "baixo", "left": "esquerda",
                      "right": "direita"}
WM_HOTKEY, WM_TROCAR_ATALHO = 0x0312, 0x8001  # 0x8001 = WM_APP + 1: aviso nosso para trocar as teclas
id_thread_atalho = None
_iniciou = threading.Event()
DONO = ""  # você no TikTok (ou "twitch:seu_canal", "youtube:seu_canal"): os atalhos mandam os comandos como se fosse você no chat


def nome_do_atalho(texto: str):
    """ "Alt + Ctrl + N" -> "ctrl+alt+n" (sempre do mesmo jeito, para achar teclas repetidas).
    None se não der para entender."""
    *mods, tecla = [p.strip().lower() for p in texto.replace(" ", "").split("+")]
    tecla = OUTROS_NOMES_TECLA.get(tecla, tecla)
    if not tecla or any(m not in MODIFICADORES for m in mods) or len(set(mods)) != len(mods):
        return None
    if not (len(tecla) == 1 and tecla.isascii() and tecla.isalnum()) and tecla not in TECLAS_ESPECIAIS:
        return None
    return "+".join([m for m in MODIFICADORES if m in mods] + [tecla])


def ler_atalho(texto: str) -> tuple:
    """ "ctrl+alt+n" (já passado por nome_do_atalho) -> (modificadores, código da tecla) para o Windows."""
    *mods, tecla = texto.split("+")
    codigo = ord(tecla.upper()) if len(tecla) == 1 else TECLAS_ESPECIAIS[tecla]
    return sum(MODIFICADORES[m] for m in mods), codigo


def comando_do_atalho(texto: str) -> str:
    """ "!vol 50" -> "vol 50": guardado sem o prefixo, para continuar valendo se o PREFIXO mudar."""
    texto = texto.strip()
    if texto.startswith(config.PREFIXO):
        texto = texto[len(config.PREFIXO):]
    return texto.lstrip("!").strip()


def conferir_atalhos(atalhos: dict) -> tuple:
    """Confere os ATALHOS do config.json ou do app. Devolve (atalhos, avisos)."""
    certos, avisos = {}, []
    for tecla, comando in atalhos.items():
        nome = nome_do_atalho(tecla)
        if not nome:
            avisos.append(f"atalho \"{tecla}\": não entendi a tecla. Use teclas como ctrl+alt+n, ctrl+shift+p, "
                          "pause ou f13. Ignorei esse atalho.")
            continue
        comando = comando_do_atalho(comando)
        if not comando:
            avisos.append(f"atalho \"{tecla}\": falta o comando, como \"proximo\" ou \"volume 50\". "
                          "Ignorei esse atalho.")
            continue
        if nome in certos:
            avisos.append(f"a tecla {nome} aparece em mais de um atalho. Ficou o último: {config.PREFIXO}{comando}.")
        certos[nome] = comando
    return certos, avisos


def comando_base(comando: str) -> str:
    """ "vol 50" -> "volume" (o comando de verdade, sem o que vem depois e sem o nome curto)."""
    partes = comando.split(maxsplit=1)
    primeiro = partes[0].lower() if partes else ""
    return comandos.apelidos_comando().get(primeiro, primeiro)


def atalhos_sem_comando() -> list:
    """Avisos dos ATALHOS que mandam um comando que não existe (escrita errada, ou som que foi apagado)."""
    return [f"o atalho {tecla} manda {config.PREFIXO}{comando}, mas não existe esse comando nem esse som."
            for tecla, comando in config.ATALHOS.items()
            if comando_base(comando) not in comandos.todos_comandos() and comando_base(comando) not in config.SONS]


def usar_atalho(tecla: str, comando: str):
    """Apertaram a tecla: faz o mesmo que você mandar o comando no chat."""
    from types import SimpleNamespace
    eventos.log(f"[atalho {tecla}: {config.PREFIXO}{comando}]")
    cmd = comando_base(comando)
    if comandos.desativado(cmd):
        eventos.log(f"  ({config.PREFIXO}{cmd} está desligado: ligue de novo para o atalho funcionar)")
        return
    nome = chat.usuario_sem_plataforma(DONO)
    apelido = chat.carregar_apelidos().get(DONO.lower(), nome)
    with chat.trava_chat:
        era_comando = comandos.tratar_comando(SimpleNamespace(unique_id=DONO, nick_name=nome), chat.nome_para_falar(apelido),
                                     config.PREFIXO + comando, DONO)
    if not era_comando:
        if cmd in config.SONS:
            eventos.log(f"*** O atalho {tecla} toca o som {config.PREFIXO}{cmd}, mas o arquivo dele não está na pasta sons.")
        else:
            eventos.log(f"*** O atalho {tecla} manda {config.PREFIXO}{comando}, mas não existe esse comando nem esse som. "
                  "Troque em Comandos e atalhos.")


def vigia_atalho():
    """Espera os ATALHOS. Quando eles mudam (app ou chat), mudar_config avisa e ele troca as teclas."""
    global id_thread_atalho
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    id_thread_atalho = kernel32.GetCurrentThreadId()
    msg = wintypes.MSG()
    user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # cria a fila de mensagens desta thread
    registrados = {}  # id no Windows -> (tecla, comando), só os que o Windows aceitou
    valendo = None    # os ATALHOS de quando as teclas foram registradas

    def registrar_atalhos():
        nonlocal valendo
        for i in registrados:
            user32.UnregisterHotKey(None, i)
        registrados.clear()
        valendo = dict(config.ATALHOS)
        ocupadas = []
        for i, (tecla, comando) in enumerate(valendo.items(), 1):
            mods, codigo = ler_atalho(tecla)
            if user32.RegisterHotKey(None, i, mods | 0x4000, codigo):  # 0x4000: segurar não repete
                registrados[i] = (tecla, comando)
            else:
                ocupadas.append(tecla)
        if registrados:
            eventos.log("Atalhos de teclado: " + ", ".join(f"{t} = {config.PREFIXO}{c}" for t, c in registrados.values()))
        if ocupadas:
            eventos.log(f"*** Não consegui usar {'a tecla' if len(ocupadas) == 1 else 'as teclas'} {', '.join(ocupadas)}: "
                  "outro programa já usa. Escolha outra em Comandos e atalhos.")

    registrar_atalhos()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == WM_HOTKEY and msg.wParam in registrados:
            tecla, comando = registrados[msg.wParam]
            try:
                usar_atalho(tecla, comando)
            except Exception as e:  # um erro aqui não pode desligar os atalhos
                eventos.log(f"*** Erro no atalho {tecla}: {e}")
        elif msg.message == WM_TROCAR_ATALHO and valendo != config.ATALHOS:
            registrar_atalhos()


def trocar_atalho():
    if id_thread_atalho:
        import ctypes
        ctypes.windll.user32.PostThreadMessageW(id_thread_atalho, WM_TROCAR_ATALHO, 0, 0)


def iniciar_atalho(dono: str):
    """Os atalhos mandam os comandos como o dono (você). A thread das teclas começa uma vez só."""
    global DONO
    DONO = dono
    if sys.platform == "win32" and not _iniciou.is_set():
        _iniciou.set()
        threading.Thread(target=vigia_atalho, daemon=True, name="atalhos").start()
