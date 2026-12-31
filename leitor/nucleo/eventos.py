"""Avisos do núcleo para quem mostra o programa (a janela de console, ou o app).

O núcleo não escreve nada na tela: ele chama log() e emitir(), e quem mostra o programa ouve com ouvir().
Sem ninguém ouvindo o "log", ele sai no console com print (é o que acontece nos testes e no console).

Tipos de evento:
    "log"       (texto, tipo)  tipo: "chat" (mensagem do chat), "erro" (começa com ***) ou "info"
    "config"    ()             as configurações mudaram (pelo chat, pelo app ou pelo config.json)
    "pedidos"   ()             a fila de pedidos mudou (ou abriu/fechou)
    "estado"    (chave, valor) algo que aparece no app mudou: "tiktok", "twitch", "youtube", "mudo", "jogo"...
"""

import sys
import threading
import traceback

_ouvintes = {}  # tipo -> [funções]
_trava = threading.Lock()


def ouvir(tipo: str, funcao):
    with _trava:
        _ouvintes.setdefault(tipo, []).append(funcao)


def parar_de_ouvir(tipo: str, funcao):
    with _trava:
        if funcao in _ouvintes.get(tipo, []):
            _ouvintes[tipo].remove(funcao)


def emitir(tipo: str, *dados) -> bool:
    """Chama quem ouve esse tipo. Devolve se tinha alguém ouvindo. Um erro de quem ouve não para o núcleo."""
    with _trava:
        funcoes = list(_ouvintes.get(tipo, []))
    for f in funcoes:
        try:
            f(*dados)
        except Exception:
            traceback.print_exc(file=sys.stderr)
    return bool(funcoes)


def log(texto: str = "", tipo: str = ""):
    """Uma linha para a janela do programa. Linhas que começam com *** são avisos de erro."""
    texto = str(texto)
    if not tipo:
        tipo = "erro" if texto.lstrip().startswith("***") else "info"
    if not emitir("log", texto, tipo):
        print(texto, flush=True)
