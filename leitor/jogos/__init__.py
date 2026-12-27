"""Jogos com suporte especial. O escolhido fica em "jogo" no config.json ("nenhum" = qualquer jogo)."""

import threading

from leitor.jogos.base import ModuloJogo
from leitor.nucleo import eventos

NENHUM = "nenhum"
GENERICO = ModuloJogo()  # sem jogo escolhido: os textos e o comportamento de qualquer jogo
_trava = threading.Lock()
_iniciado = None         # o módulo que está rodando (None = nenhum, ou o programa ainda não começou)
_comecou = False         # depois de iniciar(), trocar o jogo no config já liga e desliga os módulos


def _modulos() -> dict:
    from leitor.jogos import osu
    return {"osu": osu.MODULO}


def disponiveis() -> dict:
    """id -> nome, para a lista do app (sem o "nenhum")."""
    return {i: m.nome for i, m in _modulos().items()}


def todos() -> list:
    return list(_modulos().values())


def ativo():
    """O módulo do jogo escolhido, ou None."""
    from leitor.nucleo import config
    return _modulos().get(config.JOGO)


def atual() -> ModuloJogo:
    """O escolhido, ou o GENERICO: para os textos (item, verbo...) que valem com ou sem jogo."""
    return ativo() or GENERICO


def iniciar():
    """O programa começou: liga o módulo do jogo escolhido."""
    global _comecou
    _comecou = True
    acertar()


def acertar():
    """Depois de mudar o config: se o jogo mudou, desliga o antigo e liga o novo."""
    global _iniciado
    if not _comecou:
        return
    with _trava:
        novo = ativo()
        if novo is _iniciado:
            return
        antigo, _iniciado = _iniciado, novo
    if antigo is not None:
        antigo.parar()
    if novo is not None:
        eventos.log(f"[jogo: {novo.nome}]")
        novo.iniciar()
    eventos.emitir("estado", "jogo", novo.id if novo else NENHUM)


def parar():
    global _iniciado
    with _trava:
        antigo, _iniciado = _iniciado, None
    if antigo is not None:
        antigo.parar()
