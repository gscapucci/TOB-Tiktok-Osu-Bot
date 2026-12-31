"""O que a tela do app mostra e faz, sem nada de Qt: como estão as conexões, os grupos de comandos e os botões da voz."""

from leitor import jogos
from leitor.nucleo import comandos, config, eventos, fala, sessao


def cor_do_estado(texto: str) -> str:
    """ "ok", "neutro" ou "erro" """
    if texto.startswith(("ao vivo", "lendo")):
        return "ok"
    if texto in ("desligado", "") or texto.startswith(("conectando", "não usado", "modo de teste")):
        return "neutro"
    return "erro"


def conexoes(estados: dict) -> list:
    """Como está cada coisa: [(chave, nome, texto, cor)]. estados: o último valor de cada evento "estado"."""
    linhas = []
    for chave, nome, usa, falta in (("tiktok", "TikTok", config.TIKTOK_USUARIO, "usuário"),
                                    ("twitch", "Twitch", config.TWITCH_CANAL, "canal"),
                                    ("youtube", "YouTube", config.YOUTUBE_CANAL, "canal")):
        if sessao.modo == "teste":
            texto = "modo de teste (sem live)"
        else:
            texto = str(estados.get(chave) or "desligado")
            if not usa and texto == "desligado":
                texto = f"não usado (sem {falta} em Configurações)"
        linhas.append((chave, nome, texto, cor_do_estado(texto)))
    jogo = jogos.ativo()
    status = ""
    if jogo:
        try:
            status = jogo.status()
        except Exception:
            status = ""
    linhas.append(("jogo", "Jogo", jogo.nome + (f" · {status}" if status else "") if jogo else
                   "nenhum (qualquer jogo)", "neutro"))
    servidor, voz = fala.voz_em_uso()
    nome = "voz do Windows" if servidor == "windows" else config.SERVIDORES_VOZ.get(servidor, servidor)
    linhas.append(("voz", "Voz", ("MUDO · " if fala.pausado else "") + nome + (f" ({voz})" if voz else ""),
                   "erro" if fala.pausado else "neutro"))
    return linhas


def grupos_de_comandos() -> list:
    """[(quem pode usar, [comandos])]"""
    return [("Todo mundo", ["comandos"] + comandos.comandos_publicos()),
            ("Você e os moderadores", list(comandos.comandos_mod())),
            ("Só você", list(comandos.COMANDOS_DONO))]


SEMPRE_LIGADOS = ("ligar", "desligar", "comandos")  # sem eles não dá para ligar de novo pelo chat


def apelidos_de(cmd: str) -> list:
    return [a for a, c in comandos.apelidos_comando().items() if c == cmd]


def mudar_mudo(ligado: bool):
    fala.mudar_mudo(ligado)
    if ligado:
        eventos.log("[leitura pausada]")
    else:
        fala.falar("Voltei a ler o chat.")


def pular_fala():
    eventos.log("[fala pulada]" if fala.pular_fala() else "[nada para pular: a voz não está falando]")


def limpar_fala():
    fala.limpar_fila()
    eventos.log("[fila de fala limpa]")


def testar_voz():
    servidor, _ = fala.voz_em_uso()
    fala.falar("Testando a voz. Um, dois, três.")
    nome = "Maria do Windows" if servidor == "windows" else config.SERVIDORES_VOZ.get(servidor, servidor)
    eventos.log(f"[testando a voz: {nome}. Se der erro, ele aparece em Ao vivo.]")
