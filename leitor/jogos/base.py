"""O que um jogo com suporte especial acrescenta ao programa (o osu! é o primeiro).

Sem jogo escolhido (config "jogo": "nenhum"), o programa funciona com qualquer jogo: chat, voz, sons,
presentes e a fila de pedidos, que aceita qualquer texto. Um módulo de jogo pode:
  - ter comandos próprios (o osu! tem !np, !pp, !rank, !recorde e !avisos);
  - entender os pedidos (o osu! transforma link, código ou nome num link do mapa) e abri-los no jogo;
  - mandar os pedidos direto para o jogo, sem fila (o osu! manda no seu chat do osu!);
  - ter opções próprias, guardadas em "jogos": {"id": {...}} no config.json;
  - rodar algo enquanto está escolhido (o osu! abre o tosu e avisa mapa novo e recorde).
"""

from dataclasses import dataclass
from typing import Callable


@dataclass
class Chamada:
    """Quem usou um comando de jogo e como responder."""
    nome: str                    # o nome que a voz fala (com o apelido)
    uid: str                     # o usuário, em minúsculo ("twitch:fulano" na Twitch, "youtube:fulano" no YouTube)
    arg: str                     # o que veio depois do comando
    eh_mod: bool
    dizer: Callable[[str], None]  # responde pela voz


@dataclass
class Comando:
    nome: str
    descricao: str
    funcao: Callable[[Chamada], None]
    so_mods: bool = False        # só você e os moderadores
    apelidos: tuple = ()         # nomes curtos: ("mapa",) faz o !mapa valer como o !np
    falado: str = ""             # como a voz fala o nome, se for diferente


@dataclass
class Opcao:
    chave: str
    padrao: object               # o tipo do padrão é o tipo que a opção aceita
    rotulo: str
    explicacao: str = ""
    secreta: bool = False        # senha: o app nunca mostra a salva


class ModuloJogo:
    id = ""
    nome = ""                    # como aparece no app: "osu!"
    nome_falado = ""             # como a voz fala: "osu"
    # como a voz chama o que se pede. Sem jogo: "fazer um pedido", "2 pedidos"
    verbo = "fazer"
    item = ("pedido", "pedidos")
    de_item = ""                 # "cada presente vale um pedido de mapa"
    dica_pedido = "o que você quer pedir"  # !pedir sem nada: "manda ... depois do comando"
    formato_pedido = "seu pedido"  # na Janela da fila: "Peça com !pedir <seu pedido>"
    manda_direto = False         # sabe mandar o pedido direto para o jogo (fila desligada)
    destino_direto = ""          # para onde: "o chat do osu"
    descricoes = {}              # descrição de comandos do núcleo que mudam com o jogo (pedir, proximo...)
    opcoes = []                  # [Opcao]

    def comandos(self) -> list:
        return []

    def iniciar(self):
        """O jogo foi escolhido (ou o programa abriu com ele escolhido)."""

    def parar(self):
        """Outro jogo foi escolhido."""

    def entender_pedido(self, texto: str) -> dict:
        """O que o jogo entende do pedido: {"url": ..., "titulo": ...}. Vazio = só o texto."""
        return {}

    def abrir_pedido(self, pedido: dict, navegador: bool = True):
        """Abre o pedido no jogo (roda numa thread). navegador=False: a fila está desligada e o pedido veio
        direto; se não der para mandar, guarde com pedidos.guardar_pedido em vez de abrir o navegador."""

    def status(self) -> str:
        """Uma linha para o app: "tosu conectado", "tosu fechado"..."""
        return ""

    # ---- opções guardadas em config.JOGOS[id] ----
    def padroes(self) -> dict:
        return {o.chave: o.padrao for o in self.opcoes}

    def opcao(self, chave: str):
        from leitor.nucleo import config
        return config.JOGOS.get(self.id, {}).get(chave, self.padroes()[chave])

    def mudar(self, mudancas: dict) -> list:
        from leitor.nucleo import config
        return config.mudar_config({"jogos": {**config.JOGOS, self.id: {**config.JOGOS.get(self.id, {}), **mudancas}}})
