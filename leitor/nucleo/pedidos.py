"""Fila de pedidos e os pedidos ganhos com presente."""


import json
import os
import threading

from leitor.nucleo import eventos
from leitor.nucleo import config
from leitor.nucleo import fala
from leitor import jogos
from leitor.nucleo import chat


# ---------------- Fila de pedidos ----------------
# Qualquer texto vale como pedido. O jogo escolhido (jogos/) pode entender o pedido (o osu! acha o link do
# mapa) e abrir ele no jogo; sem jogo, o !proximo só fala de quem é e o que pediu.
ARQUIVO_PEDIDOS = os.path.join(config.PASTA, "pedidos.txt")
pedidos = []            # [{"uid", "nome", "texto", "url", "titulo", "pago"}], na ordem em que chegaram
pedidos_abertos = True  # !fecharpedidos / !abrirpedidos
# PEDIR_COM_PRESENTE: quantos pedidos cada pessoa ainda pode fazer. Fica gravado, porque a pessoa pagou:
# se o programa fechar, ou a live acabar antes de ela pedir, o crédito continua lá na próxima.
ARQUIVO_CREDITOS = os.path.join(config.PASTA, "pedidos_por_presente.json")
creditos = {}           # usuário em minúsculo -> pedidos que a pessoa ainda pode fazer
creditos_gravados = {}  # o que está no arquivo: creditos + os pedidos pagos que ainda estão na fila
# PRESENTE_GERAL_LIVES: os pedidos que ninguém usou vão para o geral, que fica em creditos como se fosse uma
# pessoa (o * não existe em nome de usuário do TikTok). "lotes" guarda em qual live cada um chegou.
GERAL = "*geral*"
CHAVE_LIVES = "*lives*"
lives = {"numero": 0, "sala": "", "lotes": {}}  # lotes: usuário -> {número da live (texto): quantos pedidos}
trava_creditos = threading.RLock()


def carregar_creditos():
    global creditos, creditos_gravados, lives
    try:
        with open(ARQUIVO_CREDITOS, encoding="utf-8") as f:
            dados = json.load(f)
        creditos = {str(u).lower(): n for u, n in dados.items() if isinstance(n, int) and n > 0}
        guardado = dados.get(CHAVE_LIVES)
        if isinstance(guardado, dict):
            lotes = guardado.get("lotes")
            lives = {"numero": int(guardado.get("numero", 0)), "sala": str(guardado.get("sala", "")),
                     "lotes": {u: {str(int(live)): int(n) for live, n in lote.items()}
                               for u, lote in (lotes if isinstance(lotes, dict) else {}).items()}}
        creditos_gravados = dados
        acertar_lotes()
    except FileNotFoundError:
        pass
    except (ValueError, TypeError, OSError, AttributeError) as e:
        eventos.log(f"*** Não consegui ler {os.path.basename(ARQUIVO_CREDITOS)} ({e}). Os pedidos por presente "
              f"começam do zero; o arquivo só é regravado no próximo presente.")


def acertar_lotes():
    """Deixa os lotes com a mesma soma dos créditos. O que sobra sem lote (arquivo de uma versão antiga, mexido
    à mão, ou pedido que voltou da fila) conta como desta live; gastou um, todos recomeçam desta."""
    numero = str(lives["numero"])
    for uid in [u for u in lives["lotes"] if u not in creditos]:
        del lives["lotes"][uid]
    for uid, n in creditos.items():
        if uid == GERAL:
            continue
        lote = lives["lotes"].get(uid, {})
        falta = n - sum(lote.values())
        if falta > 0:
            lote[numero] = lote.get(numero, 0) + falta
        elif falta < 0:
            lote = {numero: n}
        lives["lotes"][uid] = lote


def comecou_live(sala) -> int:
    """Conectou numa live. Se for uma nova (cair e voltar, ou reabrir o programa, é a mesma sala), manda para o
    geral os pedidos de quem passou PRESENTE_GERAL_LIVES lives inteiras sem pedir, sem contar a live em que o
    presente chegou. Só contam as lives que começam com o pedido por presente ligado.
    Devolve quantos foram."""
    sala = str(sala or "")
    if not sala or sala == lives["sala"]:
        return 0
    with trava_creditos:
        acertar_lotes()
        lives["sala"] = sala
        total = 0
        if config.PEDIR_COM_PRESENTE:
            lives["numero"] += 1
        if config.PEDIR_COM_PRESENTE and config.PRESENTE_GERAL_LIVES:
            for uid, lote in list(lives["lotes"].items()):
                velhos = [x for x in lote if lives["numero"] - 1 - int(x) >= config.PRESENTE_GERAL_LIVES]
                n = sum(lote.pop(x) for x in velhos)
                if not n:
                    continue
                total += n
                creditos[uid] -= n
                if not creditos[uid]:
                    del creditos[uid], lives["lotes"][uid]
                eventos.log(f"[{n} {'pedido' if n == 1 else 'pedidos'} de @{uid} {'foi' if n == 1 else 'foram'} para o geral]")
            if total:
                creditos[GERAL] = creditos.get(GERAL, 0) + total
        gravar_creditos()
        return total


def renovar_creditos(uid: str):
    """A pessoa fez um pedido: as lives dos que ela ainda tem voltam a contar desta."""
    with trava_creditos:
        if uid in creditos and uid != GERAL:
            lives["lotes"][uid] = {str(lives["numero"]): creditos[uid]}
            gravar_creditos()


def gravar_creditos():
    """Grava os créditos (com a trava_creditos na mão). Um pedido pago que ainda está na fila conta como
    crédito no arquivo: a fila zera ao fechar o programa, e assim a pessoa pode pedir de novo na próxima live."""
    global creditos_gravados
    dados = dict(creditos)
    for p in list(pedidos):
        if p.get("pago"):
            dados[p["pago"]] = dados.get(p["pago"], 0) + 1
    if not dados and not creditos_gravados:
        return
    dados[CHAVE_LIVES] = json.loads(json.dumps(lives))  # uma cópia
    if dados == creditos_gravados:
        return
    try:
        with open(ARQUIVO_CREDITOS, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        creditos_gravados = dados
    except OSError as e:
        eventos.log(f"*** Não consegui gravar {os.path.basename(ARQUIVO_CREDITOS)} ({e}).")


def mudar_creditos(uid: str, quanto: int) -> int:
    """Soma (ou tira, com negativo) pedidos da pessoa e grava. Devolve quantos ela tem agora."""
    with trava_creditos:
        n = max(0, creditos.get(uid, 0) + quanto)
        if n:
            creditos[uid] = n
        else:
            creditos.pop(uid, None)
        acertar_lotes()
        gravar_creditos()
        return n


def devolver_credito(p: dict):
    """Pedido pago com presente que saiu da fila sem ser atendido (!cancelar, !remover, !zerarpedidos)."""
    if p.get("pago"):
        mudar_creditos(p["pago"], 1)  # para quem pagou: a pessoa ou o geral


def novo_pedido(uid: str, nome: str, texto: str, pago: str = "") -> dict:
    """O pedido, com o que o jogo escolhido entende dele (o link do mapa, no osu!).
    pago: de quem é o pedido ganho com presente que foi gasto (a pessoa ou o GERAL)."""
    entendido = jogos.atual().entender_pedido(texto) or {}
    return {"uid": uid, "nome": nome, "texto": texto, "url": entendido.get("url", ""),
            "titulo": entendido.get("titulo", ""), "pago": pago}


def fila_ligada() -> bool:
    """A fila só desliga (FILA_PEDIDOS false) num jogo que recebe os pedidos direto, como o osu!."""
    return config.FILA_PEDIDOS or not jogos.atual().manda_direto


def quantos(n: int) -> str:
    """ "1 mapa", "3 mapas" (ou pedido/pedidos, sem jogo)."""
    item = jogos.atual().item
    return f"{n} {item[0] if n == 1 else item[1]}"


def um_ou_quantos(n: int) -> str:
    """ "um mapa", "3 mapas" (ou pedido/pedidos, sem jogo)."""
    return f"um {jogos.atual().item[0]}" if n == 1 else quantos(n)


def abrir_ou_fechar(abertos: bool):
    """!abrirpedidos / !fecharpedidos (e o botão do app)."""
    global pedidos_abertos
    pedidos_abertos = abertos
    eventos.emitir("pedidos")


def guardar_pedido(p: dict):
    """Fila desligada e o pedido não chegou ao jogo: guarda na fila para não se perder (sem o limite da
    fila nem o de um por pessoa, porque a pessoa já foi atendida). Sai com o !proximo."""
    pedidos.append(p)
    salvar_pedidos()
    if not fala.pausado:
        fala.falar(f"Pedido de {p['nome']} guardado na fila: não consegui mandar para o {jogos.atual().nome_falado}.")


def salvar_pedidos():
    """Mantém o pedidos.txt atualizado, para você ver a fila durante a live (e os créditos dos pedidos pagos)."""
    with trava_creditos:
        gravar_creditos()
    try:
        with open(ARQUIVO_PEDIDOS, "w", encoding="utf-8") as f:
            for i, p in enumerate(pedidos, 1):
                f.write(f"{i}. {p['nome']} (@{p['uid']}): {p['texto']}\n" + (f"   {p['url']}\n" if p["url"] else ""))
    except OSError:
        pass
    eventos.emitir("pedidos")


trava_proximo = threading.Lock()  # o !proximo do chat e o atalho de teclado ao mesmo tempo


def proximo_pedido():
    """Manda o próximo pedido da fila (o !proximo, também pelos ATALHOS)."""
    with trava_proximo:
        if not pedidos:
            fala.falar("Não tem nenhum pedido na fila.")
            return
        p = pedidos.pop(0)
        salvar_pedidos()
    jogo = jogos.ativo()
    eventos.log(f"[pedido de {p['nome']}: {p['texto']}]" + (f"\n  {p['url']}" if p["url"] else ""))
    if jogo:  # o jogo abre o pedido (o osu! manda no seu chat do osu!, o que leva uns segundos)
        threading.Thread(target=jogo.abrir_pedido, args=(p,), daemon=True).start()
        fala.falar(f"Próximo pedido, de {p['nome']}. Faltam {len(pedidos)}.")
    else:  # sem jogo, quem atende o pedido é você: a voz fala o que foi pedido
        fala.falar(f"Próximo pedido, de {p['nome']}: {chat.limpar(p['texto'])}. Faltam {len(pedidos)}.")


def remover(posicao: int):
    """Tira da fila o pedido da posição (1 = o primeiro), sem atender. Devolve o pedido, ou None."""
    with trava_proximo:
        if not 1 <= posicao <= len(pedidos):
            return None
        p = pedidos.pop(posicao - 1)
        salvar_pedidos()
    devolver_credito(p)
    eventos.log(f"[pedido removido, de {p['nome']}: {p['texto']}]")
    return p


def zerar():
    with trava_proximo:
        tirados = list(pedidos)
        pedidos.clear()
        salvar_pedidos()
    for p in tirados:
        devolver_credito(p)


def avisar_geral(foram: int):
    if foram:
        fala.falar(f"{foram} {'pedido' if foram == 1 else 'pedidos'} de presente que ninguém usou "
              f"{'foi' if foram == 1 else 'foram'} para o geral. Qualquer um pode usar com exclamação pedir.")
