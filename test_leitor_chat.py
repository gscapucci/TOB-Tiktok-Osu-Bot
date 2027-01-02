"""
Testes do pacote leitor (só das partes que não precisam de live, voz nem internet).

Rodar:
    python -m unittest -v test_leitor_chat
"""

import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from leitor.jogos import osu
from leitor.nucleo import atalhos, chat, comandos, config, efeitos, esquema, fala, painel, pedidos, personalizados, sessao
from leitor.plataformas import twitch, youtube


GRAVAR_CONTADORES = personalizados._gravar  # o de verdade: os testes trocam para não gravar nada


class TestTwitch(unittest.TestCase):
    def test_canal_da_twitch(self):
        self.assertEqual(chat.canal_da_twitch("https://www.twitch.tv/Fulano/"), "fulano")
        self.assertEqual(chat.canal_da_twitch("twitch.tv/fulano"), "fulano")
        self.assertEqual(chat.canal_da_twitch("  @Fulano "), "fulano")
        self.assertEqual(chat.canal_da_twitch("#fulano"), "fulano")

    def test_plataforma(self):
        self.assertEqual(chat.plataforma_de("twitch:joao"), "twitch")
        self.assertEqual(chat.plataforma_de("joao"), "tiktok")
        self.assertEqual(chat.usuario_sem_plataforma("twitch:joao"), "joao")
        self.assertEqual(chat.usuario_sem_plataforma("joao"), "joao")

    def test_uid_citado(self):
        # sem plataforma: a mesma de quem mandou o comando
        self.assertEqual(chat.uid_citado("@Joao", "tiktok"), "joao")
        self.assertEqual(chat.uid_citado("@Joao", "twitch"), "twitch:joao")
        # com plataforma: a que foi escrita
        self.assertEqual(chat.uid_citado("tiktok:@joao", "twitch"), "joao")
        self.assertEqual(chat.uid_citado("twitch:@joao", "tiktok"), "twitch:joao")

    def test_ler_linha_irc(self):
        linha = "@a=1;display-name=Fulano\\sDa\\sSilva :fulano!fulano@fulano.tmi.twitch.tv PRIVMSG #canal :oi tudo bem"
        tags, origem, comando, params, texto = twitch.ler_linha_irc(linha)
        self.assertEqual(tags, {"a": "1", "display-name": "Fulano Da Silva"})
        self.assertEqual(origem, "fulano")
        self.assertEqual(comando, "PRIVMSG")
        self.assertEqual(params, ["#canal"])
        self.assertEqual(texto, "oi tudo bem")

    def test_ler_linha_irc_ping(self):
        self.assertEqual(twitch.ler_linha_irc("PING :tmi.twitch.tv"), ({}, "", "PING", [], "tmi.twitch.tv"))


def mensagem_yt(texto="oi", nome="@Ana", selo="", tipo="liveChatTextMessageRenderer", **mais):
    item = {"id": f"{nome}{texto}{tipo}", "timestampUsec": "2000000000", "authorName": {"simpleText": nome},
            "authorExternalChannelId": "UCana", "message": {"runs": [{"text": texto}]}, **mais}
    if selo:
        item["authorBadges"] = [{"liveChatAuthorBadgeRenderer": {"icon": {"iconType": selo}}}]
    return {"addChatItemAction": {"item": {tipo: item}}}


class TestYouTube(unittest.TestCase):
    CODIGO = "UC" + "aB3-_" * 4 + "xY"

    def test_canal_do_youtube(self):
        for escrito, canal in (("https://www.youtube.com/@Fulano/live", "fulano"), ("@Fulano", "fulano"), (" fulano ", "fulano"),
                               ("youtube.com/@Fulano?si=abc", "fulano"), ("https://m.youtube.com/@Jo%C3%A3o", "joão"),
                               (f"https://www.youtube.com/channel/{self.CODIGO}/videos", self.CODIGO), (self.CODIGO, self.CODIGO),
                               ("youtube.com/c/Fulano", "c/Fulano"), ("youtube.com/user/Fulano/", "user/Fulano"), ("", ""),
                               ("https://www.youtube.com/watch?v=abcdefghijk", ""), ("https://youtu.be/abcdefghijk", ""),
                               ("https://youtube.com/live/abcdefghijk?feature=share", "")):
            self.assertEqual(chat.canal_do_youtube(escrito), canal, escrito)
            self.assertEqual(chat.canal_do_youtube(canal), canal)  # o que foi salvo continua igual ao abrir de novo

    def test_link_de_video_e_recusado(self):
        with mock.patch.object(config, "YOUTUBE_CANAL", "ana"):
            avisos = config.aplicar_config({"youtube_canal": "https://youtu.be/abcdefghijk"})
            self.assertIn("link de um vídeo", avisos[0])
            self.assertEqual(config.YOUTUBE_CANAL, "ana")

    def test_plataforma(self):
        self.assertEqual(chat.plataforma_de("youtube:joao"), "youtube")
        self.assertEqual(chat.usuario_sem_plataforma("youtube:joao"), "joao")
        self.assertEqual(chat.uid_citado("@Joao", "youtube"), "youtube:joao")
        self.assertEqual(chat.uid_citado("youtube:@joao", "tiktok"), "youtube:joao")
        with mock.patch.object(config, "MODERADORES", ["youtube:@Joao"]), mock.patch.object(chat, "donos", set()):
            self.assertTrue(chat.eh_moderador("youtube:joao", "eu"))
            self.assertFalse(chat.eh_moderador("joao", "eu"))
            self.assertFalse(chat.eh_moderador("twitch:joao", "eu"))

    def test_paginas(self):
        self.assertEqual(youtube.endereco_do_canal("joão"), "https://www.youtube.com/@jo%C3%A3o")
        self.assertEqual(youtube.endereco_do_canal(self.CODIGO), f"https://www.youtube.com/channel/{self.CODIGO}")
        self.assertEqual(youtube.endereco_do_canal("c/Fulano"), "https://www.youtube.com/c/Fulano")
        pagina = '<link rel="canonical" href="https://www.youtube.com/watch?v=abc-_fghijk">'
        self.assertEqual(youtube.live_da_pagina(pagina), ("abc-_fghijk", False))
        self.assertEqual(youtube.live_da_pagina(pagina + '"isLiveNow":true'), ("abc-_fghijk", True))
        with self.assertRaises(youtube.SemLive):
            youtube.live_da_pagina('<link rel="canonical" href="https://www.youtube.com/channel/UCx">')
        with self.assertRaises(youtube.SemChat):
            youtube.chat_da_pagina("nada")

    def test_texto(self):
        link = "https://osu.ppy.sh/beatmapsets/123456"
        runs = [{"text": "oi "}, {"emoji": {"emojiId": "😻"}}, {"emoji": {"emojiId": "UC/x", "isCustomEmoji": True}}, {"text": " "},
                {"text": "https://osu.ppy.sh/bea...", "navigationEndpoint": {"urlEndpoint": {
                    "url": "https://www.youtube.com/redirect?event=live_chat&q=https%3A%2F%2Fosu.ppy.sh%2Fbeatmapsets%2F123456"}}}]
        self.assertEqual(youtube.texto_da_mensagem({"runs": runs}), f"oi 😻 {link}")

    def tratar(self, *acoes, canal="dono", desde=0.0):
        with mock.patch.object(chat, "lidos", set()), mock.patch.object(chat, "processar_comentario") as leu, \
                mock.patch.object(efeitos, "receber_presente") as presente:
            for a in acoes:
                youtube.tratar_acao(a, canal, "youtube:" + canal.lower(), desde)
        return ([(c.args[0].unique_id, c.args[0].nick_name, c.args[1]) for c in leu.call_args_list],
                [(c.args[0].unique_id, c.args[1], c.args[4]) for c in presente.call_args_list])

    def test_mensagens(self):
        self.assertEqual(self.tratar(mensagem_yt(), mensagem_yt()), ([("youtube:ana", "Ana", "oi")], []))  # repetida: uma vez
        self.assertEqual(self.tratar(mensagem_yt(), desde=2001), ([], []))  # de antes de conectar
        # sem @, o nome não é único: vale o código do canal, para ninguém se passar por outro
        self.assertEqual(self.tratar(mensagem_yt(nome="Dono"))[0], [("youtube:ucana", "Dono", "oi")])
        self.assertEqual(self.tratar(mensagem_yt(selo="OWNER"), canal=self.CODIGO)[0][0][0], "youtube:" + self.CODIGO.lower())
        self.assertEqual(self.tratar(mensagem_yt(selo="MODERATOR"))[0][0][0], "youtube:ana")
        self.assertEqual(self.tratar({"addChatItemAction": {"item": {"liveChatViewerEngagementMessageRenderer": {}}}}, {}), ([], []))

    def test_mensagem_retida_e_liberada(self):
        retida = {"addChatItemAction": {"item": {"liveChatPlaceholderItemRenderer": {"id": "x", "timestampUsec": "1"}}}}
        liberada = {"replaceChatItemAction": {"targetItemId": "x", "replacementItem": mensagem_yt()["addChatItemAction"]["item"]}}
        self.assertEqual(self.tratar(retida, liberada)[0], [("youtube:ana", "Ana", "oi")])

    def test_presentes(self):
        self.assertEqual(self.tratar(mensagem_yt("boa", tipo="liveChatPaidMessageRenderer")),
                         ([("youtube:ana", "Ana", "boa")], [("youtube:ana", "Super Chat", 1)]))
        self.assertEqual(self.tratar(mensagem_yt(tipo="liveChatPaidStickerRenderer", message=None)),
                         ([], [("youtube:ana", "Super Sticker", 1)]))
        self.assertEqual(self.tratar(mensagem_yt(tipo="liveChatMembershipItemRenderer", message=None)),
                         ([], [("youtube:ana", "Membro", 1)]))
        dados = {"id": "g", "timestampUsec": "2000000000", "authorExternalChannelId": "UCana", "header": {
            "liveChatSponsorshipsHeaderRenderer": {"authorName": {"simpleText": "@Ana"},
                                                   "primaryText": {"runs": [{"text": "Presenteou "}, {"text": "5"}]}}}}
        acao = {"addChatItemAction": {"item": {"liveChatSponsorshipsGiftPurchaseAnnouncementRenderer": dados}}}
        self.assertEqual(self.tratar(acao), ([], [("youtube:ana", "Membro de presente", 5)]))

    def rodar(self, *passos):
        """Roda a thread do YouTube com cada passo no lugar de achar a live; devolve o que a voz falou e os estados."""
        parar, passos, falas, estados = threading.Event(), list(passos), [], []

        def achar(_canal):
            p = passos.pop(0)
            if not passos:
                parar.set()
            if isinstance(p, Exception):
                raise p
            return p, True, 1000.0

        def acompanhar(*_a):
            if passos and isinstance(passos[0], ConnectionError):
                raise passos.pop(0)
        with mock.patch.object(youtube, "achar_live", achar), mock.patch.object(youtube, "acompanhar", acompanhar), \
                mock.patch.object(youtube, "abrir_pagina", lambda _u: ("", 0)), \
                mock.patch.object(youtube, "chat_da_pagina", lambda _p: ("1", "c")), \
                mock.patch.object(youtube, "estado", estados.append), mock.patch.object(youtube.eventos, "log"), \
                mock.patch.object(fala, "falar", falas.append), mock.patch.object(parar, "wait"), \
                mock.patch.object(chat, "plataformas", {"tiktok", "youtube"}):
            youtube.ficar_no_youtube("ana", parar)
        return falas, estados

    def test_queda_fim_e_live_nova(self):
        falas, estados = self.rodar(youtube.SemLive(), "v1", ConnectionError(), OSError(), "v1", youtube.SemLive(), "v2",
                                    youtube.CanalErrado())
        self.assertEqual(falas, ["Conectado ao chat do YouTube.", "Caiu a conexão com o YouTube. Tentando voltar.",
                                 "Voltei a ler o chat do YouTube.", "A live do YouTube acabou.", "Conectado ao chat do YouTube."])
        self.assertIn("lendo @ana", estados)

    def test_modo_de_teste(self):
        with mock.patch.object(chat, "processar_comentario") as leu, mock.patch.object(efeitos, "receber_presente") as presente:
            sessao.simular("youtube Fulano: oi")
            sessao.simular("youtube !limpar")
            sessao.simular("youtube Fulano: #presente Super Chat")
        self.assertEqual([(c.args[0].unique_id, c.args[1], c.args[2]) for c in leu.call_args_list],
                         [("youtube:fulano", "oi", "youtube:voce"), ("youtube:voce", "!limpar", "youtube:voce")])
        self.assertEqual(presente.call_args.args[1], "Super Chat")


class TestMensagens(unittest.TestCase):
    def test_limpar_troca_link(self):
        self.assertEqual(chat.limpar("olha https://exemplo.com/abc aqui"), "olha link aqui")

    def test_limpar_encurta_repeticao(self):
        self.assertEqual(chat.limpar("kkkkkkkkkk"), "kkk")
        self.assertEqual(chat.limpar("kkkk"), "kkkk")  # até 4 iguais fica como está

    def test_limpar_corta_no_tamanho_maximo(self):
        self.assertEqual(len(chat.limpar("ab" * 500)), config.TAMANHO_MAXIMO)

    def test_palavra_bloqueada(self):
        antes = config.PALAVRAS_BLOQUEADAS
        config.PALAVRAS_BLOQUEADAS = ["spam"]
        try:
            self.assertTrue(chat.tem_palavra_bloqueada("Isso é SPAM"))
            self.assertFalse(chat.tem_palavra_bloqueada("mensagem normal"))
            self.assertEqual(chat.nome_para_falar("rei_do_spam"), "Alguém")
            self.assertEqual(chat.nome_para_falar("Maria"), "Maria")
        finally:
            config.PALAVRAS_BLOQUEADAS = antes


class TestOsu(unittest.TestCase):
    def test_pasta_do_tosu(self):
        dist = os.path.join("C:\\", "projeto", "dist")
        ao_lado, de_cima = os.path.join(dist, "tosu"), os.path.join("C:\\", "projeto", "tosu")

        def pasta(programa, *existem):
            exes = {os.path.join(p, "tosu.exe") for p in existem}
            with mock.patch.object(config, "PASTA", programa), mock.patch("os.path.exists", exes.__contains__):
                return config.pasta_tosu()
        self.assertEqual(pasta(dist, ao_lado, de_cima), ao_lado)
        self.assertEqual(pasta(dist, de_cima), de_cima)
        self.assertEqual(pasta(dist), ao_lado)
        # fora da dist não procura na pasta de cima
        outra = os.path.join("C:\\", "projeto", "outra")
        self.assertEqual(pasta(outra, de_cima), os.path.join(outra, "tosu"))

    def test_painel_do_tosu(self):
        with tempfile.TemporaryDirectory() as pasta:
            env = os.path.join(pasta, "tosu.env")

            def preparar(ligado):
                with mock.patch.object(config, "JOGOS", {"osu": {"abrir_painel_tosu": ligado}}):
                    osu.preparar_tosu(pasta)
                with open(env, "rb") as f:
                    return f.read()
            self.assertIs(osu.MODULO.padroes()["abrir_painel_tosu"], False)
            self.assertEqual(preparar(False), b"OPEN_DASHBOARD_ON_STARTUP=false\n")
            # só muda a linha do painel
            with open(env, "wb") as f:
                f.write(b"A=1\r\nOPEN_DASHBOARD_ON_STARTUP=true\r\nSERVER_PORT=24051\r\n")
            self.assertEqual(preparar(False), b"A=1\r\nOPEN_DASHBOARD_ON_STARTUP=false\r\nSERVER_PORT=24051\r\n")
            self.assertEqual(preparar(True), b"A=1\r\nOPEN_DASHBOARD_ON_STARTUP=true\r\nSERVER_PORT=24051\r\n")

    def test_status_do_tosu(self):
        with mock.patch.object(osu, "osu", None), mock.patch("os.path.exists", return_value=False):
            self.assertIn("não encontrado", osu.MODULO.status())
        with mock.patch.object(osu, "osu", None), mock.patch("os.path.exists", return_value=True):
            self.assertIn("fechado", osu.MODULO.status())
        with mock.patch.object(osu, "osu", {"state": {}}), mock.patch("os.path.exists", return_value=False):
            self.assertEqual(osu.MODULO.status(), "tosu conectado")

    def test_link_do_pedido_com_link(self):
        self.assertEqual(osu.link_do_pedido("toca esse osu.ppy.sh/beatmapsets/123"),
                         "https://osu.ppy.sh/beatmapsets/123")

    def test_link_do_pedido_com_codigo(self):
        self.assertEqual(osu.link_do_pedido("123"), "https://osu.ppy.sh/s/123")
        self.assertEqual(osu.link_do_pedido("s123"), "https://osu.ppy.sh/s/123")
        self.assertEqual(osu.link_do_pedido("d 456"), "https://osu.ppy.sh/b/456")
        self.assertEqual(osu.link_do_pedido("B456"), "https://osu.ppy.sh/b/456")

    def test_link_do_pedido_com_nome(self):
        self.assertEqual(osu.link_do_pedido("freedom dive"),
                         "https://osu.ppy.sh/beatmapsets?q=freedom%20dive&s=any")

    def test_numero(self):
        self.assertEqual(chat.numero(124519), "124.519")
        self.assertEqual(chat.numero(6.56, 1), "6,6")
        self.assertEqual(chat.numero(1234.5, 2), "1.234,50")

    def test_separar_mods(self):
        self.assertEqual(osu.separar_mods("HDDT"), "HD DT")
        self.assertEqual(osu.separar_mods(""), "")


class TestSonsEAtalhos(unittest.TestCase):
    def test_nome_de_som(self):
        self.assertEqual(efeitos.nome_de_som("Ai Que Susto!"), "aiquesusto")

    def test_nome_do_atalho(self):
        self.assertEqual(atalhos.nome_do_atalho("Alt + Ctrl + N"), "ctrl+alt+n")
        self.assertEqual(atalhos.nome_do_atalho("ctrl+alt+n"), "ctrl+alt+n")
        self.assertIsNone(atalhos.nome_do_atalho("ctrl+ctrl+n"))   # modificador repetido
        self.assertIsNone(atalhos.nome_do_atalho("banana+n"))      # modificador que não existe
        self.assertIsNone(atalhos.nome_do_atalho("ctrl+"))         # sem tecla

    def test_comando_do_atalho(self):
        self.assertEqual(atalhos.comando_do_atalho("  !volume 50 "), "volume 50")
        self.assertEqual(atalhos.comando_do_atalho("proximo"), "proximo")

    def test_conferir_atalhos(self):
        certos, avisos = atalhos.conferir_atalhos({
            "Ctrl+Alt+N": "!proximo",
            "teclaquenaoexiste": "mudo",
            "ctrl+alt+m": "",
        })
        self.assertEqual(certos, {"ctrl+alt+n": "proximo"})
        self.assertEqual(len(avisos), 2)


class JogoEscolhido:
    """Troca o jogo escolhido só durante o teste."""
    def __init__(self, jogo):
        self.jogo = jogo

    def __enter__(self):
        self.antes = config.JOGO
        config.JOGO = self.jogo

    def __exit__(self, *a):
        config.JOGO = self.antes


class TestJogos(unittest.TestCase):
    def test_padroes_do_osu_iguais_aos_do_config(self):
        # os padrões de JOGOS no config.py (que o manual lê) têm que bater com os do módulo
        self.assertEqual(config.JOGOS["osu"], osu.MODULO.padroes())

    def test_pedido_sem_jogo_e_so_texto(self):
        with JogoEscolhido("nenhum"):
            p = pedidos.novo_pedido("ana", "Ana", "fase 3 sem dano")
            self.assertEqual((p["texto"], p["url"]), ("fase 3 sem dano", ""))
            self.assertEqual(pedidos.um_ou_quantos(1), "um pedido")
            self.assertTrue(pedidos.fila_ligada())  # sem jogo que receba pedidos, a fila não desliga

    def test_pedido_no_osu_tem_link(self):
        with JogoEscolhido("osu"):
            p = pedidos.novo_pedido("ana", "Ana", "123")
            self.assertEqual(p["url"], "https://osu.ppy.sh/s/123")
            self.assertEqual(pedidos.um_ou_quantos(2), "2 mapas")

    def test_comandos_do_jogo(self):
        with JogoEscolhido("nenhum"):
            self.assertNotIn("np", comandos.todos_comandos())
            self.assertNotIn("mapa", comandos.apelidos_comando())
        with JogoEscolhido("osu"):
            self.assertIn("np", comandos.comandos_publicos())
            self.assertIn("avisos", comandos.comandos_mod())
            self.assertEqual(comandos.apelidos_comando()["mapa"], "np")
        # um som não pode ter o nome de um comando de nenhum jogo, mesmo sem o jogo escolhido
        self.assertTrue(efeitos.nome_reservado("np"))
        self.assertTrue(efeitos.nome_reservado("rec"))

    def test_migrar_opcoes_antigas_do_osu(self):
        antigo = {"voz": "windows", "tosu_url": "http://x", "osu_usuario": "fulano", "AVISAR_MAPA": False}
        self.assertTrue(config.migrar_osu(antigo))
        self.assertEqual(antigo, {"voz": "windows", "jogo": "osu",
                                  "jogos": {"osu": {"tosu_url": "http://x", "osu_usuario": "fulano",
                                                    "avisar_mapa": False}}})
        self.assertFalse(config.migrar_osu({"voz": "windows"}))
        # quem já escolheu o jogo continua com o dele
        com_jogo = {"jogo": "nenhum", "tosu_url": "http://x"}
        config.migrar_osu(com_jogo)
        self.assertEqual(com_jogo["jogo"], "nenhum")

    def test_conferir_jogos(self):
        certos, avisos = config.conferir_jogos({"osu": {"avisar_mapa": "sim", "xyz": 1}, "outro": {"a": 1}})
        self.assertEqual(certos["osu"]["avisar_mapa"], True)  # tipo errado: volta ao padrão
        self.assertEqual(certos["outro"], {"a": 1})  # jogo que esta versão não conhece fica como está
        self.assertEqual(len(avisos), 2)


class TestMemoria(unittest.TestCase):
    def setUp(self):
        for alvo, nome, valor in ((config, "SERVIDOR_VOZ", "piper"), (config, "VOZ_PIPER", "faber"),
                                  (fala, "vozes_locais", {}), (fala, "preparando_local", set()),
                                  (fala, "erros_voz_local", {})):
            p = mock.patch.object(alvo, nome, valor)
            p.start()
            self.addCleanup(p.stop)

    def test_trocar_de_voz_solta_a_anterior(self):
        fala.vozes_locais.update({("piper", "faber"): ("f", None), ("piper", "cadu"): ("c", None),
                                  ("kokoro", ""): ("k", None)})
        fala.adiantar_voz_local()
        self.assertEqual(set(fala.vozes_locais), {("piper", "faber")})  # a em uso continua aberta
        config.SERVIDOR_VOZ = "gratis"
        fala.adiantar_voz_local()
        self.assertEqual(fala.vozes_locais, {})

    def preparar(self, carregar):
        with mock.patch.object(fala, "carregar_voz_local", side_effect=carregar) as c, \
                mock.patch.object(fala.os.path, "exists", return_value=True), mock.patch.object(fala.eventos, "log"):
            fala.preparar_voz_local("piper", "faber")
        return c

    def test_voz_trocada_enquanto_abria_nao_fica(self):
        def trocar(*a):
            config.VOZ_PIPER = "cadu"
            return "modelo"
        self.preparar(trocar)
        self.assertEqual((fala.vozes_locais, fala.erros_voz_local), ({}, {}))
        self.preparar(trocar).assert_not_called()  # já trocada antes de abrir: nem abre

    def test_voz_em_uso_fica(self):
        self.preparar(lambda *a: "modelo")
        self.assertEqual(fala.vozes_locais[("piper", "faber")][0], "modelo")

    def test_bibliotecas_pesadas_so_quando_usadas(self):
        codigo = ("import sys; from leitor.nucleo import sessao; "
                  "print([m for m in ('TikTokLive', 'numpy', 'onnxruntime') if m in sys.modules])")
        r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.strip(), "[]", r.stderr)

    def test_tiktok_importa_ao_conectar(self):
        from leitor.plataformas import tiktok
        parar = threading.Event()
        parar.set()  # monta o cliente e os eventos, mas sai antes de conectar
        with mock.patch.object(tiktok, "_cliente", None), mock.patch.object(tiktok.eventos, "log"):
            tiktok.ler_tiktok("fulano", parar)
            self.assertEqual(type(tiktok._cliente).__name__, "TikTokLiveClient")


class TestPainel(unittest.TestCase):
    def test_conexoes(self):
        with mock.patch.object(config, "TIKTOK_USUARIO", "ana"), mock.patch.object(config, "TWITCH_CANAL", ""):
            linhas = {c: (t, cor) for c, _, t, cor in painel.conexoes({"tiktok": "ao vivo: @ana"})}
        self.assertEqual(linhas["tiktok"], ("ao vivo: @ana", "ok"))
        self.assertEqual(linhas["twitch"], ("não usado (sem canal em Configurações)", "neutro"))


class TestPular(unittest.TestCase):
    def test_pular_vale_so_para_a_fala_de_agora(self):
        fala.limpar_fila()
        with mock.patch.object(fala, "falando", False), mock.patch.object(fala, "pular", threading.Event()):
            self.assertFalse(fala.pular_fala())  # nada tocando: não pode pular a próxima
            self.assertFalse(fala.pular.is_set())
            fala.falar_chat("ana", "um")
            fala.falar_chat("ana", "dois")
            self.assertEqual(fala.proxima_fala(), "um")
            self.assertTrue(fala.pular_fala())
            self.assertTrue(fala.pular.is_set())
            self.assertEqual(fala.proxima_fala(), "dois")  # a fila continua, e a próxima toca inteira
            self.assertFalse(fala.pular.is_set())

    def test_comando_e_atalho(self):
        self.assertIn("pular", comandos.comandos_mod())
        self.assertNotIn("pular", comandos.comandos_publicos())
        self.assertEqual(config.ATALHOS.get("ctrl+alt+p"), "pular")
        with mock.patch.object(fala, "pular_fala", return_value=True) as pulou, mock.patch.object(comandos.eventos, "log"):
            atalhos.usar_atalho("ctrl+alt+p", "pular")
        pulou.assert_called_once()


class TestPersonalizados(unittest.TestCase):
    """Os comandos que a pessoa cria. Nada é gravado: nem o config.json, nem o contadores.json."""
    def setUp(self):
        self.falas, self.logs = [], []
        for alvo, nome, valor in (
                (config, "MEUS_COMANDOS", {}), (config, "SONS", {"ai": {"arquivo": "ai.mp3", "volume": 100, "ligado": True}}),
                (config, "ATALHOS", {}), (config, "COMANDOS_DESATIVADOS", []), (config, "PALAVRAS_BLOQUEADAS", ["feio"]),
                (config, "MODERADORES", ["mod"]), (config, "salvar_config", lambda: None),
                (personalizados, "_contadores", {}), (personalizados, "_gravar", lambda: None),
                (comandos, "ultimo_comando", {}), (efeitos, "ultimo_som", 0.0), (fala, "pausado", False),
                (fala, "falar", self.falas.append), (fala, "adiantar_voz_local", lambda: None),
                (efeitos, "sons_disponiveis", lambda: {"ai": {"caminho": "ai.mp3", "volume": 100}}),
                (comandos.eventos, "log", lambda t="", tipo="": self.logs.append(t))):
            p = mock.patch.object(alvo, nome, valor)
            p.start()
            self.addCleanup(p.stop)

    def usar(self, texto, uid="ana", nome="Ana"):
        """Alguém manda o comando. Devolve (era comando, o que saiu pela voz)."""
        self.falas.clear()
        era = comandos.tratar_comando(mock.Mock(unique_id=uid, nick_name=nome), nome, texto, "dono")
        return era, list(self.falas)

    def test_fala_com_os_campos(self):
        personalizados.salvar("!Discord", "{nome}, o link está na bio! {TEXTO}")
        self.assertEqual(self.usar("!discord valeu"), (True, ["Ana, o link está na bio! valeu"]))
        self.assertEqual(self.usar("!naoexiste"), (False, []))

    def test_sorteio(self):
        saidas = {personalizados.montar("{sorteio:sim, {nome}|não|talvez}.", "Ana", "", 0) for _ in range(300)}
        self.assertEqual(saidas, {"sim, Ana.", "não.", "talvez."})

    def test_o_que_o_chat_escreve_nao_e_interpretado(self):
        self.assertEqual(personalizados.montar("{texto} / {nome}", "{contador}", "{nome} {sorteio:a|b}", 7),
                         "{nome} {sorteio:a|b} / {contador}")

    def test_contador(self):
        personalizados.salvar("mortes", "Morreu {contador} vezes", so_mods=True)
        self.assertEqual(self.usar("!mortes"), (True, []))  # quem não é mod: ignora calado e não conta
        self.assertEqual(self.usar("!mortes", "mod")[1], ["Morreu 1 vezes"])
        self.assertEqual(self.usar("!mortes", "mod")[1], ["Morreu 2 vezes"])
        with mock.patch.object(fala, "pausado", True):  # no mudo não fala, mas conta
            self.assertEqual(self.usar("!mortes", "dono"), (True, []))
        self.assertEqual(personalizados.contador("mortes"), 3)
        self.falas.clear()
        personalizados.testar("{contador}", "", 9)  # testar não conta
        self.assertEqual(self.falas, ["10"])
        self.assertEqual(personalizados.contador("mortes"), 3)

    def test_contadores_no_arquivo(self):
        import tempfile
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = os.path.join(pasta, "contadores.json")
            with mock.patch.object(personalizados, "ARQUIVO_CONTADORES", arquivo):
                personalizados.somar("mortes")
                GRAVAR_CONTADORES()
                personalizados._contadores = None  # como se o programa tivesse sido aberto de novo
                self.assertEqual(personalizados.contador("mortes"), 1)
                with open(arquivo, "w") as f:
                    f.write("estragado")
                personalizados._contadores = None
                self.assertEqual(personalizados.contador("mortes"), 0)

    def test_som_e_espera(self):
        personalizados.salvar("susto", "Buu!", "ai")
        personalizados.salvar("grito", "", "ai")
        self.assertEqual(self.usar("!susto")[1], [("som", "ai.mp3", 100), "Buu!"])
        self.assertEqual(self.usar("!susto"), (True, []))  # a mesma pessoa, antes da espera entre comandos
        self.assertEqual(self.usar("!susto", "bia")[1], ["Buu!"])  # outra, na espera entre sons: só o texto
        self.assertEqual(self.usar("!grito", "caio"), (True, []))  # só som: espera

    def test_palavra_bloqueada(self):
        personalizados.salvar("abraco", "{nome} abraçou {texto}")
        self.assertEqual(self.usar("!abraco FEIO"), (True, []))
        self.assertEqual(self.usar("!abraco Caio", "bia", "Bia")[1], ["Bia abraçou Caio"])

    def test_nomes_que_nao_dao(self):
        personalizados.salvar("oi", "oi")
        for nome in ("", "!!!", "pedir", "vol", "np", "ai", "oi", "x" * 21):
            with self.assertRaises(ValueError, msg=nome):
                personalizados.salvar(nome, "texto")
        with self.assertRaises(ValueError):  # e um som novo não pega o nome de um comando
            efeitos.adicionar_som("oi", __file__)

    def test_textos_que_nao_dao(self):
        for texto in ("", "{fulano}", "{nome", "nome}", "{sorteio:um}", "{sorteio}", "{sorteio:{x}|b}", "x" * 301):
            with self.assertRaises(ValueError, msg=texto):
                personalizados.salvar("teste", texto)
        self.assertEqual(config.MEUS_COMANDOS, {})

    def test_editar_ligar_e_apagar(self):
        personalizados.salvar("mortes", "{contador}")
        personalizados.salvar("oi", "oi")
        config.ATALHOS = {"f13": "mortes 1"}
        personalizados.mudar_contador("mortes", 5)
        personalizados.salvar("derrotas", "{contador}!", antigo="mortes")
        self.assertEqual(list(config.MEUS_COMANDOS), ["derrotas", "oi"])
        self.assertEqual((personalizados.contador("derrotas"), personalizados.contador("mortes")), (5, 0))
        self.assertEqual(config.ATALHOS, {"f13": "derrotas 1"})
        self.usar("!desligar derrotas", "dono")
        self.assertEqual(self.usar("!derrotas", "mod"), (True, []))
        self.usar("!ligar derrotas", "dono")
        self.assertEqual(self.usar("!derrotas", "mod")[1], ["6!"])
        personalizados.apagar("derrotas")
        self.assertEqual(self.usar("!derrotas", "mod"), (False, []))
        self.assertEqual(personalizados.contador("derrotas"), 0)

    def test_atalho_e_lista_de_comandos(self):
        personalizados.salvar("oi", "Oi, gente!")
        personalizados.salvar("segredo", "x", so_mods=True)
        config.ATALHOS = {"f13": "oi"}
        self.assertEqual(atalhos.atalhos_sem_comando(), [])
        self.falas.clear()
        atalhos.usar_atalho("f13", "oi")
        self.assertEqual(self.falas, ["Oi, gente!"])
        lista = self.usar("!comandos")[1][0]
        self.assertIn("oi", lista)
        self.assertNotIn("segredo", lista)

    def test_conferir_config(self):
        certos, avisos = personalizados.conferir({
            "!Oi": "olá", "vazio": {}, "np": {"texto": "meu"}, "ruim": {"texto": "a", "so_mods": "sim"}, "x": 3})
        self.assertEqual(certos["oi"], {"texto": "olá", "som": "", "so_mods": False, "ligado": True})
        self.assertFalse(certos["ruim"]["so_mods"])
        self.assertEqual(set(certos), {"oi", "np", "ruim"})
        self.assertEqual(len(avisos), 4)
        config.MEUS_COMANDOS = certos
        self.assertIsNone(personalizados.achar("np"))  # o do programa ganha, mas o da pessoa não se perde


class TestRodinha(unittest.TestCase):
    """Rolar uma tela com o mouse em cima de um campo não pode mudar o campo (cada um grava sozinho)."""

    def test_rodinha_nao_muda_os_campos(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtCore import QPoint, QPointF
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QComboBox, QScrollArea
        from leitor.app.ponte import Ponte
        from leitor.app.telas.comandos import Comandos
        from leitor.app.telas.configuracoes import Configuracoes
        from leitor.app.telas.pedidos import Pedidos
        from leitor.app.telas.sons import Sons
        app = QApplication.instance() or QApplication([])
        ponte = Ponte()
        with mock.patch.object(config, "mudar_config") as gravou, \
                mock.patch.object(config, "PRESENTES", {"Rose": "ai"}), \
                mock.patch.object(config, "MEUS_COMANDOS", {"oi": dict(personalizados.PADRAO, texto="oi")}), \
                mock.patch.object(config, "METAS_CURTIDAS", {"100": "ai"}):
            for tela in (Configuracoes(ponte, mock.Mock()), Pedidos(ponte), Sons(ponte), Comandos(ponte)):
                tela.resize(700, 200)  # baixa, para ter o que rolar
                tela.show()
                app.processEvents()
                rolagem, rolou = tela.findChild(QScrollArea), False
                barra = rolagem.verticalScrollBar()
                campos = tela.findChildren(QComboBox) + tela.findChildren(QAbstractSpinBox)
                self.assertTrue(campos)
                for campo in campos:
                    if not campo.isVisible():
                        continue
                    ler = campo.currentIndex if isinstance(campo, QComboBox) else campo.value
                    rolagem.ensureWidgetVisible(campo)
                    for passo in (-120, 120):
                        antes, posicao = ler(), barra.value()
                        # pela janela, como o mouse de verdade: o campo não usa a rodinha e ela vai para a tela
                        QTest.wheelEvent(tela.windowHandle(), QPointF(campo.mapTo(tela, QPoint(5, 5))),
                                         QPoint(0, passo))
                        app.processEvents()
                        self.assertEqual(ler(), antes, f"{type(tela).__name__}: a rodinha mudou um campo")
                        rolou = rolou or barra.value() != posicao
                        barra.setValue(posicao)
                self.assertTrue(rolou, f"{type(tela).__name__}: a rodinha não rolou a tela")
                tela.hide()
            gravou.assert_not_called()


class TestJanelaDaFila(unittest.TestCase):
    def test_texto_do_jogo_ou_o_escolhido(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from leitor.app.telas.pedidos import JanelaDaFila
        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        janela = JanelaDaFila()
        for jogo, escolhido, esperado in (("osu", "", "Peça com !pedir <id/link/nome>"),
                                          ("nenhum", "", "Peça com !pedir <seu pedido>"),
                                          ("osu", "Manda <b>mapa</b> aí!", "Manda <b>mapa</b> aí!")):
            with mock.patch.object(config, "JOGO", jogo), mock.patch.object(config, "TEXTO_FILA", escolhido), \
                    mock.patch.object(config, "PREFIXO", "!"):
                janela.atualizar()
                self.assertEqual(janela.como.text(), esperado)


class TestAjuda(unittest.TestCase):
    def test_botao_de_cada_tela_abre_a_parte_certa(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication, QPushButton
        from leitor.app.janela import Janela
        from leitor.app.ponte import Ponte
        from leitor.app.telas.ajuda import achar
        app = QApplication.instance() or QApplication([])
        janela = Janela(Ponte())
        janela.show()
        botoes = [b for b in janela.findChildren(QPushButton) if b.property("assunto")]
        self.assertEqual(len(botoes), janela.telas.count() - 1)  # todas menos a própria Ajuda
        for b in botoes:
            assunto = b.property("assunto")
            self.assertIsNotNone(achar(assunto), assunto)
            b.click()
            app.processEvents()
            self.assertTrue(janela.ajuda.isVisible())
            self.assertEqual(janela.ajuda.lista.currentRow(), achar(assunto)[0])
            self.assertEqual(janela.ajuda.texto.verticalScrollBar().value() > 0, bool(achar(assunto)[1]), assunto)
        janela.hide()

    def test_guia_inteiro_vira_html_e_os_links_existem(self):
        import re
        from leitor import guia
        from leitor.app.telas.ajuda import html_da_secao
        secoes = guia.secoes()
        self.assertEqual([t.split(".")[0] for t, _ in secoes], [str(i) for i in range(1, len(secoes) + 1)])
        for titulo, partes in secoes:
            texto = html_da_secao(titulo, partes)
            self.assertNotIn("<font", texto)
            for numero in re.findall(r'href="secao:(\d+)"', texto):
                self.assertLessEqual(int(numero), len(secoes))


class TestAtualizacao(unittest.TestCase):
    def setUp(self):
        from leitor.nucleo import atualizacao
        self.a = atualizacao
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = t.name
        troca = os.path.join(self.pasta, "atualizacao_leitorchat")
        for alvo, nome, valor in ((config, "PASTA", self.pasta), (atualizacao, "PASTA_TROCA", troca),
                                  (atualizacao, "NOVOS", os.path.join(troca, "novos"))):
            m = mock.patch.object(alvo, nome, valor)
            m.start()
            self.addCleanup(m.stop)
        self.exe = self.por("LeitorChat.exe", "velho")
        self.por("config.json", "meu")
        self.por("tosu/tosu.exe", "tosu daqui")

    def por(self, nome, texto):
        caminho = os.path.join(self.pasta, *nome.split("/"))
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w") as f:
            f.write(texto)
        return caminho

    def ler(self, nome):
        with open(os.path.join(self.pasta, *nome.split("/"))) as f:
            return f.read()

    def baixar(self, arquivos, sha256=None):
        import hashlib
        import io
        import zipfile
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            for nome, texto in arquivos.items():
                z.writestr(nome, texto)
        dados = b.getvalue()
        nova = self.a.Nova("v9.0.0", "", "", len(dados), sha256 or hashlib.sha256(dados).hexdigest())
        with mock.patch.object(self.a, "_abrir", lambda *_: io.BytesIO(dados)):
            self.a.baixar(nova)

    NOVA = {"LeitorChat/LeitorChat.exe": "novo", "LeitorChat/sons/ai.mp3": "som", "LeitorChat/tosu/tosu.exe": "do zip"}

    def test_procurar(self):
        import io
        import json

        def achar(versao, **mudar):
            asset = {"name": f"LeitorChat-{versao}.zip", "browser_download_url": self.a.BAIXAR_DE + "x.zip", "size": 1,
                     "digest": "sha256:ab", **mudar}
            r = json.dumps({"tag_name": versao, "html_url": "pagina", "assets": [asset]}).encode()
            with mock.patch.object(self.a, "_abrir", lambda *_: io.BytesIO(r)), mock.patch.object(self.a, "VERSAO", "2.9.0"):
                return self.a.procurar()
        self.assertEqual(achar("v2.10.0").versao, "v2.10.0")  # 10 é mais que 9
        for versao in ("v2.9.0", "v2.8.5", "teste"):
            self.assertIsNone(achar(versao))
        self.assertIsNone(achar("v3.0.0", digest=None))  # sem como conferir, não oferece
        self.assertIsNone(achar("v3.0.0", browser_download_url="https://outro.site/x.zip"))

    def test_baixar_e_trocar(self):
        self.baixar(self.NOVA)
        self.assertEqual(self.ler("LeitorChat.exe"), "velho")  # baixar não mexe em nada do programa
        self.a.trocar(self.exe)
        self.assertEqual(self.ler("LeitorChat.exe"), "novo")
        self.assertEqual(self.ler("sons/ai.mp3"), "som")
        self.assertEqual(self.ler("config.json"), "meu")
        self.assertEqual(self.ler("tosu/tosu.exe"), "tosu daqui")
        self.a.limpar()
        self.assertFalse(os.path.exists(self.a.PASTA_TROCA))

    def test_arquivo_ruim_nao_deixa_nada(self):
        for arquivos, sha256 in ((self.NOVA, "0" * 64), ({"LeitorChat/outro.txt": "x"}, None),
                                 ({**self.NOVA, "LeitorChat/../fora.txt": "x"}, None)):
            with self.assertRaises(ValueError):
                self.baixar(arquivos, sha256)
            self.assertFalse(os.path.exists(self.a.PASTA_TROCA))
            self.assertEqual(self.ler("LeitorChat.exe"), "velho")

    def test_se_o_exe_novo_nao_entra_o_antigo_volta(self):
        self.baixar(self.NOVA)
        os.remove(os.path.join(self.a.NOVOS, "LeitorChat.exe"))
        with self.assertRaises(OSError):
            self.a.trocar(self.exe)
        self.assertEqual(self.ler("LeitorChat.exe"), "velho")
        self.assertFalse(os.path.exists(os.path.join(self.pasta, "sons")))

    def test_botao(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from leitor.app.atualizar import BotaoAtualizar
        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        b = BotaoAtualizar()
        b.show()
        nova = self.a.Nova("v9.0.0", "", "", 1, "")
        with mock.patch.object(self.a, "trocar") as trocou, mock.patch.object(self.a, "reabrir") as reabriu:
            b.ao_fechar()
            trocou.assert_not_called()
            b._achou(nova, False)
            self.assertEqual(b.text(), "Atualizar para v9.0.0")
            b._terminou("sem internet")
            self.assertEqual(b.text(), "Atualizar para v9.0.0")  # dá para tentar de novo
            b._terminou("")
            b.ao_fechar()  # fechou sem clicar: instala, mas não abre de novo
            trocou.assert_called_once()
            reabriu.assert_not_called()
            b.click()
            self.assertFalse(b.isVisible())
            b.ao_fechar()
            reabriu.assert_called_once()


class TestEsquema(unittest.TestCase):
    def test_toda_opcao_aparece_no_app(self):
        fora = set(config.OPCOES) - set(esquema.POR_CHAVE) - set(esquema.TELAS_PROPRIAS)
        self.assertEqual(fora, set())
        self.assertEqual(set(esquema.POR_CHAVE) - set(config.OPCOES), set())

    def test_secretas(self):
        self.assertEqual({c.chave for c in esquema.CAMPOS if c.secreta}, set(config.SECRETAS))


if __name__ == "__main__":
    unittest.main()
