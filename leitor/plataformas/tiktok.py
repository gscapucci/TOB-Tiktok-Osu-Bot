"""Live do TikTok."""


import time

from TikTokLive import TikTokLiveClient
from TikTokLive.client.errors import UserNotFoundError, UserOfflineError
from TikTokLive.events import CommentEvent, ConnectEvent, DisconnectEvent, GiftEvent, JoinEvent, LikeEvent

from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import efeitos
from leitor.nucleo import fala
from leitor.nucleo import pedidos
from leitor.nucleo import registros


ESPERA_LIVE_OFFLINE = 30   # segundos entre uma tentativa e outra enquanto a live não começa
ESPERA_RECONEXAO = (5, 10, 20, 40, 60)  # depois de um erro: espera cada vez mais, até 60s


def esperar(segundos: float):
    """Espera mostrando a contagem na mesma linha (Ctrl+C interrompe)."""
    fim = time.time() + segundos
    while (falta := fim - time.time()) > 0:
        print(f"\r  tentando de novo em {int(falta) + 1:>2}s... (Ctrl+C para sair) ", end="", flush=True)
        time.sleep(min(1, falta))
    print("\r" + " " * 50 + "\r", end="", flush=True)


def ficar_na_live(client, usuario: str):
    """Conecta e, se a live ainda não começou ou a conexão cair, fica tentando de novo até a pessoa fechar."""
    erros = 0          # erros seguidos (para esperar cada vez mais)
    ultimo_aviso = ""  # não repete a mesma mensagem a cada tentativa
    while True:
        try:
            # sem o lote de mensagens recentes que o TikTok manda ao conectar (seriam lidas de novo)
            client.run(process_connect_events=False)
            # voltou sem erro: a conexão terminou (queda ou fim da live); o aviso já saiu no DisconnectEvent
            espera, aviso, erros = ESPERA_RECONEXAO[0], "", 0
        except KeyboardInterrupt:
            return
        except UserOfflineError:
            espera, erros = ESPERA_LIVE_OFFLINE, 0
            aviso = f"@{usuario} não está ao vivo agora. Assim que a live começar, eu conecto sozinho."
        except UserNotFoundError:
            espera, erros = ESPERA_LIVE_OFFLINE, 0
            aviso = (f"Não achei a live de @{usuario}. Se o usuário estiver errado, troque na página de\n"
                     f"  configurações ou em \"tiktok_usuario\" no config.json e abra o programa de novo.\n"
                     f"  (Quem nunca fez live também cai aqui: é só começar a live.)")
        except Exception as e:
            espera = ESPERA_RECONEXAO[min(erros, len(ESPERA_RECONEXAO) - 1)]
            erros += 1
            aviso = f"Não consegui conectar à live ({type(e).__name__}: {e})."
        if aviso and aviso != ultimo_aviso:
            eventos.log(aviso)
        ultimo_aviso = aviso
        try:
            if client.connected:  # garante que a próxima tentativa começa do zero
                client._asyncio_loop.run_until_complete(client.disconnect())
        except Exception:
            pass
        try:
            esperar(espera)
        except KeyboardInterrupt:
            eventos.log()
            return


def ler_tiktok(usuario: str):
    """Conecta na live do TikTok e fica nela até o Ctrl+C."""
    client = TikTokLiveClient(unique_id=f"@{usuario}")
    ja_conectou = False
    do_tiktok = " do TikTok" if "twitch" in chat.plataformas else ""

    @client.on(JoinEvent)
    async def ao_entrar(event: JoinEvent):
        with chat.trava_chat:
            registros.registrar(event.user)

    @client.on(ConnectEvent)
    async def ao_conectar(event: ConnectEvent):
        nonlocal ja_conectou
        if ja_conectou:
            eventos.log(f"Voltei para a live de @{usuario}! Lendo o chat...\n")
            fala.falar(f"Voltei a ler o chat da live{do_tiktok}.")
        else:
            eventos.log(f"Conectado à live de @{usuario}! Lendo o chat...\n")
            fala.falar(f"Conectado ao chat da live{do_tiktok}.")
        ja_conectou = True
        with chat.trava_chat:
            efeitos.nova_live_curtidas(event.room_id)
            pedidos.avisar_geral(pedidos.comecou_live(event.room_id))

    @client.on(DisconnectEvent)
    async def ao_desconectar(event: DisconnectEvent):
        eventos.log(f"Caiu a conexão com a live{do_tiktok} (ou a live acabou). Tentando voltar...")
        fala.falar(f"Caiu a conexão com a live{do_tiktok}. Tentando voltar.")

    @client.on(CommentEvent)
    async def ao_comentar(event: CommentEvent):
        with chat.trava_chat:
            if chat.comentario_repetido_ou_antigo(event):
                return
            chat.processar_comentario(event.user, event.comment or "", usuario)

    @client.on(GiftEvent)
    async def ao_ganhar_presente(event: GiftEvent):
        with chat.trava_chat:
            if event.gift is None or event.user is None or chat.comentario_repetido_ou_antigo(event):
                return
            efeitos.receber_presente(event.user, event.gift.name or f"presente {event.gift.id}", event.gift.id,
                             event.streaking, event.repeat_count or 1, usuario)

    @client.on(LikeEvent)
    async def ao_curtir(event: LikeEvent):
        with chat.trava_chat:
            efeitos.receber_curtidas(event.total or 0)

    eventos.log(f"Conectando a @{usuario}... (Ctrl+C para sair)")
    ficar_na_live(client, usuario)
