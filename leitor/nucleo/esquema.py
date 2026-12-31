"""Como cada opção do config.json aparece no app: seção, rótulo, explicação e o tipo de campo.

O tipo do campo vem do valor padrão em config.py (bool = caixinha, int = número, list = uma por linha,
str = texto). Sons, presentes, metas de curtidas, atalhos, comandos desligados e as opções do jogo têm
telas próprias (as do jogo vêm do módulo dele, em jogos\\).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Campo:
    chave: str                 # nome no config.json
    secao: str
    rotulo: str
    explicacao: str = ""
    escolhas: tuple = ()       # ((valor, rótulo), ...) para uma lista de escolha
    secreta: bool = False      # chave de servidor: o app nunca mostra a salva, só deixa trocar
    mostrar_se: tuple = ()     # (opção, (valores...)): só aparece quando a opção tem um desses valores


VOZES_MICROSOFT = (
    ("pt-BR-FranciscaNeural", "Francisca (feminina)"),
    ("pt-BR-ThalitaMultilingualNeural", "Thalita (feminina)"),
    ("pt-BR-AntonioNeural", "Antonio (masculina)"),
    ("pt-PT-RaquelNeural", "Raquel (Portugal, feminina)"),
    ("pt-PT-DuarteNeural", "Duarte (Portugal, masculina)"),
    ("windows", "Maria (do Windows, funciona sem internet)"),
    ("en-US-AvaMultilingualNeural", "Ava (EUA, feminina, com sotaque)"),
    ("en-US-EmmaMultilingualNeural", "Emma (EUA, feminina, com sotaque)"),
    ("en-US-BrianMultilingualNeural", "Brian (EUA, masculina, com sotaque)"),
    ("en-AU-WilliamMultilingualNeural", "William (Austrália, masculina, com sotaque)"),
    ("fr-FR-VivienneMultilingualNeural", "Vivienne (França, feminina, com sotaque)"),
    ("fr-FR-RemyMultilingualNeural", "Remy (França, masculina, com sotaque)"),
    ("de-DE-SeraphinaMultilingualNeural", "Seraphina (Alemanha, feminina, com sotaque)"),
    ("de-DE-FlorianMultilingualNeural", "Florian (Alemanha, masculina, com sotaque)"),
    ("it-IT-GiuseppeMultilingualNeural", "Giuseppe (Itália, masculina, com sotaque)"),
    ("ko-KR-HyunsuMultilingualNeural", "Hyunsu (Coreia, masculina, com sotaque)"),
)
VOZES_OPENAI = (("nova", "Nova (feminina)"), ("shimmer", "Shimmer (feminina)"), ("coral", "Coral (feminina)"),
                ("sage", "Sage (feminina)"), ("alloy", "Alloy (neutra)"), ("fable", "Fable (neutra)"),
                ("echo", "Echo (masculina)"), ("onyx", "Onyx (masculina)"), ("ash", "Ash (masculina)"))
SERVIDORES = (("gratis", "Microsoft grátis (não precisa de nada)"), ("piper", "Piper (no seu PC, leve)"),
              ("kokoro", "Kokoro (no seu PC, mais natural, precisa de um PC bom)"), ("azure", "Microsoft Azure (sua chave)"),
              ("google", "Google Cloud (sua chave)"), ("elevenlabs", "ElevenLabs (sua chave)"),
              ("openai", "OpenAI (sua chave)"))

LIVE, VOZ, LEITURA, MODERACAO, PEDIDOS = "Live", "Voz", "Leitura do chat", "Comandos e moderação", "Pedidos"

CAMPOS = (
    Campo("tiktok_usuario", LIVE, "Seu usuário do TikTok",
          "Sem o @. Deixe vazio se você não faz live no TikTok."),
    Campo("twitch_canal", LIVE, "Seu canal da Twitch",
          "O que vem depois de twitch.tv/ (pode colar o link)."),
    Campo("youtube_canal", LIVE, "Seu canal do YouTube",
          "O @ do seu canal (pode colar o link do canal, não o de um vídeo). Não precisa de senha nem de chave. Com "
          "mais de uma live preenchida, o programa lê todas juntas; deixe vazio o que você não usa."),

    Campo("servidor_voz", VOZ, "Servidor da voz",
          "Quem gera a voz. O grátis não precisa de nada, mas falha de vez em quando. Nos pagos você usa a sua conta "
          "e a sua chave, e a cobrança é com você (todos têm uma cota grátis por mês). Se o servidor falhar, a "
          "mensagem sai na voz do Windows.", escolhas=SERVIDORES),
    Campo("voz", VOZ, "Voz", "Quem lê o chat. No chat: !voz antonio.", escolhas=VOZES_MICROSOFT,
          mostrar_se=("servidor_voz", ("gratis", "azure"))),
    Campo("voz_piper", VOZ, "Voz do Piper",
          "Roda no seu PC, então nunca dá erro de rede. Soa um pouco mais robótica que as da internet. Na primeira vez "
          "a voz é baixada (uns 60 MB), e enquanto isso sai a voz do Windows. No chat: !voz cadu.",
          escolhas=(("faber", "Faber (masculina)"), ("cadu", "Cadu (masculina)"), ("jeff", "Jeff (masculina)")),
          mostrar_se=("servidor_voz", ("piper",))),
    Campo("voz_kokoro", VOZ, "Voz do Kokoro",
          "Roda no seu PC e soa quase tão natural quanto as da internet, mas usa bastante o processador: em PC fraco, "
          "ou com o jogo pesado aberto, a voz pode atrasar. Na primeira vez as vozes são baixadas (uns 120 MB). "
          "No chat: !voz alex.",
          escolhas=(("pf_dora", "Dora (feminina)"), ("pm_alex", "Alex (masculina)"), ("pm_santa", "Santa (masculina)")),
          mostrar_se=("servidor_voz", ("kokoro",))),
    Campo("chave_azure", VOZ, "Chave da Azure",
          "No portal.azure.com, crie um recurso de Fala (Speech) e copie a \"Chave 1\" em Chaves e Ponto de "
          "Extremidade.", secreta=True, mostrar_se=("servidor_voz", ("azure",))),
    Campo("regiao_azure", VOZ, "Região da Azure", "A que aparece junto da chave, ex.: brazilsouth, eastus.",
          mostrar_se=("servidor_voz", ("azure",))),
    Campo("chave_google", VOZ, "Chave do Google Cloud",
          "No console.cloud.google.com, ative a \"Cloud Text-to-Speech API\" e crie uma chave de API em APIs e "
          "serviços > Credenciais.", secreta=True, mostrar_se=("servidor_voz", ("google",))),
    Campo("voz_google", VOZ, "Voz do Google",
          "O nome da voz, como na lista do Google (cloud.google.com/text-to-speech/docs/voices).",
          mostrar_se=("servidor_voz", ("google",))),
    Campo("chave_elevenlabs", VOZ, "Chave da ElevenLabs", "No elevenlabs.io, em Developers > API Keys.",
          secreta=True, mostrar_se=("servidor_voz", ("elevenlabs",))),
    Campo("voz_elevenlabs", VOZ, "Voice ID da ElevenLabs",
          "Na biblioteca de vozes do site, abra a voz e copie o \"Voice ID\". Vale qualquer voz da sua conta, "
          "inclusive uma clonada.", mostrar_se=("servidor_voz", ("elevenlabs",))),
    Campo("chave_openai", VOZ, "Chave da OpenAI", "No platform.openai.com, em API keys. A conta precisa ter crédito.",
          secreta=True, mostrar_se=("servidor_voz", ("openai",))),
    Campo("voz_openai", VOZ, "Voz da OpenAI", escolhas=VOZES_OPENAI, mostrar_se=("servidor_voz", ("openai",))),
    Campo("velocidade", VOZ, "Velocidade", "De -10 (bem lenta) a 10 (bem rápida). No chat: !velocidade 5."),
    Campo("volume", VOZ, "Volume", "De 0 a 100. No chat: !volume 70; !vol +10 e !vol -10 sobem e descem."),

    Campo("ler_nome", LEITURA, "Falar o nome antes da mensagem",
          "Ligado: \"Fulano disse: mensagem\". Desligado: só a mensagem. No chat: !nomes."),
    Campo("ler_plataforma", LEITURA, "Falar de onde veio a mensagem",
          "Para quem faz live em mais de um lugar ao mesmo tempo: \"Fulano, na Twitch, disse: mensagem\". "
          "No chat: !plataforma."),
    Campo("tamanho_maximo", LEITURA, "Tamanho máximo da mensagem",
          "Quantas letras de cada mensagem são lidas; o resto é cortado. No chat: !tamanho 150."),
    Campo("fila_maxima", LEITURA, "Tamanho da fila de fala",
          "Quantas mensagens podem esperar a voz. Se o chat passar disso, as mais antigas são puladas para a voz "
          "não ficar atrasada. No chat: !fila 10."),
    Campo("palavras_bloqueadas", LEITURA, "Palavras bloqueadas",
          "Uma por linha. Mensagens com elas não são lidas em voz alta, e pedidos com elas são recusados. "
          "No chat: !bloquear palavra."),
    Campo("usuarios_silenciados", LEITURA, "Pessoas silenciadas",
          "Usuários, sem @, um por linha (os da Twitch e do YouTube com a plataforma na frente, como twitch:fulano ou youtube:fulano). A voz não lê "
          "essas pessoas e os comandos delas são ignorados. Não vale para você e os mods. No chat: !silenciar nome."),

    Campo("prefixo", MODERACAO, "Prefixo", "O símbolo que marca um comando no começo da mensagem (o \"!\" de !pedir)."),
    Campo("moderadores", MODERACAO, "Moderadores",
          "Usuários, sem @, um por linha (os da Twitch e do YouTube como twitch:fulano e youtube:fulano). Podem usar os comandos de moderação "
          "e não têm a espera entre comandos. No chat (só você): !mod usuario."),
    Campo("espera_comando", MODERACAO, "Espera entre comandos (segundos)",
          "Anti-spam: quanto cada pessoa espera entre um comando e outro. Comandos a mais são ignorados. "
          "Não vale para você e os mods. No chat: !espera 10."),
    Campo("espera_som", MODERACAO, "Espera entre sons (segundos)",
          "Depois de um som, o chat espera isso para tocar outro. Não vale para você e os mods. No chat: !esperasom 5."),

    Campo("texto_fila", PEDIDOS, "Texto da Janela da fila",
          "O que aparece em destaque na janelinha, para o chat saber como pedir. Vazio = o texto do jogo escolhido "
          "(no osu!: Peça com !pedir <id/link/nome>). Com os pedidos fechados, ele some."),
    Campo("pedidos_maximos", PEDIDOS, "Tamanho máximo da fila",
          "Com a fila cheia, novos pedidos são recusados. No chat: !limitepedidos 20."),
    Campo("pedidos_por_pessoa", PEDIDOS, "Pedidos por pessoa",
          "Quantos pedidos cada pessoa pode ter na fila ao mesmo tempo. 0 = sem limite. Não vale para você e os mods. "
          "No chat: !porpessoa 2."),
    Campo("fila_pedidos", PEDIDOS, "Usar fila de pedidos",
          "Só nos jogos que recebem pedidos (osu!). Desligado: cada pedido vai direto para o jogo e a voz não "
          "anuncia. No chat: !filapedidos.", mostrar_se=("jogo", ("osu",))),
    Campo("pedir_com_presente", PEDIDOS, "Pedir só com presente",
          "Cada presente que a pessoa manda vale um pedido (numa sequência, cada presente conta). Se o pedido sair da "
          "fila sem ser atendido, a pessoa pode pedir de novo. O que cada um ainda pode pedir fica guardado, mesmo "
          "fechando o programa. Não vale para você e os mods. No chat: !pedidopresente."),
    Campo("presente_geral_lives", PEDIDOS, "Lives até ir para o geral",
          "Com o pedir só com presente: quem passa esse número de lives sem pedir tem os pedidos mandados para o "
          "geral, e qualquer um usa com o !pedir. A live em que o presente chegou não conta. 0 = nunca vão."),
)

POR_CHAVE = {c.chave: c for c in CAMPOS}
# opções que não estão no esquema porque têm tela própria
TELAS_PROPRIAS = ("jogo", "jogos", "sons", "meus_comandos", "presentes", "metas_curtidas", "atalhos", "comandos_desativados")
