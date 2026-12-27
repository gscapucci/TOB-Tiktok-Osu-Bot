"""
Testes do pacote leitor (só das partes que não precisam de live, voz nem internet).

Rodar:
    python -m unittest -v test_leitor_chat
"""

import unittest

from leitor.jogos import osu
from leitor.nucleo import atalhos, chat, comandos, config, efeitos, esquema, pedidos
from leitor.plataformas import twitch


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


class TestEsquema(unittest.TestCase):
    def test_toda_opcao_aparece_no_app(self):
        fora = set(config.OPCOES) - set(esquema.POR_CHAVE) - set(esquema.TELAS_PROPRIAS) - set(esquema.DA_PAGINA)
        self.assertEqual(fora, set())
        self.assertEqual(set(esquema.POR_CHAVE) - set(config.OPCOES), set())

    def test_secretas(self):
        self.assertEqual({c.chave for c in esquema.CAMPOS if c.secreta}, set(config.SECRETAS))


if __name__ == "__main__":
    unittest.main()
