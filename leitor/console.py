"""Janela de console: escolher o usuário, modo de teste e o main."""


import atexit
import os
import re
import sys
import threading
import time
from datetime import datetime

from leitor.nucleo import atalhos
from leitor.nucleo import chat
from leitor.nucleo import config
from leitor.nucleo import efeitos
from leitor.nucleo import fala
from leitor import jogos
from leitor.nucleo import pedidos
from leitor.nucleo import registros
from leitor.plataformas import tiktok
from leitor.plataformas import twitch
from leitor import web


DONO_TESTE = "voce"  # no modo de teste, quem digita é o dono da live


def modo_teste():
    """Simula o chat sem live: cada linha digitada vira um comentário."""
    from types import SimpleNamespace
    dono = DONO_TESTE
    print("MODO DE TESTE: sem live, o que você digitar aqui entra como mensagem do chat.\n"
          "  oi                -> mensagem sua (você é o dono: pode usar os comandos de moderação)\n"
          "  Fulano: oi        -> mensagem de outra pessoa, chamada Fulano\n"
          "  #presente Rose    -> alguém manda o presente Rose (Fulano: #presente Rose também vale)\n"
          "  #curtidas 150     -> chegam 150 curtidas (para testar as metas de curtidas)\n"
          "  twitch Fulano: oi -> mensagem de Fulano na Twitch (twitch oi = você na Twitch;\n"
          "                       twitch Fulano: #presente Sub, ou Bits, ou Sub de presente)\n"
          "  sair (ou Ctrl+C)  -> fecha\n"
          "Atenção: apelidos e pedidos ficam gravados de verdade (apelidos.txt e pedidos.txt).\n")
    fala.falar("Modo de teste ligado.")
    efeitos.curtidas_total = 0  # no teste, a live começa sem curtidas
    while True:
        try:
            linha = input().strip()
        except (EOFError, KeyboardInterrupt):
            break
        if linha.lower() == "sair":
            break
        if not linha:
            continue
        m = re.fullmatch(r"#curtidas\s+(\d+)", linha, re.IGNORECASE)
        if m:
            efeitos.receber_curtidas(efeitos.curtidas_total + int(m.group(1)))
            print(f"[a live tem {chat.numero(efeitos.curtidas_total)} curtidas]")
            continue
        da_twitch = linha.lower().startswith("twitch ")
        if da_twitch:
            linha = linha[7:].strip()
        m = re.match(r"(\w+):\s+(.+)", linha)  # "Fulano: oi" (links como https://... não entram aqui)
        nome, texto = (m.group(1), m.group(2)) if m else ("Você", linha)
        uid = nome.lower() if m else dono
        dono_aqui = chat.TWITCH + dono if da_twitch else dono
        if da_twitch:
            uid = chat.TWITCH + uid
        if texto.lower().startswith("#presente "):
            efeitos.receber_presente(SimpleNamespace(unique_id=uid, nick_name=nome), texto[10:].strip(), None, False, 1,
                             dono_aqui)
            continue
        chat.processar_comentario(SimpleNamespace(unique_id=uid, nick_name=nome), texto, dono_aqui)


def tecla_em(segundos: int, texto: str) -> str:
    """Mostra o texto com a contagem ({} = segundos que faltam) e devolve a tecla apertada, em minúsculo
    ("" se o tempo acabou). Fora de uma janela do Windows não espera."""
    try:
        import msvcrt
    except ImportError:
        return ""
    if not sys.stdin.isatty():
        return ""
    fim = time.time() + segundos
    tecla = ""
    while (falta := fim - time.time()) > 0 and not tecla:
        print("\r" + texto.format(int(falta) + 1) + " ", end="", flush=True)
        if msvcrt.kbhit():
            tecla = msvcrt.getwch().lower()
        else:
            time.sleep(0.05)
    print("\n")
    return tecla


def descrever_lives(tiktok: str, twitch: str) -> str:
    """ "a live de @fulano e o chat de twitch.tv/fulano" """
    partes = ([f"a live de @{tiktok}"] if tiktok else []) + ([f"o chat de twitch.tv/{twitch}"] if twitch else [])
    return " e ".join(partes)


def eh_teste(usuario: str) -> bool:
    return usuario.lower() in ("teste", "--teste")


def escolher_usuario() -> tuple:
    """(usuário do TikTok, canal da Twitch), um dos dois pode ficar vazio. O TikTok vem da linha de comando,
    senão do config.json; o resto, do config.json. Sem nenhum dos dois, pergunta (e guarda).
    ("teste", "") é o modo de teste."""
    if len(sys.argv) > 1:
        usuario = sys.argv[1].strip().lstrip("@")
        return (usuario, "") if eh_teste(usuario) else (usuario, config.TWITCH_CANAL)
    if config.TIKTOK_USUARIO or config.TWITCH_CANAL:
        tecla = tecla_em(5, f"Entrando n{descrever_lives(config.TIKTOK_USUARIO, config.TWITCH_CANAL)[1:]} em {{}}s... "
                            f"(T = testar sem live, U = trocar de usuário)")
        if tecla == "t":
            return "teste", ""
        if tecla != "u":
            return config.TIKTOK_USUARIO, config.TWITCH_CANAL
    # a página abre já aqui, para dar para digitar o usuário nela também
    web.iniciar_pagina()
    while True:
        anterior_tiktok, anterior_twitch = config.TIKTOK_USUARIO, config.TWITCH_CANAL
        tiktok = ler_usuario("Seu usuário do TikTok (sem @; Enter = sem TikTok", "TIKTOK_USUARIO")
        if eh_teste(tiktok):
            return "teste", ""
        if (config.TIKTOK_USUARIO, config.TWITCH_CANAL) != (anterior_tiktok, anterior_twitch):  # salvo na página: vale o dela
            tiktok, twitch = config.TIKTOK_USUARIO, config.TWITCH_CANAL
        else:
            twitch = chat.canal_da_twitch(ler_usuario("Seu canal da Twitch (o que vem depois de twitch.tv/; "
                                                 "Enter = sem Twitch", "TWITCH_CANAL"))
        if tiktok or twitch:
            break
        print("Preencha pelo menos um dos dois: o usuário do TikTok ou o canal da Twitch.\n")
    if (tiktok, twitch) != (config.TIKTOK_USUARIO, config.TWITCH_CANAL):
        config.mudar_config({"tiktok_usuario": tiktok, "twitch_canal": twitch})
    print("Guardei: da próxima vez o programa já entra direto.\n")
    return tiktok, twitch


def ler_usuario(pergunta: str, opcao: str) -> str:
    """Pergunta aqui e, ao mesmo tempo, fica de olho na página de configurações: o que for preenchido primeiro
    vale. Se a página mudar o TikTok ou a Twitch, devolve a opção pedida (TIKTOK_USUARIO ou TWITCH_CANAL) como
    ficou nela. Fora de uma janela do Windows, só pergunta aqui."""
    anteriores = (config.TIKTOK_USUARIO, config.TWITCH_CANAL)
    pergunta += ", aqui ou na página de configurações): " if web.pagina_iniciada else "): "
    try:
        import msvcrt
    except ImportError:
        msvcrt = None
    if msvcrt is None or not sys.stdin.isatty():
        return input(pergunta).strip().lstrip("@")
    print(pergunta, end="", flush=True)
    digitado = ""
    while True:
        if (config.TIKTOK_USUARIO, config.TWITCH_CANAL) != anteriores:  # salvo pela página
            valor = vars(config)[opcao]
            print(f"\r{pergunta}{valor}{' ' * max(0, len(digitado) - len(valor))}")
            print("(preenchido na página de configurações)")
            return valor
        if not msvcrt.kbhit():
            time.sleep(0.05)
            continue
        c = msvcrt.getwch()
        if c in ("\x00", "\xe0"):  # setas e outras teclas especiais: vêm em dois pedaços, ignora
            msvcrt.getwch()
        elif c == "\x03":
            raise KeyboardInterrupt
        elif c in ("\r", "\n"):
            print()
            return digitado.strip().lstrip("@")
        elif c == "\x08":
            if digitado:
                digitado = digitado[:-1]
                print("\b \b", end="", flush=True)
        elif c.isprintable():
            digitado += c
            print(c, end="", flush=True)


def main():
    config.carregar_config()
    os.makedirs(config.PASTA_SONS, exist_ok=True)  # para a pessoa achar onde pôr os sons
    # antes de abrir o navegador e o tosu: as janelas deles roubam o foco e o T/U (ou o usuário
    # digitado na primeira vez) iria para elas em vez desta janela
    usuario, canal_twitch = escolher_usuario()
    web.iniciar_pagina()
    chat.acertar_inicio()
    jogos.iniciar()  # o osu! abre o tosu e começa a olhar o jogo
    atexit.register(jogos.parar)  # sai do chat do osu! direitinho ao fechar
    pedidos.carregar_creditos()
    pedidos.salvar_pedidos()  # a fila começa vazia: o pedidos.txt não pode continuar mostrando a da live anterior
    fala.adiantar_voz_local()
    teste = eh_teste(usuario)
    if teste:
        chat.donos.update({DONO_TESTE, chat.TWITCH + DONO_TESTE})
        chat.plataformas.update({"tiktok", "twitch"})
    else:
        chat.donos.update(([usuario.lower()] if usuario else []) + ([chat.TWITCH + canal_twitch] if canal_twitch else []))
        chat.plataformas.update((["tiktok"] if usuario else []) + (["twitch"] if canal_twitch else []))
    # os atalhos mandam os comandos como você no TikTok (ou na Twitch, se só ela estiver ligada)
    atalhos.iniciar_atalho(DONO_TESTE if teste else usuario or chat.TWITCH + canal_twitch)
    if teste:
        threading.Thread(target=fala.narrador, daemon=True).start()
        return modo_teste()

    os.makedirs(config.PASTA_REGISTROS, exist_ok=True)
    registros.apagar_registros_antigos()
    arquivo =os.path.join(config.PASTA_REGISTROS, f"live_{datetime.now():%Y-%m-%d_%H-%M}.csv")

    threading.Thread(target=fala.narrador, daemon=True).start()
    threading.Thread(target=registros.salvador_automatico, args=(arquivo,), daemon=True).start()
    if canal_twitch:
        efeitos.presentes_vistos.extend([twitch.PRESENTE_BITS, twitch.PRESENTE_SUB, twitch.PRESENTE_SUB_DE_PRESENTE])  # a página já sugere
        threading.Thread(target=twitch.ficar_na_twitch, args=(canal_twitch,), daemon=True).start()
    try:
        if usuario:
            tiktok.ler_tiktok(usuario)
        else:
            print(f"Conectando a twitch.tv/{canal_twitch}... (Ctrl+C para sair)")
            try:
                while True:  # a Twitch fica na thread dela; aqui só espera o Ctrl+C
                    time.sleep(1)
            except KeyboardInterrupt:
                print()
    finally:
        try:
            registros.salvar(arquivo)
        except PermissionError:
            print("Feche a planilha no Excel para salvar a versão final.")
        if registros.pessoas:
            print(f"\nRegistro salvo em: {arquivo}")
    if getattr(sys, "frozen", False):  # no .exe a janela fecharia sem dar tempo de ler
        input("Pressione Enter para sair...")
