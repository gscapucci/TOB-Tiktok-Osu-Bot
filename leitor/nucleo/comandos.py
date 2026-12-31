"""Comandos do chat."""


import threading
import time

from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import config
from leitor.nucleo import efeitos
from leitor.nucleo import fala
from leitor import jogos
from leitor.jogos.base import Chamada
from leitor.nucleo import pedidos
from leitor.nucleo import personalizados
from leitor.nucleo import registros


ultimo_comando = {}     # unique_id -> horário do último comando (anti-spam)

# os do jogo escolhido (jogos/) entram junto: os de todo mundo antes destes, os de moderação depois do !desligar
COMANDOS_PUBLICOS = ["pedir", "pedidos", "cancelar", "mensagens", "top", "sons"]
# !copiar é só de mods: com ele, qualquer um trocaria o seu Ctrl+C por um texto malicioso sem você perceber
COMANDOS_MOD = ["mudo", "voltar", "pular", "limpar", "apelido", "copiar", "velocidade", "volume", "voz", "nomes", "plataforma", "bloquear",
                "desbloquear", "silenciar", "liberar", "ligar", "desligar", "espera", "tamanho", "fila",
                "esperasom", "proximo", "remover", "fecharpedidos", "abrirpedidos", "zerarpedidos", "limitepedidos", "porpessoa", "filapedidos",
                "pedidopresente"]
COMANDOS_DONO = ["mod", "desmod"]  # só você: se um mod pudesse criar mods, qualquer um daria acesso a qualquer um
# atalhos: !vol 70 é o mesmo que !volume 70. Desligar um comando desliga os atalhos dele também.
APELIDOS_COMANDO = {
    "ajuda": "comandos", "cmd": "comandos", "msg": "mensagens",
    "ap": "apelido", "pula": "pular",
    "vel": "velocidade", "vol": "volume", "bl": "bloquear", "dbl": "desbloquear",
    "próximo": "proximo", "prox": "proximo", "próx": "proximo",
    "fechar": "fecharpedidos", "abrir": "abrirpedidos", "zerar": "zerarpedidos", "limite": "limitepedidos",
}
TODOS_COMANDOS = ["comandos"] + COMANDOS_PUBLICOS + COMANDOS_MOD + COMANDOS_DONO  # só os do núcleo
# o que cada comando faz (mostrado no app)
DESCRICAO_COMANDO = {
    "comandos": "Fala a lista de comandos ligados. Para você e os mods, fala os de moderação; !comandos chat fala os de todo mundo e !comandos todos fala tudo.",
    "pedir": "Faz um pedido: o que a pessoa escrever depois do comando entra na fila.",
    "pedidos": "Fala quantos pedidos tem na fila e a posição de quem perguntou.",
    "cancelar": "Tira da fila o pedido de quem usou o comando. Serve para corrigir um pedido errado.",
    "mensagens": "Fala quantas mensagens a pessoa mandou nesta live.",
    "top": "Fala as 3 pessoas que mais mandaram mensagem na live.",
    "sons": "Fala a lista de sons. Cada som é um comando, como !ai; você cria os sons em Sons e presentes.",
    "copiar": "Copia o texto para o seu Ctrl+C. Só você e os mods podem usar, para ninguém trocar o que você copiou.",
    "mudo": "Para de ler o chat e apaga o que estava esperando. Respostas e avisos também param, mas os pedidos continuam entrando na fila.",
    "voltar": "Volta a ler o chat depois do !mudo.",
    "pular": "Corta a mensagem (ou o som) que a voz está falando agora e vai para a próxima.",
    "limpar": "Apaga as mensagens que estavam esperando para serem lidas.",
    "apelido": "Dá um apelido para alguém (ex.: apelido fulano Aninha). A voz passa a chamar a pessoa assim.",
    "velocidade": "Muda a velocidade da voz, de -10 a 10.",
    "volume": "Muda o volume da voz, de 0 a 100. Com + ou - na frente, sobe ou desce a partir do volume de agora (volume +10, volume -10).",
    "voz": "Troca a voz: francisca, thalita, antonio, raquel, duarte ou maria. Com sotaque de gringo: ava, emma, brian, william, "
           "vivienne, remy, seraphina, florian, giuseppe ou hyunsu. No Piper: faber, cadu ou jeff. No Kokoro: dora, "
           "alex ou santa. Sem nome, fala a lista.",
    "nomes": "Liga ou desliga o \"Fulano disse:\" antes das mensagens.",
    "plataforma": "Liga ou desliga falar de onde veio a mensagem: \"Fulano, na Twitch, disse:\". Serve para quem faz live em mais de um lugar ao mesmo tempo.",
    "bloquear": "Bloqueia uma palavra: mensagens com ela não são lidas em voz alta.",
    "desbloquear": "Desbloqueia uma palavra.",
    "silenciar": "A voz para de ler uma pessoa e os comandos dela são ignorados. Aceita o nome que aparece no chat ou o usuário. Não vale para você e os mods.",
    "liberar": "Tira alguém dos silenciados.",
    "ligar": "Religa um comando desligado (nome sem o símbolo).",
    "desligar": "Desliga um comando (nome sem o símbolo). O ligar e o desligar não podem ser desligados pelo chat.",
    "espera": "Muda quantos segundos cada pessoa espera entre um comando e outro (anti-spam).",
    "esperasom": "Muda quantos segundos o chat espera entre um som e outro.",
    "tamanho": "Muda quantas letras de cada mensagem são lidas.",
    "fila": "Muda quantas mensagens podem ficar esperando a voz.",
    "proximo": "Tira o próximo pedido da fila e fala de quem é.",
    "remover": "Tira da fila o pedido daquela posição (ex.: remover 3), sem atender.",
    "fecharpedidos": "Para de aceitar pedidos.",
    "abrirpedidos": "Volta a aceitar pedidos.",
    "zerarpedidos": "Apaga a fila de pedidos inteira.",
    "limitepedidos": "Muda o tamanho máximo da fila de pedidos.",
    "porpessoa": "Muda quantos pedidos cada pessoa pode ter na fila ao mesmo tempo (0 = sem limite). Não vale para você e os mods.",
    "filapedidos": "Liga ou desliga a fila. Desligada, cada pedido vai direto para o jogo (só nos jogos que recebem pedidos, como o osu!); se não conseguir mandar, ele fica guardado na fila.",
    "pedidopresente": "Liga ou desliga o pedido por presente: ligado, cada presente que a pessoa manda vale um !pedir. Não vale para você e os mods.",
    "mod": "Torna alguém moderador (o usuário, sem @). Vale para a plataforma de onde você mandou o comando; para outra, escreva twitch:usuario, youtube:usuario ou tiktok:usuario.",
    "desmod": "Tira alguém dos moderadores.",
}
PROTEGIDOS = ("ligar", "desligar")  # se desligar estes pelo chat, não daria para religar pelo chat


def comandos_do_jogo(so_mods: bool) -> list:
    m = jogos.ativo()
    return [c for c in (m.comandos() if m else []) if c.so_mods == so_mods]


def comandos_publicos() -> list:
    return [c.nome for c in comandos_do_jogo(False)] + COMANDOS_PUBLICOS


def comandos_mod() -> list:
    i = COMANDOS_MOD.index("desligar") + 1
    return COMANDOS_MOD[:i] + [c.nome for c in comandos_do_jogo(True)] + COMANDOS_MOD[i:]


def todos_comandos() -> list:
    """Os do núcleo, os do jogo escolhido e os personalizados."""
    return ["comandos"] + comandos_publicos() + comandos_mod() + COMANDOS_DONO + personalizados.nomes()


def apelidos_comando() -> dict:
    """!vol -> volume, e os nomes curtos do jogo escolhido (!mapa -> np no osu!)."""
    m = jogos.ativo()
    do_jogo = {a: c.nome for c in (m.comandos() if m else []) for a in c.apelidos}
    return {**APELIDOS_COMANDO, **do_jogo}


def comando_do_jogo(cmd: str):
    m = jogos.ativo()
    return next((c for c in (m.comandos() if m else []) if c.nome == cmd), None)


def reservados() -> set:
    """Nomes que um som não pode ter: os comandos do núcleo e os de todos os jogos, com os nomes curtos
    (com o som, trocar de jogo faria um comando sumir)."""
    nomes = set(TODOS_COMANDOS) | set(APELIDOS_COMANDO)
    for m in jogos.todos():
        for c in m.comandos():
            nomes |= {c.nome, *c.apelidos}
    return nomes


def descricao(cmd: str) -> str:
    jogo = jogos.atual()
    do_jogo = comando_do_jogo(cmd)
    return jogo.descricoes.get(cmd) or (do_jogo.descricao if do_jogo else DESCRICAO_COMANDO.get(cmd, ""))


def falado(cmd: str) -> str:
    do_jogo = comando_do_jogo(cmd)
    return (do_jogo.falado if do_jogo and do_jogo.falado else "") or FALADO.get(cmd, cmd)


def desativado(cmd: str) -> bool:
    """Comando desligado em COMANDOS_DESATIVADOS, ou som ou comando personalizado com "ligado": false."""
    meu = personalizados.achar(cmd)
    if meu:
        return not meu["ligado"]
    if cmd in config.SONS:
        return not config.SONS[cmd]["ligado"]
    apelidos = apelidos_comando()
    return apelidos.get(cmd, cmd) in [c.lstrip(config.PREFIXO).lower() for c in config.COMANDOS_DESATIVADOS]


def mover_sons_desligados() -> list:
    """Sons que estão em COMANDOS_DESATIVADOS (de versões anteriores, ou escritos lá à mão) passam a
    ficar desligados no próprio som, que é onde o app e o !ligar mexem. Devolve os que mudaram."""
    movidos = [c for c in config.COMANDOS_DESATIVADOS if efeitos.nome_de_som(c.lstrip(config.PREFIXO)) in config.SONS]
    if movidos:
        nomes = {efeitos.nome_de_som(c.lstrip(config.PREFIXO)) for c in movidos}
        config.SONS = {n: {**som, "ligado": som["ligado"] and n not in nomes} for n, som in config.SONS.items()}
        config.COMANDOS_DESATIVADOS = [c for c in config.COMANDOS_DESATIVADOS if c not in movidos]
    return movidos


FALADO = {"proximo": "próximo", "fecharpedidos": "fechar pedidos", "abrirpedidos": "abrir pedidos",
          "zerarpedidos": "zerar pedidos", "limitepedidos": "limite pedidos", "porpessoa": "por pessoa",
          "filapedidos": "fila pedidos", "esperasom": "espera som", "pedidopresente": "pedido presente"}  # como a voz fala cada comando

# !voz francisca -> nome da voz no config
VOZES = {"francisca": "pt-BR-FranciscaNeural", "thalita": "pt-BR-ThalitaMultilingualNeural",
         "antonio": "pt-BR-AntonioNeural", "antônio": "pt-BR-AntonioNeural", "raquel": "pt-PT-RaquelNeural",
         "duarte": "pt-PT-DuarteNeural", "maria": "windows", "windows": "windows",
         # vozes de outros países: falam português com sotaque
         "ava": "en-US-AvaMultilingualNeural", "emma": "en-US-EmmaMultilingualNeural",
         "brian": "en-US-BrianMultilingualNeural", "william": "en-AU-WilliamMultilingualNeural",
         "vivienne": "fr-FR-VivienneMultilingualNeural", "remy": "fr-FR-RemyMultilingualNeural",
         "seraphina": "de-DE-SeraphinaMultilingualNeural", "florian": "de-DE-FlorianMultilingualNeural",
         "giuseppe": "it-IT-GiuseppeMultilingualNeural", "hyunsu": "ko-KR-HyunsuMultilingualNeural"}

# comandos que mudam um número: comando -> (opção do config, o que a voz responde)
NUMERICOS = {
    "velocidade": ("velocidade", "Velocidade {}."),
    "volume": ("volume", "Volume {}."),
    "espera": ("espera_comando", "Agora cada pessoa espera {} segundos entre um comando e outro."),
    "esperasom": ("espera_som", "Agora o chat espera {} segundos entre um som e outro."),
    "tamanho": ("tamanho_maximo", "Vou ler até {} letras de cada mensagem."),
    "fila": ("fila_maxima", "A fila de fala agora guarda até {} mensagens."),
    "limitepedidos": ("pedidos_maximos", "A fila de pedidos agora aceita até {}."),
    "porpessoa": ("pedidos_por_pessoa", "Agora cada pessoa pode ter até {} pedidos na fila."),
}


def ajuda(lista, titulo: str) -> str:
    nomes = [falado(c) for c in lista if not desativado(c)]
    if not nomes:
        return "Nenhum comando ligado."
    texto = ", ".join(nomes[:-1]) + " e " + nomes[-1] if len(nomes) > 1 else nomes[0]
    return f"{titulo}: {texto}. Use com exclamação, por exemplo: exclamação {nomes[0]}."


def tratar_comando(user, nome: str, texto: str, dono: str) -> bool:
    """Executa um comando do chat. Retorna True se era um comando (e não deve ser lido)."""
    if not texto.startswith(config.PREFIXO):
        return False
    partes = texto[len(config.PREFIXO):].split(maxsplit=1)
    if not partes:
        return False
    cmd = partes[0].lower()
    arg = partes[1].strip() if len(partes) > 1 else ""
    uid = (user.unique_id or "").lower()
    plataforma = chat.plataforma_de(uid)
    if cmd in ("fechar", "abrir", "zerar", "limite") and arg.lower() == "pedidos" or \
            cmd == "limite" and arg.lower().startswith("pedidos "):
        cmd, arg = cmd + "pedidos", arg[len("pedidos"):].strip()  # aceita "!fechar pedidos" com espaço
    cmd = apelidos_comando().get(cmd, cmd)
    if desativado(cmd):
        return True  # comando desligado em COMANDOS_DESATIVADOS: ignora calado
    eh_dono = uid == dono.lower()
    eh_mod = chat.eh_moderador(uid, dono)

    # --- só você (o dono da live) ---
    if eh_dono and cmd in ("mod", "desmod"):
        alvo = chat.uid_citado(arg, plataforma) if arg.strip() else ""
        if not chat.usuario_sem_plataforma(alvo) or " " in alvo:
            fala.falar(f"Use: exclamação {cmd} e o usuário, sem arroba.")
            return True
        mods = [m for m in config.MODERADORES if m.lstrip("@").lower() != alvo]
        if cmd == "mod":
            config.mudar_config({"moderadores": mods + [alvo]})
            fala.falar(f"{chat.usuario_sem_plataforma(alvo)} agora é moderador.")
        elif len(mods) == len(config.MODERADORES):
            fala.falar(f"{chat.usuario_sem_plataforma(alvo)} não estava na lista de moderadores.")
        else:
            config.mudar_config({"moderadores": mods})
            fala.falar(f"{chat.usuario_sem_plataforma(alvo)} não é mais moderador.")
        return True

    # --- moderação (só você e os MODERADORES) ---
    if eh_mod:
        if cmd == "mudo":
            fala.mudar_mudo(True)
            eventos.log("[leitura pausada]")
            return True
        if cmd == "voltar":
            fala.mudar_mudo(False)
            fala.falar("Voltei a ler o chat.")
            return True
        if cmd == "pular":  # sem resposta falada: ela só atrasaria a próxima mensagem
            eventos.log("[fala pulada]" if fala.pular_fala() else "[nada para pular: a voz não está falando]")
            return True
        if cmd == "limpar":
            fala.limpar_fila()
            eventos.log("[fila de fala limpa]")
            return True
        if cmd == "apelido":  # só mods: se o chat escolhesse o próprio apelido, a voz falaria qualquer coisa
            partes = arg.split(maxsplit=1)
            apelido = chat.limpar(partes[1])[:30] if len(partes) > 1 else ""
            if not apelido:
                fala.falar("Use: exclamação apelido, o usuário sem arroba e o apelido.")
                return True
            alvo = chat.uid_citado(partes[0], plataforma)
            if chat.tem_palavra_bloqueada(apelido):
                fala.falar("Esse apelido não pode.")
                return True
            chat.salvar_apelido(alvo, apelido)
            fala.falar(f"Beleza, agora vou chamar {chat.usuario_sem_plataforma(alvo)} de {apelido}.")
            return True
        if cmd == "copiar":
            if not arg:
                fala.falar("Escreve o que quer copiar depois do comando.")
                return True
            try:
                chat.copiar_texto(arg)  # texto original, sem cortar links
                eventos.log(f"[copiado de {nome}: {arg}]")
                fala.falar(f"Copiei a mensagem de {nome}.")
            except OSError as e:
                eventos.log(f"[não deu para copiar: {e}]")
            return True
        if cmd in ("silenciar", "liberar"):
            if not arg:
                fala.falar(f"Use: exclamação {cmd} e o nome ou o usuário da pessoa.")
                return True
            alvo, visto, repetido = chat.achar_pessoa(arg, plataforma)
            if repetido:
                fala.falar("Tem mais de uma pessoa com esse nome. Use o usuário, sem arroba.")
                return True
            # a voz nunca repete quem é: o nome da pessoa pode ser justamente o problema
            outros = [u for u in config.USUARIOS_SILENCIADOS if u.strip().lstrip("@").lower() != alvo]
            if cmd == "liberar":
                if not alvo or len(outros) == len(config.USUARIOS_SILENCIADOS):
                    fala.falar("Essa pessoa não estava silenciada.")
                    return True
                config.mudar_config({"usuarios_silenciados": outros})
                eventos.log(f"[liberado: @{alvo}]")
                fala.falar("Pessoa liberada.")
                return True
            if not alvo:
                fala.falar("Não achei essa pessoa nesta live. Use o usuário, sem arroba.")
            elif chat.eh_moderador(alvo, dono):
                fala.falar("Você e os moderadores não podem ser silenciados.")
            else:
                config.mudar_config({"usuarios_silenciados": outros + [alvo]})
                eventos.log(f"[silenciado: @{alvo}]")
                fala.falar("Pessoa silenciada." if visto else
                      "Não vi essa pessoa nesta live, mas silenciei esse usuário. Confira se está certo.")
            return True
        if cmd in NUMERICOS:
            chave, resposta = NUMERICOS[cmd]
            try:
                n = int(arg.replace(" ", ""))  # "- 10" também vale
            except ValueError:
                fala.falar(f"Use: exclamação {falado(cmd)} e um número." +
                      (" Com mais ou menos na frente, sobe ou desce: exclamação volume mais 10." if cmd == "volume" else ""))
                return True
            if cmd == "volume" and arg.strip()[0] in "+-":  # !volume +10 / -10: sobe ou desce a partir do de agora
                n = max(0, min(100, config.VOLUME + n))  # já no limite: sem o aviso de "vai de 0 a 100"
            config.mudar_config({chave: n})  # fora do limite, usa o limite mais próximo
            valor = vars(config)[config.OPCOES[chave]]
            if cmd == "porpessoa" and valor in (0, 1):
                jogo = jogos.atual()
                resposta = f"Agora cada pessoa pode {jogo.verbo} quantos {jogo.item[1]} quiser." if valor == 0 else \
                    "Agora cada pessoa pode ter um pedido na fila."
            fala.falar(resposta.format(valor))
            return True
        if cmd == "voz":
            if config.SERVIDOR_VOZ in config.VOZES_LOCAIS:
                nomes = {v.split("_")[-1]: v for v in config.VOZES_LOCAIS[config.SERVIDOR_VOZ]}  # pf_dora -> dora
                voz = nomes.get(arg.lower().strip())
                if not voz:
                    fala.falar(f"Vozes do {config.SERVIDORES_VOZ[config.SERVIDOR_VOZ]}: {', '.join(n.title() for n in nomes)}. "
                          "Use: exclamação voz e o nome.")
                    return True
                config.mudar_config({f"voz_{config.SERVIDOR_VOZ}": voz})
                fala.falar("Voz trocada.")
                return True
            if config.SERVIDOR_VOZ not in ("gratis", "azure"):
                fala.falar(f"Agora quem fala é a voz {config.DO_SERVIDOR[config.SERVIDOR_VOZ]}. "
                      "Para trocar, abra as configurações.")
                return True
            voz = VOZES.get(arg.lower()) or next((v for v in VOZES.values() if v.lower() == arg.lower()), None)
            if not voz:
                fala.falar("Vozes: Francisca, Thalita, Antonio, Raquel, Duarte e Maria, que funciona sem internet. "
                      "Com sotaque de gringo: Ava, Emma, Brian, William, Vivienne, Remy, Seraphina, Florian, "
                      "Giuseppe e Hyunsu. Use: exclamação voz e o nome.")
                return True
            config.mudar_config({"voz": voz})
            fala.falar("Voz trocada.")
            return True
        if cmd == "nomes":
            config.mudar_config({"ler_nome": not config.LER_NOME})
            fala.falar("Vou ler os nomes." if config.LER_NOME else "Não vou mais ler os nomes.")
            return True
        if cmd == "plataforma":
            config.mudar_config({"ler_plataforma": not config.LER_PLATAFORMA})
            fala.falar("Vou falar de onde veio cada mensagem." if config.LER_PLATAFORMA else
                  "Não vou mais falar de onde veio a mensagem.")
            return True
        if cmd in ("bloquear", "desbloquear"):
            palavra = arg.lower()
            if not palavra:
                fala.falar(f"Use: exclamação {cmd} e a palavra.")
                return True
            outras = [p for p in config.PALAVRAS_BLOQUEADAS if p.lower() != palavra]
            if cmd == "bloquear":
                config.mudar_config({"palavras_bloqueadas": outras + [palavra]})
                eventos.log(f"[palavra bloqueada: {arg}]")  # não fala a palavra, ela pode ser um palavrão
            elif len(outras) == len(config.PALAVRAS_BLOQUEADAS):
                fala.falar("Essa palavra não estava bloqueada.")
            else:
                config.mudar_config({"palavras_bloqueadas": outras})
                eventos.log(f"[palavra desbloqueada: {arg}]")
                fala.falar("Palavra desbloqueada.")
            return True
        if cmd in ("ligar", "desligar"):
            alvo = arg.lstrip(config.PREFIXO).lower()
            alvo = apelidos_comando().get(alvo, alvo)
            if alvo not in todos_comandos() and alvo not in config.SONS:
                fala.falar(f"Use: exclamação {cmd} e o nome de um comando, sem a exclamação.")
                return True
            if personalizados.achar(alvo):
                personalizados.ligar(alvo, cmd == "ligar")
                fala.falar(f"Comando {alvo} {'ligado' if cmd == 'ligar' else 'desligado'}.")
                return True
            if alvo in config.SONS:
                config.mudar_config({"sons": {**config.SONS, alvo: {**config.SONS[alvo], "ligado": cmd == "ligar"}}})
                fala.falar(f"Som {alvo} {'ligado' if cmd == 'ligar' else 'desligado'}.")
                return True
            if alvo in PROTEGIDOS:
                fala.falar(f"O {alvo} não pode ser desligado pelo chat.")
                return True
            outros = [c for c in config.COMANDOS_DESATIVADOS
                      if apelidos_comando().get(c.lstrip(config.PREFIXO).lower(), c.lstrip(config.PREFIXO).lower()) != alvo]
            config.mudar_config({"comandos_desativados": outros + ([alvo] if cmd == "desligar" else [])})
            nome_falado = falado(alvo)
            fala.falar(f"Comando {nome_falado} desligado." if cmd == "desligar" else f"Comando {nome_falado} ligado.")
            return True
        do_jogo = comando_do_jogo(cmd)
        if do_jogo and do_jogo.so_mods:
            do_jogo.funcao(Chamada(nome, uid, arg, eh_mod, fala.falar))
            return True
        if cmd == "proximo":
            pedidos.proximo_pedido()
            return True
        if cmd == "remover":
            try:
                p = pedidos.remover(int(arg))
            except ValueError:
                p = None
            if not p:
                fala.falar(f"Use: exclamação remover e a posição na fila. Tem {len(pedidos.pedidos)} na fila.")
                return True
            fala.falar(f"Pedido de {p['nome']} removido. Faltam {len(pedidos.pedidos)}.")
            return True
        if cmd in ("fecharpedidos", "abrirpedidos"):
            pedidos.abrir_ou_fechar(cmd == "abrirpedidos")
            fala.falar("Pedidos abertos!" if pedidos.pedidos_abertos else "Pedidos fechados.")
            return True
        if cmd == "filapedidos":
            jogo = jogos.atual()
            if not jogo.manda_direto:
                fala.falar("Sem um jogo que receba os pedidos direto, como o osu, a fila fica sempre ligada.")
                return True
            config.mudar_config({"fila_pedidos": not config.FILA_PEDIDOS})
            fala.falar("Fila de pedidos ligada." if config.FILA_PEDIDOS else
                  f"Fila de pedidos desligada: os pedidos vão direto para {jogo.destino_direto}.")
            return True
        if cmd == "pedidopresente":
            config.mudar_config({"pedir_com_presente": not config.PEDIR_COM_PRESENTE})
            fala.falar(f"Pedido por presente ligado: cada presente vale um pedido{jogos.atual().de_item}." if config.PEDIR_COM_PRESENTE else
                  "Pedido por presente desligado: todo mundo pode pedir.")
            return True
        if cmd == "zerarpedidos":
            pedidos.zerar()
            fala.falar("Fila de pedidos zerada.")
            return True

    if cmd in comandos_mod() or cmd in COMANDOS_DONO:
        return True  # comando de moderação vindo de quem não pode: ignora calado
    meu = personalizados.achar(cmd)
    if meu and meu["so_mods"] and not eh_mod:
        return True

    # --- comandos de todo mundo ---
    sons = efeitos.sons_disponiveis()
    publicos = comandos_publicos()
    if cmd != "comandos" and cmd not in publicos and cmd not in sons and not meu:
        return False
    agora = time.time()
    espera_som = not eh_mod and agora - efeitos.ultimo_som < config.ESPERA_SOM
    if espera_som and (meu["som"] and not meu["texto"] if meu else cmd in sons):
        return True  # outro som tocou há pouco: ignora calado (e a pessoa não perde a vez dela)
    # cancelar o próprio pedido não espera nem conta como comando: quem errou o pedido corrige logo.
    # Não vira spam porque, para cancelar de novo, a pessoa precisa de outro !pedir, e esse espera.
    # com mais de um pedido, o cancelar tira o mais recente
    pedido_meu = next((i for i in reversed(range(len(pedidos.pedidos))) if pedidos.pedidos[i]["uid"] == uid), None) \
        if cmd == "cancelar" else None
    if pedido_meu is None:
        if not eh_mod and agora - ultimo_comando.get(uid, 0) < config.ESPERA_COMANDO:
            return True  # anti-spam: ignora calado
        ultimo_comando[uid] = agora
    # no mudo a voz fica calada, mas os pedidos (e os contadores dos comandos personalizados) não podem se perder
    if fala.pausado and cmd not in ("pedir", "cancelar") and not meu:
        return True
    # no mudo, a resposta aparece só na janela
    dizer = (lambda frase: eventos.log(f"  (no mudo, não falei: {frase})")) if fala.pausado else fala.falar

    if meu:  # com texto e som, na espera entre sons sai só o texto
        if meu["som"] and not espera_som and not fala.pausado:
            efeitos.ultimo_som = agora
        personalizados.executar(cmd, nome, arg, not espera_som, dizer)
        return True
    do_jogo = comando_do_jogo(cmd)
    if do_jogo:
        do_jogo.funcao(Chamada(nome, uid, arg, eh_mod, dizer))
        return True
    if cmd in sons:
        efeitos.ultimo_som = agora
        eventos.log(f"[som {config.PREFIXO}{cmd}, de {nome}]")
        fala.tocar_som(sons[cmd])
        return True
    if cmd == "comandos":
        # mods: "!comandos" = moderação, "!comandos chat" = os de todo mundo, "!comandos todos" = tudo
        qual = arg.lower() if eh_mod else ""
        publicos = publicos + personalizados.nomes(so_mods=False)
        moderacao = comandos_mod() + (COMANDOS_DONO if eh_dono else []) + personalizados.nomes(so_mods=True)
        if qual in ("todos", "tudo"):
            fala.falar(ajuda(publicos + moderacao, "Todos os comandos"))
        elif qual in ("chat", "publicos", "públicos"):
            fala.falar(ajuda(publicos, "Comandos de todo mundo"))
        elif eh_mod:
            fala.falar(ajuda(moderacao, "Comandos de moderação") +
                  " Os de todo mundo: exclamação comandos chat. Todos: exclamação comandos todos.")
        else:
            fala.falar(ajuda(publicos, "Comandos"))
    elif cmd == "sons":
        nomes = [n for n in sons if not desativado(n)]
        if not nomes:
            fala.falar("Ainda não tem nenhum som.")
        else:
            lista = ", ".join(nomes[:-1]) + " e " + nomes[-1] if len(nomes) > 1 else nomes[0]
            fala.falar(f"Sons: {lista}. Use com exclamação, por exemplo: exclamação {nomes[0]}.")
    elif cmd == "mensagens":
        with registros.trava:
            n = registros.pessoas.get(user.unique_id, {}).get("mensagens", 0)
        fala.falar(f"{nome}, você mandou {n} {'mensagem' if n == 1 else 'mensagens'} nesta live.")
    elif cmd == "top":
        with registros.trava:
            top = sorted((kv for kv in registros.pessoas.items() if not chat.silenciado(kv[0].lower(), dono)),
                         key=lambda kv: -kv[1]["mensagens"])[:3]
        apelidos = chat.carregar_apelidos()
        nomes = [f"{chat.nome_para_falar(apelidos.get(u.lower(), p['nome']))}, com {p['mensagens']}"
                 for u, p in top if p["mensagens"]]
        fala.falar("Quem mais falou: " + "; ".join(nomes) + "." if nomes else "Ninguém falou ainda.")
    elif cmd == "pedir":
        meus = [i for i, p in enumerate(pedidos.pedidos, 1) if p["uid"] == uid]  # posições dos pedidos da pessoa
        no_limite = config.PEDIDOS_POR_PESSOA and not eh_mod and len(meus) >= config.PEDIDOS_POR_PESSOA
        pagar = config.PEDIR_COM_PRESENTE and not eh_mod  # gasta um dos pedidos que a pessoa ganhou com presente
        pagador = uid if pedidos.creditos.get(uid) else pedidos.GERAL  # sem nenhum dela: usa um do geral
        jogo = jogos.atual()
        if not pedidos.pedidos_abertos:
            dizer(f"{nome}, os pedidos estão fechados agora.")
        elif pagar and not pedidos.creditos.get(pagador):
            dizer(f"{nome}, para {jogo.verbo} {pedidos.um_ou_quantos(1)}, mande um presente antes. "
                  "Cada presente vale um pedido.")
        elif not arg:
            dizer(f"{nome}, manda {jogo.dica_pedido} depois do comando.")
        elif not pedidos.fila_ligada():  # sem fila: vai direto para o jogo (o chat do osu!), sem a voz anunciar
            if chat.tem_palavra_bloqueada(arg):
                dizer(f"{nome}, esse pedido não pode.")
                return True
            p = pedidos.novo_pedido(uid, nome, arg, pagador if pagar else "")  # pago: de quem é o crédito gasto
            if pagar:  # foi para o jogo: não volta mais. Se não conseguir ir, fica na fila e vale a regra dela
                pedidos.mudar_creditos(pagador, -1)
            pedidos.renovar_creditos(uid)
            eventos.log(f"[pedido de {nome}: {arg}]" + (f"\n  {p['url']}" if p["url"] else ""))
            threading.Thread(target=jogo.abrir_pedido, args=(p, False), daemon=True).start()
        elif no_limite and len(meus) == 1:
            dizer(f"{nome}, você já tem um pedido na fila, na posição {meus[0]}.")
        elif no_limite:  # o limite pode ter baixado com a pessoa já tendo mais pedidos que ele
            dizer(f"{nome}, você já tem {len(meus)} pedidos na fila, e o máximo por pessoa é {config.PEDIDOS_POR_PESSOA}.")
        elif len(pedidos.pedidos) >= config.PEDIDOS_MAXIMOS:
            dizer(f"{nome}, a fila de pedidos está cheia.")
        elif chat.tem_palavra_bloqueada(arg):
            dizer(f"{nome}, esse pedido não pode.")
        else:
            pedidos.pedidos.append(pedidos.novo_pedido(uid, nome, arg, pagador if pagar else ""))
            pedidos.salvar_pedidos()
            sobra = pedidos.mudar_creditos(pagador, -1) if pagar else 0
            pedidos.renovar_creditos(uid)
            eventos.log(f"[novo pedido de {nome}: {arg}]" + ("" if not pagar else f" (do geral, que ainda tem {sobra})" if pagador == pedidos.GERAL
                                                          else f" (ainda pode pedir {sobra})"))
            dizer(f"Pedido de {nome} anotado, posição {len(pedidos.pedidos)}." +
                  (f" Era do geral, que ainda tem {sobra}." if pagar and pagador == pedidos.GERAL else
                   f" Você ainda pode pedir {sobra}." if sobra else ""))
    elif cmd == "cancelar":
        if pedido_meu is None:
            dizer(f"{nome}, você não tem pedido na fila.")
        else:
            p = pedidos.pedidos.pop(pedido_meu)
            pedidos.salvar_pedidos()
            pedidos.devolver_credito(p)
            eventos.log(f"[pedido cancelado por {nome}: {p['texto']}]")
            falta = 0 if eh_mod else config.ESPERA_COMANDO - (agora - ultimo_comando.get(uid, 0))
            dizer(f"{nome}, pedido cancelado." +
                  (f" Pode pedir de novo em {int(falta) + 1} segundos." if falta > 0 else ""))
    elif cmd == "pedidos" and not pedidos.fila_ligada():
        n = len(pedidos.pedidos)  # os que não conseguiram ir para o jogo e ficaram guardados
        fala.falar(f"A fila de pedidos está desligada: os pedidos vão direto para o {jogos.atual().nome_falado}." +
              (f" Tem {n} {'guardado' if n == 1 else 'guardados'} na fila." if n else "") +
              ("" if pedidos.pedidos_abertos else " Os pedidos estão fechados."))
    elif cmd == "pedidos":
        meus = [str(i) for i, p in enumerate(pedidos.pedidos, 1) if p["uid"] == uid]
        n = len(pedidos.pedidos)
        texto = "Não tem pedidos na fila." if n == 0 else \
            f"Tem {n} {'pedido' if n == 1 else 'pedidos'} na fila."
        if len(meus) == 1:
            texto += f" O seu é o número {meus[0]}."
        elif meus:
            texto += f" Os seus são os números {', '.join(meus[:-1])} e {meus[-1]}."
        if config.PEDIR_COM_PRESENTE and not eh_mod:
            n = pedidos.creditos.get(uid, 0)
            geral = pedidos.creditos.get(pedidos.GERAL, 0)
            if geral:
                texto += f" No geral tem {geral} para qualquer um pedir."
            jogo = jogos.atual()
            texto += f" Você pode {jogo.verbo} {pedidos.quantos(n)}." if n else "" if geral else \
                f" Para {jogo.verbo} {pedidos.um_ou_quantos(1)}, mande um presente: cada presente vale um pedido."
        if not pedidos.pedidos_abertos:
            texto += " Os pedidos estão fechados."
        fala.falar(texto)
    return True
