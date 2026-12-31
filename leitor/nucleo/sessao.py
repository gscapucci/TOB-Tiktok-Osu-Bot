"""Liga e desliga o programa: o que o app chama ao abrir, conectar, testar sem live e fechar.

preparar()     uma vez, quando o app abre: config, voz, jogo, pedidos por presente
conectar()     começa a ler as lives (TikTok, Twitch e/ou YouTube, do config) ou, com teste=True, o modo de teste
desconectar()  para de ler as lives
encerrar()     o app vai fechar: desconecta, salva a planilha e desliga o jogo (sai do chat do osu!)
simular(linha) no modo de teste: a linha vira uma mensagem do chat (veja AJUDA_TESTE)
"""

import os
import re
import threading
from datetime import datetime
from types import SimpleNamespace

from leitor import jogos
from leitor.nucleo import atalhos, chat, config, efeitos, eventos, fala, pedidos, registros
from leitor.plataformas import tiktok, twitch, youtube

DONO_TESTE = "voce"  # no modo de teste, quem digita é o dono da live
AJUDA_TESTE = ("oi  →  mensagem sua (você é o dono: pode usar os comandos de moderação)\n"
               "Fulano: oi  →  mensagem de outra pessoa\n"
               "#presente Rose  →  alguém manda o presente Rose (Fulano: #presente Rose também vale)\n"
               "#curtidas 150  →  chegam 150 curtidas\n"
               "twitch Fulano: oi  →  mensagem na Twitch (twitch Fulano: #presente Sub, ou Bits)\n"
               "youtube Fulano: oi  →  mensagem no YouTube (youtube Fulano: #presente Super Chat, ou Membro)")

_trava = threading.Lock()
_preparado = False
modo = ""            # "" (desconectado), "live" ou "teste"
_salvador = None


def preparar():
    global _preparado
    if _preparado:
        return
    _preparado = True
    config.carregar_config()
    os.makedirs(config.PASTA_SONS, exist_ok=True)  # para a pessoa achar onde pôr os sons
    os.makedirs(config.PASTA_REGISTROS, exist_ok=True)
    registros.apagar_registros_antigos()
    threading.Thread(target=chat.acertar_inicio, daemon=True, name="relógio").start()
    pedidos.carregar_creditos()
    pedidos.salvar_pedidos()  # a fila começa vazia: o pedidos.txt não pode continuar mostrando a da live anterior
    fala.adiantar_voz_local()
    threading.Thread(target=fala.narrador, daemon=True, name="narrador").start()
    jogos.iniciar()  # o osu! abre o tosu e começa a olhar o jogo


def _salvar_planilha_sempre():
    """Thread: salva a planilha da live a cada 5 segundos (só depois de conectar de verdade)."""
    import time
    while True:
        time.sleep(5)
        if registros.arquivo_atual:
            try:
                registros.salvar(registros.arquivo_atual)
            except PermissionError:
                pass  # aberta no Excel; tenta de novo depois


def conectar(teste: bool = False) -> str:
    """Começa a ler as lives do config (ou o modo de teste). Devolve "" ou o motivo de não dar."""
    global modo, _salvador
    usuario, canal, canal_yt = config.TIKTOK_USUARIO.strip(), config.TWITCH_CANAL.strip(), config.YOUTUBE_CANAL.strip()
    # você em cada live que está preenchida, na ordem em que os atalhos escolhem
    voce = {p: chat.NA_FRENTE[p] + u.lower() for p, u in (("tiktok", usuario), ("twitch", canal), ("youtube", canal_yt))
            if u}
    if not teste and not voce:
        return "Preencha o seu usuário do TikTok, o canal da Twitch ou o do YouTube em Configurações."
    desconectar()
    with _trava:
        chat.donos.clear()
        chat.plataformas.clear()
        if teste:
            chat.donos.update(frente + DONO_TESTE for frente in chat.NA_FRENTE.values())
            chat.plataformas.update(chat.NA_FRENTE)
            efeitos.curtidas_total = 0  # no teste, a live começa sem curtidas
            dono = DONO_TESTE
        else:
            chat.donos.update(voce.values())
            chat.plataformas.update(voce)
            dono = next(iter(voce.values()))
        # os atalhos mandam os comandos como você no TikTok (ou na Twitch, ou no YouTube, se não tiver TikTok)
        atalhos.iniciar_atalho(dono)
        modo = "teste" if teste else "live"
    eventos.emitir("estado", "modo", modo)
    if teste:
        eventos.log("MODO DE TESTE: o que você escrever na caixa de baixo entra como mensagem do chat.\n" + AJUDA_TESTE)
        fala.falar("Modo de teste ligado.")
        return ""
    if not registros.arquivo_atual:  # uma planilha por vez que o app abre
        registros.arquivo_atual = os.path.join(config.PASTA_REGISTROS, f"live_{datetime.now():%Y-%m-%d_%H-%M}.csv")
    if _salvador is None:
        _salvador = threading.Thread(target=_salvar_planilha_sempre, daemon=True, name="planilha")
        _salvador.start()
    sugestoes = ((twitch.PRESENTE_BITS, twitch.PRESENTE_SUB, twitch.PRESENTE_SUB_DE_PRESENTE) if canal else ()) + (
        youtube.PRESENTES if canal_yt else ())
    for p in sugestoes:
        if p not in efeitos.presentes_vistos:
            efeitos.presentes_vistos.append(p)  # o app já sugere
    if canal:
        twitch.iniciar(canal)
    if canal_yt:
        youtube.iniciar(canal_yt)
    if usuario:
        tiktok.iniciar(usuario)
    return ""


def desconectar():
    global modo
    if not modo:
        return
    tiktok.parar()
    twitch.parar()
    youtube.parar()
    salvar_planilha()
    modo = ""
    eventos.emitir("estado", "modo", modo)
    for plataforma in chat.NA_FRENTE:
        eventos.emitir("estado", plataforma, "desligado")


def salvar_planilha() -> str:
    """Devolve onde salvou, ou "" (ou o aviso, se a planilha estiver aberta no Excel)."""
    if not registros.arquivo_atual:
        return ""
    try:
        registros.salvar(registros.arquivo_atual)
    except PermissionError:
        return "Feche a planilha no Excel para salvar a versão final."
    return registros.arquivo_atual if registros.pessoas else ""


def encerrar() -> str:
    """O app vai fechar. Devolve o aviso da planilha, se tiver."""
    desconectar()
    aviso = salvar_planilha()
    jogos.parar()
    return aviso


def simular(linha: str):
    """Modo de teste: cada linha vira um comentário (veja AJUDA_TESTE)."""
    linha = linha.strip()
    if not linha:
        return
    with chat.trava_chat:
        m = re.fullmatch(r"#curtidas\s+(\d+)", linha, re.IGNORECASE)
        if m:
            efeitos.receber_curtidas((efeitos.curtidas_total or 0) + int(m.group(1)))
            eventos.log(f"[a live tem {chat.numero(efeitos.curtidas_total or 0)} curtidas]")
            return
        frente = ""
        m = re.match(r"(twitch|youtube)\s+(.+)", linha, re.IGNORECASE)
        if m:
            frente, linha = chat.NA_FRENTE[m.group(1).lower()], m.group(2).strip()
        m = re.match(r"(\w+):\s+(.+)", linha)  # "Fulano: oi" (links como https://... não entram aqui)
        nome, texto = (m.group(1), m.group(2)) if m else ("Você", linha)
        uid = frente + (nome.lower() if m else DONO_TESTE)
        dono = frente + DONO_TESTE
        user = SimpleNamespace(unique_id=uid, nick_name=nome)
        if texto.lower().startswith("#presente "):
            efeitos.receber_presente(user, texto[10:].strip(), None, False, 1, dono)
            return
        chat.processar_comentario(user, texto, dono)

