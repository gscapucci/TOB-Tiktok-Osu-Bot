"""Configurações: valores padrão, config.json, conferir e aplicar as opções."""


import copy
import json
import os
import sys
import threading

# ---------------- Configurações ----------------
# Estes são os valores padrão. Para mudar, use o app ou edite o
# config.json ao lado do programa (ele é criado sozinho na primeira vez que o programa abre).
TIKTOK_USUARIO = ""     # seu usuário do TikTok, sem @ (perguntado e guardado na primeira vez)
TWITCH_CANAL = ""       # o seu canal da Twitch (o que vem depois de twitch.tv/)
YOUTUBE_CANAL = ""      # o seu canal do YouTube (o @). Com mais de um preenchido, lê as lives juntas

# Vozes disponíveis (as neurais precisam de internet e soam mais naturais):
#   "pt-BR-FranciscaNeural"           feminina
#   "pt-BR-ThalitaMultilingualNeural" feminina
#   "pt-BR-AntonioNeural"             masculina
#   "pt-PT-RaquelNeural"              feminina (Portugal)
#   "pt-PT-DuarteNeural"              masculina (Portugal)
#   "en-US-AvaMultilingualNeural"     feminina, EUA, fala português com sotaque
#   "en-US-EmmaMultilingualNeural"    feminina, EUA, fala português com sotaque
#   "en-US-BrianMultilingualNeural"   masculina, EUA, fala português com sotaque
#   "en-AU-WilliamMultilingualNeural" masculina, Austrália, fala português com sotaque
#   "fr-FR-VivienneMultilingualNeural" feminina, França, fala português com sotaque
#   "fr-FR-RemyMultilingualNeural"    masculina, França, fala português com sotaque
#   "de-DE-SeraphinaMultilingualNeural" feminina, Alemanha, fala português com sotaque
#   "de-DE-FlorianMultilingualNeural" masculina, Alemanha, fala português com sotaque
#   "it-IT-GiuseppeMultilingualNeural" masculina, Itália, fala português com sotaque
#   "ko-KR-HyunsuMultilingualNeural"  masculina, Coreia, fala português com sotaque
#   "windows"                         voz Maria do Windows (funciona offline)
VOZ = "pt-BR-FranciscaNeural"
# Servidor que gera a voz neural:
#   "gratis"     Microsoft grátis, sem cadastro (usa a VOZ acima). Falha de vez em quando.
#   "azure"      Microsoft Azure com a SUA chave: as mesmas vozes da VOZ acima, pelo serviço oficial
#   "google"     Google Cloud Text-to-Speech com a SUA chave (voz em VOZ_GOOGLE)
#   "elevenlabs" ElevenLabs com a SUA chave (voz em VOZ_ELEVENLABS)
#   "openai"     OpenAI com a SUA chave (voz em VOZ_OPENAI)
#   "piper"      Piper: grátis, roda no próprio PC, sem internet (voz em VOZ_PIPER). Leve.
#   "kokoro"     Kokoro: grátis, roda no próprio PC, sem internet (voz em VOZ_KOKORO). Soa melhor que o
#                Piper, mas precisa de um PC mais forte.
# Os pagos cobram na conta de quem pôs a chave (todos têm uma cota grátis por mês). As vozes do Piper e do
# Kokoro são baixadas na primeira vez que forem usadas (pasta "vozes", ao lado do programa).
# Se o servidor falhar, a mensagem sai na voz do Windows, como sempre.
SERVIDOR_VOZ = "gratis"
VOZ_PIPER = "faber"     # faber, cadu ou jeff
VOZ_KOKORO = "pf_dora"  # pf_dora (feminina), pm_alex ou pm_santa (masculinas)
CHAVE_AZURE = ""
REGIAO_AZURE = "brazilsouth"  # a região onde o recurso de Fala foi criado no portal da Azure
CHAVE_GOOGLE = ""
VOZ_GOOGLE = "pt-BR-Neural2-A"  # nomes em cloud.google.com/text-to-speech/docs/voices
CHAVE_ELEVENLABS = ""
VOZ_ELEVENLABS = "JBFqnCBsd6RMkjVDRZzb"  # o "Voice ID" da voz, na biblioteca de vozes do site
CHAVE_OPENAI = ""
VOZ_OPENAI = "nova"  # alloy, ash, coral, echo, fable, nova, onyx, sage ou shimmer
VELOCIDADE = 1          # -10 (lento) a 10 (rápido)
VOLUME = 100            # 0 a 100
LER_NOME = True         # falar "Fulano disse: ..." antes da mensagem
LER_PLATAFORMA = False  # falar de onde veio: "Fulano, na Twitch, disse: ..." (para quem faz live em mais de uma)
TAMANHO_MAXIMO = 200    # corta mensagens muito longas
FILA_MAXIMA = 15        # se o chat estiver muito rápido, descarta as mais antigas
PALAVRAS_BLOQUEADAS = []  # ex.: ["spam", "palavrão"]
USUARIOS_SILENCIADOS = []  # usuários (sem @) que a voz não lê e cujos comandos são ignorados

# Comandos do chat (veja a lista completa em tratar_comando)
PREFIXO = "!"
MODERADORES = []        # usuários (sem @) que podem usar os comandos de moderação, além de você
ESPERA_COMANDO = 15     # segundos que cada pessoa espera entre um comando e outro
ESPERA_SOM = 10         # depois de um som (!ai), segundos até o chat poder tocar outro
# comandos de som: "comando": {"arquivo": "arquivo da pasta sons" (aceita caminho completo), "volume": 0 a 100,
# "ligado": true ou false}. O volume do som é uma parte do volume geral (100 = igual à voz).
# No config.json também vale só "comando": "arquivo" (volume 100, ligado).
# Os arquivos destes vêm no zip.
SONS = {"ai": {"arquivo": "ai-ai-ai.mp3", "volume": 100, "ligado": True},
        "ban": {"arquivo": "banido_FzWiL58.mp3", "volume": 100, "ligado": True},
        "banido": {"arquivo": "banido_FzWiL58.mp3", "volume": 100, "ligado": True},
        "quecano": {"arquivo": "metal-pipe-clang.mp3", "volume": 100, "ligado": True},
        "cano": {"arquivo": "metal-pipe-clang.mp3", "volume": 100, "ligado": True},
        "zap": {"arquivo": "som-do-zap-zap-estourado.mp3", "volume": 100, "ligado": True},
        "fah": {"arquivo": "fahhhhhhhhhhhhhh.mp3", "volume": 100, "ligado": True}}
# comandos personalizados, criados no app: "comando": {"texto": o que a voz fala, "som": um dos SONS ("" = nenhum),
# "so_mods": true (só você e os mods) ou false (todo mundo), "ligado": true ou false}
# No texto: {nome}, {texto}, {contador} e {sorteio:sim|não|talvez} (veja personalizados.py).
MEUS_COMANDOS = {}
# presentes da live que tocam um dos SONS: "nome do presente": "som". ex.: {"Rose": "fah", "GG": "ai"}
# O nome é o que aparece na janela quando alguém manda o presente (maiúsculas e espaços tanto faz).
PRESENTES = {}
# metas de curtidas do TikTok: a cada tantas curtidas na live, toca um dos SONS: "número": "som".
# ex.: {"100": "ai", "1000": "fah"} toca o !ai a cada 100 curtidas e o !fah a cada 1000 (as duas juntas: só a maior)
METAS_CURTIDAS = {}
PEDIDOS_MAXIMOS = 30    # tamanho máximo da fila de pedidos
PEDIDOS_POR_PESSOA = 1  # quantos pedidos cada pessoa pode ter na fila ao mesmo tempo (0 = sem limite)
FILA_PEDIDOS = True     # False: num jogo que recebe pedidos (osu!), cada !pedir vai direto para ele, sem fila
PEDIR_COM_PRESENTE = False  # True: cada presente que a pessoa manda vale um !pedir (você e os mods não precisam)
TEXTO_FILA = ""         # o texto em destaque na Janela da fila ("" = o do jogo: "Peça com !pedir <id/link/nome>")
PRESENTE_GERAL_LIVES = 0  # lives sem a pessoa pedir até os pedidos dela irem para todo mundo usar (0 = nunca vão)
COMANDOS_DESATIVADOS = []  # comandos desligados, sem o "!". ex.: ["copiar", "top"]
# atalhos de teclado: "tecla": "comando". Cada tecla faz o mesmo que você mandar o comando no chat, mesmo com o
# jogo na frente (só no Windows). O comando pode ter o que vem depois dele ("volume 50") e pode ser um som ("ai").
# Teclas: "ctrl+alt+n", "ctrl+shift+p", "pause", "ctrl+num5", "f13"... O jogo não recebe essas teclas: use as que
# você não usa nele. ex.: {"ctrl+alt+n": "proximo", "ctrl+alt+m": "mudo", "ctrl+alt+cima": "volume +10"}
ATALHOS = {"ctrl+alt+n": "proximo", "ctrl+alt+p": "pular"}

# Jogo com suporte especial (pasta jogos): "nenhum" (funciona com qualquer jogo) ou "osu" (osu!).
JOGO = "nenhum"
# As opções de cada jogo (os valores padrão ficam no módulo de cada jogo, em jogos\). No osu!:
#   tosu_url        endereço do tosu, que lê os dados do osu! (precisa estar aberto junto com o jogo)
#   avisar_mapa     falar "Agora: Artista - Música" quando você começa a jogar um mapa novo
#   avisar_recorde  falar quando você bate o recorde de PP da live
#   abrir_painel_tosu  abrir a página do tosu no navegador quando o programa abre o tosu
#   osu_usuario e osu_irc_senha: com os dois, o !proximo manda o pedido no seu chat do osu! em vez de abrir o
#                   navegador. A senha NÃO é a da conta: é a de IRC, em osu.ppy.sh > Configurações > Legacy API.
JOGOS = {"osu": {"avisar_mapa": True, "avisar_recorde": True, "tosu_url": "http://127.0.0.1:24050/json/v2",
                 "abrir_painel_tosu": False, "osu_usuario": "", "osu_irc_senha": ""}}

# ---------------- Registro de quem entrou / mensagens ----------------
# Pasta do programa: a do .exe quando empacotado, senão a que tem o leitor_chat.py e a pasta leitor
PASTA = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else
                        os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # leitor\nucleo\ -> a pasta
PASTA_REGISTROS = os.path.join(PASTA, "registros")


def pasta_tosu() -> str:
    """A pasta tosu ao lado do programa. O .exe recém-gerado roda de dentro da dist, sem o tosu ao
    lado: nesse caso vale a da pasta de cima (a do projeto)."""
    pasta = os.path.join(PASTA, "tosu")
    if os.path.basename(PASTA).lower() == "dist" and not os.path.exists(os.path.join(pasta, "tosu.exe")):
        de_cima = os.path.join(os.path.dirname(PASTA), "tosu")
        if os.path.exists(os.path.join(de_cima, "tosu.exe")):
            return de_cima
    return pasta


ARQUIVO_CONFIG = os.path.join(PASTA, "config.json")
PASTA_SONS = os.path.join(PASTA, "sons")  # onde ficam os arquivos dos SONS (o app copia para cá)

# nome no config.json -> variável aqui do programa
OPCOES = {nome.lower(): nome for nome in (
    "TIKTOK_USUARIO", "TWITCH_CANAL", "YOUTUBE_CANAL", "VOZ", "SERVIDOR_VOZ", "CHAVE_AZURE", "REGIAO_AZURE", "CHAVE_GOOGLE", "VOZ_GOOGLE",
    "CHAVE_ELEVENLABS", "VOZ_ELEVENLABS", "CHAVE_OPENAI", "VOZ_OPENAI", "VOZ_PIPER", "VOZ_KOKORO", "VELOCIDADE", "VOLUME", "LER_NOME", "LER_PLATAFORMA", "TAMANHO_MAXIMO", "FILA_MAXIMA", "PALAVRAS_BLOQUEADAS",
    "USUARIOS_SILENCIADOS", "PREFIXO", "MODERADORES", "ESPERA_COMANDO", "ESPERA_SOM", "SONS", "MEUS_COMANDOS", "PRESENTES", "METAS_CURTIDAS", "PEDIDOS_MAXIMOS", "PEDIDOS_POR_PESSOA", "FILA_PEDIDOS", "PEDIR_COM_PRESENTE", "PRESENTE_GERAL_LIVES", "TEXTO_FILA", "COMANDOS_DESATIVADOS", "ATALHOS",
    "JOGO", "JOGOS")}
OPCOES_ANTIGAS = ("janela_pedidos", "atalho_proximo", "web_porta", "web_rede_local", "abrir_pagina")  # opções de versões anteriores: ignoradas sem aviso
# (o atalho_proximo virou um dos ATALHOS: carregar_config passa ele para lá)
# opções do osu! de antes dos módulos de jogo: carregar_config passa elas para "jogos": {"osu": {...}}
ANTIGAS_OSU = ("tosu_url", "avisar_mapa", "avisar_recorde", "osu_usuario", "osu_irc_senha")
SECRETAS = ("chave_azure", "chave_google", "chave_elevenlabs", "chave_openai")  # o app nunca
# mostra: só diz se tem uma salva e deixa trocar
SERVIDORES_VOZ = {"gratis": "Microsoft grátis", "azure": "Azure", "google": "Google", "elevenlabs": "ElevenLabs",
                  "openai": "OpenAI", "piper": "Piper", "kokoro": "Kokoro"}  # servidor -> nome falado
DO_SERVIDOR = {"gratis": "da Microsoft", "azure": "da Azure", "google": "do Google", "elevenlabs": "da ElevenLabs",
               "openai": "da OpenAI", "piper": "do Piper", "kokoro": "do Kokoro"}  # "a chave da Azure", "a voz do Google"
VOZES_LOCAIS = {"piper": ("faber", "cadu", "jeff"), "kokoro": ("pf_dora", "pm_alex", "pm_santa")}
LIMITES = {"VELOCIDADE": (-10, 10), "VOLUME": (0, 100), "TAMANHO_MAXIMO": (1, None), "FILA_MAXIMA": (1, None),
           "ESPERA_COMANDO": (0, None), "ESPERA_SOM": (0, None), "PEDIDOS_MAXIMOS": (1, None), "PEDIDOS_POR_PESSOA": (0, None), "PRESENTE_GERAL_LIVES": (0, None)}


def config_atual() -> dict:
    return {chave: globals()[nome] for chave, nome in OPCOES.items()}


PADROES = copy.deepcopy(config_atual())  # como vem de fábrica, antes de ler o config.json (o guia mostra)


def salvar_config():
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config_atual(), f, ensure_ascii=False, indent=2)


trava_config = threading.Lock()  # o chat e o app podem mudar as configurações ao mesmo tempo


def mudar_config(mudancas: dict) -> list:
    """Aplica as mudanças (do chat ou do app) e grava no config.json. Devolve os avisos."""
    with trava_config:
        avisos = aplicar_config(mudancas)
        comandos.mover_sons_desligados()
        try:
            salvar_config()
        except OSError as e:
            avisos.append(f"mudei agora, mas não consegui gravar o config.json ({e}).")
    fala.esquecer_silenciados()
    fala.adiantar_voz_local()
    atalhos.trocar_atalho()
    jogos.acertar()
    eventos.emitir("config")
    for aviso in avisos:
        eventos.log(f"*** {aviso}")
    return avisos


def aplicar_config(config: dict) -> list:
    """Confere e aplica as opções (do config.json ou do app). Devolve os avisos do que não deu."""
    avisos = []
    for chave, valor in config.items():
        nome = OPCOES.get(chave.lower())
        if nome is None:
            if chave.lower() in OPCOES_ANTIGAS:
                continue
            avisos.append(f"não conheço a opção \"{chave}\" (escrita errada?). Ignorando.")
            continue
        atual = globals()[nome]
        esperado = type(atual)
        # em Python True/False também contam como número; aqui não podem
        ok = isinstance(valor, esperado) and not (esperado is int and isinstance(valor, bool))
        if ok and esperado is list:
            ok = all(isinstance(x, str) for x in valor)
        if ok and esperado is dict and nome not in ("SONS", "MEUS_COMANDOS", "JOGOS"):  # conferidos logo abaixo
            ok = all(isinstance(k, str) and isinstance(v, str) for k, v in valor.items())
        if not ok:
            avisos.append(f"\"{chave}\" deveria ser {TIPOS.get(esperado, esperado.__name__)}. "
                          f"Mantive: {json.dumps(atual, ensure_ascii=False)}")
            continue
        if nome == "TIKTOK_USUARIO":
            valor = valor.strip().lstrip("@")
        if nome == "TWITCH_CANAL":
            valor = chat.canal_da_twitch(valor)
        if nome == "YOUTUBE_CANAL":
            escrito, valor = valor.strip(), chat.canal_do_youtube(valor)
            if escrito and not valor:
                avisos.append(f"\"{chave}\": \"{escrito}\" é o link de um vídeo. Coloque o seu canal (o @, como "
                              f"youtube.com/@fulano). Mantive: {json.dumps(atual, ensure_ascii=False)}")
                continue
        if nome == "SONS":
            valor, avisos_sons = efeitos.conferir_sons(valor)
            avisos += avisos_sons
        if nome == "MEUS_COMANDOS":
            valor, avisos_meus = personalizados.conferir(valor)
            avisos += avisos_meus
        if nome == "PRESENTES":
            valor, avisos_presentes = efeitos.conferir_presentes(valor)
            avisos += avisos_presentes
        if nome == "METAS_CURTIDAS":
            valor, avisos_metas = efeitos.conferir_metas(valor)
            avisos += avisos_metas
        if nome == "SERVIDOR_VOZ":
            valor = valor.strip().lower()
            if valor not in SERVIDORES_VOZ:
                avisos.append(f"\"{chave}\" vai de: {', '.join(SERVIDORES_VOZ)}. "
                              f"Mantive: {json.dumps(atual, ensure_ascii=False)}")
                continue
        if nome.startswith(("CHAVE_", "REGIAO_", "VOZ_")):
            valor = valor.strip()
        if nome in ("VOZ_PIPER", "VOZ_KOKORO"):
            valor = valor.lower()
            opcoes = VOZES_LOCAIS[nome[4:].lower()]
            if valor not in opcoes:
                avisos.append(f"\"{chave}\" vai de: {', '.join(opcoes)}. "
                              f"Mantive: {json.dumps(atual, ensure_ascii=False)}")
                continue
        if nome == "JOGO":
            valor = valor.strip().lower()
            if valor not in (jogos.NENHUM, *jogos.disponiveis()):
                avisos.append(f"\"{chave}\" vai de: {', '.join((jogos.NENHUM, *jogos.disponiveis()))}. "
                              f"Mantive: {json.dumps(atual, ensure_ascii=False)}")
                continue
        if nome == "JOGOS":
            valor, avisos_jogos = conferir_jogos(valor)
            avisos += avisos_jogos
        if nome == "ATALHOS":
            valor, avisos_atalhos = atalhos.conferir_atalhos(valor)
            avisos += avisos_atalhos
        if nome == "PREFIXO" and not valor.strip():
            avisos.append(f"\"{chave}\" não pode ficar vazio. Mantive: {json.dumps(atual, ensure_ascii=False)}")
            continue
        if nome in LIMITES:
            menor, maior = LIMITES[nome]
            ajustado = max(menor, valor) if maior is None else max(menor, min(maior, valor))
            if ajustado != valor:
                avisos.append(f"\"{chave}\" vai de {menor} a {maior if maior is not None else 'quanto quiser'}. "
                              f"Usei {ajustado}.")
                valor = ajustado
        globals()[nome] = valor
    if any(c.lower() == "atalhos" for c in config):  # depois do resto: os sons podem ter vindo junto
        avisos += atalhos.atalhos_sem_comando()
    if any(c.lower() == "meus_comandos" for c in config):
        avisos += personalizados.nomes_repetidos()
    return avisos


def conferir_jogos(valores: dict) -> tuple:
    """As opções de cada jogo: completa com os padrões do módulo e confere o tipo de cada uma.
    Um jogo que esta versão não conhece fica como está (pode ser de uma versão mais nova)."""
    limpos, avisos = {}, []
    modulos = {m.id: m for m in jogos.todos()}
    for jogo, opcoes in valores.items():
        if jogo not in modulos:
            limpos[jogo] = opcoes
            continue
        if not isinstance(opcoes, dict):
            avisos.append(f"as opções do {modulos[jogo].nome} deveriam ser uma lista de \"nome\": valor entre {{ }}. "
                          "Usei as padrão.")
            opcoes = {}
        atuais = JOGOS.get(jogo, {})
        certas = {}
        for opcao in modulos[jogo].opcoes:
            valor = opcoes.get(opcao.chave, atuais.get(opcao.chave, opcao.padrao))
            esperado = type(opcao.padrao)
            if not isinstance(valor, esperado) or (esperado is int and isinstance(valor, bool)):
                avisos.append(f"\"{opcao.chave}\" do {modulos[jogo].nome} deveria ser "
                              f"{TIPOS.get(esperado, esperado.__name__)}. Usei: {json.dumps(opcao.padrao)}")
                valor = opcao.padrao
            certas[opcao.chave] = valor.strip() if isinstance(valor, str) else valor
        for chave in opcoes:
            if chave not in certas:
                avisos.append(f"o {modulos[jogo].nome} não tem a opção \"{chave}\" (escrita errada?). Ignorando.")
        limpos[jogo] = certas
    for m in modulos.values():  # jogo que não estava no config.json: com os padrões
        limpos.setdefault(m.id, {**m.padroes(), **JOGOS.get(m.id, {})})
    return limpos, avisos


def migrar_osu(config: dict) -> bool:
    """Versões antigas guardavam as opções do osu! soltas (tosu_url, osu_usuario...): passam para
    "jogos": {"osu": {...}}, e quem já usava o programa continua com o osu! escolhido. Devolve se mudou."""
    antigas = {c: config.pop(c) for c in [c for c in config if c.lower() in ANTIGAS_OSU]}
    if not antigas:
        return False
    chave_jogos = next((c for c in config if c.lower() == "jogos"), "jogos")
    todos = config.get(chave_jogos)
    todos = dict(todos) if isinstance(todos, dict) else {}
    osu = todos.get("osu") if isinstance(todos.get("osu"), dict) else {}
    todos["osu"] = {**{c.lower(): v for c, v in antigas.items()}, **osu}  # o que já estava em jogos ganha
    config[chave_jogos] = todos
    if not any(c.lower() == "jogo" for c in config):
        config["jogo"] = "osu"
    return True


def carregar_config():
    """Lê o config.json (criando com os valores padrão se não existir)."""
    if not os.path.exists(ARQUIVO_CONFIG):
        salvar_config()
        eventos.log(f"Criei o arquivo de configurações: {ARQUIVO_CONFIG}\n")
        return
    try:
        with open(ARQUIVO_CONFIG, encoding="utf-8-sig") as f:
            config = json.load(f)
        if not isinstance(config, dict):
            raise ValueError("o arquivo precisa começar com { e terminar com }")
    except (ValueError, UnicodeDecodeError) as e:
        if isinstance(e, json.JSONDecodeError):
            eventos.log(f"*** ERRO no config.json, perto da linha {e.lineno}, coluna {e.colno}.\n"
                  f"*** Confira: true/false em minúsculo, textos entre aspas, vírgula entre os itens\n"
                  f"*** e nenhuma vírgula depois do último item.")
        else:
            eventos.log(f"*** ERRO no config.json: {e}")
        eventos.log("*** Usando as configurações padrão. Corrija o arquivo e abra o programa de novo.\n")
        return
    # versões antigas tinham só o "atalho_proximo": ele vira um dos "atalhos" ("" = desligado = nenhum atalho)
    antigo = next((c for c in config if c.lower() == "atalho_proximo"), None)
    migrou = antigo is not None and not any(c.lower() == "atalhos" for c in config)
    if migrou:
        tecla = config[antigo]
        config["atalhos"] = {tecla: "proximo"} if isinstance(tecla, str) and tecla.strip() else {}
    migrou_osu = migrar_osu(config)
    avisos = aplicar_config(config)
    sons_movidos = comandos.mover_sons_desligados()
    for aviso in avisos:
        eventos.log(f"*** config.json: {aviso}")
    for aviso in efeitos.sons_configurados()[1]:
        eventos.log(f"*** som {aviso}")
    for presente, som in PRESENTES.items():
        if som not in SONS:
            eventos.log(f"*** presente \"{presente}\": não tem nenhum som {PREFIXO}{som} em \"sons\".")
    for meta, som in METAS_CURTIDAS.items():
        if som not in SONS:
            eventos.log(f"*** meta de {meta} curtidas: não tem nenhum som {PREFIXO}{som} em \"sons\".")
    # versão nova com opções novas: acrescenta só elas, com o valor padrão, sem mexer no resto.
    # Com algum aviso não grava, para não apagar o que a pessoa ainda precisa corrigir.
    novas = [chave for chave in OPCOES if chave not in {c.lower() for c in config}]
    # sons no jeito antigo ("ai": "ai.mp3") são regravados com o volume, para a pessoa ver onde mudar
    sons_antigos = any(not isinstance(v, dict) or "volume" not in v or "ligado" not in v
                       for c, sons in config.items() if c.lower() == "sons" and isinstance(sons, dict)
                       for v in sons.values())
    if (novas or sons_antigos or sons_movidos or migrou or migrou_osu) and not avisos:
        try:
            salvar_config()
            if migrou:
                eventos.log("O atalho do próximo pedido agora fica em \"atalhos\" no config.json, junto com os outros "
                      "atalhos de teclado que você quiser criar.\n")
            if migrou_osu:
                eventos.log("As opções do osu! agora ficam em \"jogos\" no config.json, e o jogo escolhido em "
                            "\"jogo\" (\"osu\", ou \"nenhum\" para usar com qualquer jogo).\n")
                novas = [c for c in novas if c not in ("jogo", "jogos")]
            if novas:
                eventos.log(f"Opções novas no config.json (com o valor padrão): {', '.join(novas)}\n")
            if sons_antigos:
                eventos.log("Os sons do config.json agora têm \"volume\" (de 0 a 100) e \"ligado\" (true ou false) "
                      "ao lado do arquivo.\n")
            if sons_movidos:
                eventos.log(f"Estes sons saíram de comandos_desativados e ficaram com \"ligado\": false: "
                      f"{', '.join(sons_movidos)}\n")
        except OSError:
            pass


TIPOS = {bool: "true ou false", int: "um número inteiro (sem vírgula)", str: "um texto entre aspas", list: "uma lista entre [ ]",
         dict: "uma lista de \"nome\": \"valor\" entre { }"}


# no fim: os outros módulos usam o config enquanto abrem (config.PASTA)
from leitor import jogos
from leitor.nucleo import atalhos
from leitor.nucleo import chat
from leitor.nucleo import comandos
from leitor.nucleo import efeitos
from leitor.nucleo import eventos
from leitor.nucleo import fala
from leitor.nucleo import personalizados  # noqa: E402
