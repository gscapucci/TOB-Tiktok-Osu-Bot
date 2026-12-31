"""A voz: fila de fala, narrador e os servidores de voz (grátis, pagos e os do PC)."""


from collections import deque
import base64
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import config

# O numpy (usado pelo Piper e pelo Kokoro) reserva uns 220 MB para fazer contas em vários núcleos, que aqui
# não servem para nada: quem gera a voz é o onnxruntime, que tem as threads dele. Vale só se vier antes
# do primeiro import do numpy.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


# ------------------------------------------------

# O que a voz vai falar. Respostas e avisos passam na frente do chat: quem usou um comando
# não pode esperar a fila inteira de mensagens, nem ter a resposta descartada por elas.
fila_avisos = deque()   # textos
fila_chat = deque()     # (usuário em minúsculo, texto)
tem_fala = threading.Condition()
falando = False             # a voz está numa fala (baixando ou tocando)
pular = threading.Event()   # !pular: o narrador larga a fala de agora e vai para a próxima


def tocar_mp3(caminho: str, enquanto=None, volume=100):
    """Toca um mp3 (ou wav) com o player nativo do Windows (MCI) e espera terminar.
    enquanto: chamada sem parar durante o som (o narrador usa para já baixar a próxima fala).
    volume: de 0 a 100, uma parte do VOLUME geral (os sons do chat têm o volume de cada um)."""
    import ctypes
    mci = ctypes.windll.winmm.mciSendStringW
    if mci(f'open "{caminho}" type mpegvideo alias fala', None, 0, None):
        raise OSError(f"não consegui abrir {os.path.basename(caminho)}")
    try:
        mci(f"setaudio fala volume to {round(config.VOLUME * volume / 10)}", None, 0, None)
        if enquanto is None:
            mci("play fala wait", None, 0, None)
            return
        mci("play fala", None, 0, None)
        estado = ctypes.create_unicode_buffer(32)
        while not pular.is_set():
            enquanto()
            if mci("status fala mode", estado, 32, None) or estado.value not in ("playing", "seeking"):
                break
            time.sleep(0.05)
    finally:
        mci("close fala", None, 0, None)


def voz_windows():
    """Prepara a voz Maria do Windows (SAPI), que funciona offline."""
    import comtypes.client
    comtypes.CoInitialize()
    voz = comtypes.client.CreateObject("SAPI.SpVoice")
    for v in voz.GetVoices():
        if "pt-BR" in v.GetDescription() or "Maria" in v.GetDescription():
            voz.Voice = v
            break
    return voz


ESPERA_VOZ_NEURAL = 5   # segundos que cada tentativa de baixar uma fala pode levar (normal: 1 a 2)
ESPERA_VOZ_PAGA = 10    # o mesmo, nos servidores pagos (alguns demoram um pouco mais para gerar)
TENTATIVAS_VOZ_NEURAL = 3  # o serviço falha à toa de vez em quando: tenta isso tudo antes de ir para a do Windows
PAUSA_VOZ_NEURAL = 60   # depois de uma falha, segundos sem tentar a voz neural (cada tentativa pode demorar)


class ErroDeConta(Exception):
    """O servidor pago recusou por causa da conta (chave errada, sem saldo, cota acabou): tentar de novo
    não adianta, a pessoa precisa conferir a chave ou a conta."""


def voz_em_uso() -> tuple:
    """(servidor, voz) que vai ler a próxima fala. A Maria do Windows vale com as vozes da Microsoft."""
    if config.SERVIDOR_VOZ in ("gratis", "azure"):
        return ("windows", "") if config.VOZ == "windows" else (config.SERVIDOR_VOZ, config.VOZ)
    return config.SERVIDOR_VOZ, {"google": config.VOZ_GOOGLE, "elevenlabs": config.VOZ_ELEVENLABS, "openai": config.VOZ_OPENAI,
                          "piper": config.VOZ_PIPER, "kokoro": config.VOZ_KOKORO}[config.SERVIDOR_VOZ]


# ---------------- Vozes que rodam no próprio PC (Piper e Kokoro) ----------------
# As vozes são baixadas na primeira vez que alguém escolhe o servidor (não vão no zip: são grandes).
# Enquanto baixa e carrega, as mensagens saem na voz do Windows.
PASTA_VOZES = os.path.join(config.PASTA, "vozes")
_PIPER_HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR"
_KOKORO_GH = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
TAMANHO_VOZ_LOCAL = {"piper": "uns 60 MB", "kokoro": "uns 120 MB"}
ESPERA_ABRIR_VOZ_LOCAL = 15  # segundos que a fala espera a voz já baixada abrir (normal: 2 a 5)


class ErroVozLocal(Exception):
    """A voz do PC não conseguiu baixar ou carregar: tentar de novo na hora não adianta."""


class VozPreparando(Exception):
    """A voz do PC ainda está baixando ou carregando: esta mensagem sai na voz do Windows."""


class SemAudio(Exception):
    """O texto não tinha nada para falar (só símbolos, por exemplo)."""


def arquivos_voz_local(servidor: str, voz: str) -> dict:
    """Arquivos que a voz precisa, na pasta vozes -> de onde baixar."""
    if servidor == "piper":  # todas as vozes de pt-BR do Piper são CC0 (uso livre)
        nome = f"pt_BR-{voz}-medium.onnx"
        return {nome: f"{_PIPER_HF}/{voz}/medium/{nome}", nome + ".json": f"{_PIPER_HF}/{voz}/medium/{nome}.json"}
    # o Kokoro tem todas as vozes num arquivo só (modelo Apache 2.0)
    return {"kokoro-v1.0.int8.onnx": f"{_KOKORO_GH}/kokoro-v1.0.int8.onnx",
            "voices-v1.0.bin": f"{_KOKORO_GH}/voices-v1.0.bin"}


def baixar_arquivo(url: str, destino: str):
    temporario = destino + ".baixando"
    pedido = urllib.request.Request(url, headers={"User-Agent": "leitor-chat"})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as r, open(temporario, "wb") as f:
            while bloco := r.read(1 << 20):
                f.write(bloco)
        os.replace(temporario, destino)
    except BaseException:
        apagar_arquivo(temporario)
        raise


def dados_espeak_sem_acento(nome: str, origem: str) -> str:
    """O eSpeak (que as duas usam para saber como se pronuncia cada palavra) não abre a pasta de dados
    se o caminho tiver acento, e muita gente tem acento no nome do usuário do Windows (C:\\Users\\Usuário).
    Dentro do .exe ele também não abre a pasta onde o .exe se desempacota (testado), e quando não abre
    ele FECHA O PROGRAMA. Por isso os dados são sempre copiados, uma vez, para uma pasta só com letras
    simples, e conferidos antes de usar."""
    marca = f"{nome}-{os.path.getsize(os.path.join(origem, 'phontab'))}"  # muda quando a biblioteca muda
    for base in (PASTA_VOZES, os.path.join(os.environ.get("ProgramData", ""), "LeitorChat"),
                 os.path.join(os.environ.get("PUBLIC", r"C:\Users\Public"), "LeitorChat")):
        if not base.isascii() or "~" in base or not os.path.isabs(base):
            continue
        destino = os.path.join(base, "espeak", marca)
        if os.path.exists(os.path.join(destino, "phontab")):
            return destino
        try:
            import shutil
            shutil.copytree(origem, destino + ".copiando", dirs_exist_ok=True)
            os.replace(destino + ".copiando", destino)
            return destino
        except OSError:
            continue
    raise ErroVozLocal("não achei uma pasta sem acento para os dados de pronúncia (eSpeak)")


def carregar_voz_local(servidor: str, voz: str):
    """Abre o modelo já baixado. Demora uns segundos, por isso é feito uma vez só."""
    if servidor == "piper":
        from piper import PiperVoice
        from piper.voice import ESPEAK_DATA_DIR
        return PiperVoice.load(os.path.join(PASTA_VOZES, f"pt_BR-{voz}-medium.onnx"),
                               espeak_data_dir=dados_espeak_sem_acento("piper", str(ESPEAK_DATA_DIR)))
    import espeakng_loader
    from kokoro_onnx import EspeakConfig, Kokoro
    return Kokoro(os.path.join(PASTA_VOZES, "kokoro-v1.0.int8.onnx"), os.path.join(PASTA_VOZES, "voices-v1.0.bin"),
                  espeak_config=EspeakConfig(
                      lib_path=espeakng_loader.get_library_path(),
                      data_path=dados_espeak_sem_acento("kokoro", espeakng_loader.get_data_path())))


trava_voz_local = threading.Lock()
vozes_locais = {}      # (servidor, voz) -> (modelo carregado, trava para gerar uma fala de cada vez)
preparando_local = set()
erros_voz_local = {}   # (servidor, voz) -> o que deu errado ao preparar


def chave_voz_local(servidor: str, voz: str) -> tuple:
    return servidor, voz if servidor == "piper" else ""  # o Kokoro carrega todas as vozes juntas


def preparar_voz_local(servidor: str, voz: str):
    """Thread: baixa o que falta e carrega a voz."""
    chave = chave_voz_local(servidor, voz)
    nome = config.SERVIDORES_VOZ[servidor]
    try:
        arquivos = arquivos_voz_local(servidor, voz)
        faltando = {a: u for a, u in arquivos.items() if not os.path.exists(os.path.join(PASTA_VOZES, a))}
        if faltando:
            eventos.log(f"[baixando a voz {voz} do {nome} ({TAMANHO_VOZ_LOCAL[servidor]}), só na primeira vez...]")
            os.makedirs(PASTA_VOZES, exist_ok=True)
            for arquivo, url in faltando.items():
                baixar_arquivo(url, os.path.join(PASTA_VOZES, arquivo))
        if chave != chave_voz_local(*voz_em_uso()):
            return  # trocou de voz enquanto baixava: não precisa abrir
        modelo = carregar_voz_local(servidor, voz)
        with trava_voz_local:
            if chave != chave_voz_local(*voz_em_uso()):
                return  # trocou de voz enquanto abria: não fica na memória
            vozes_locais[chave] = (modelo, threading.Lock())
        eventos.log(f"[voz do {nome} pronta]")
    except ImportError as e:
        with trava_voz_local:
            erros_voz_local[chave] = f"o {nome} não está instalado ({e}). Rode o instalar.bat."
    except Exception as e:
        with trava_voz_local:
            erros_voz_local[chave] = f"não consegui preparar a voz do {nome} ({type(e).__name__}: {e})"
    finally:
        with trava_voz_local:
            preparando_local.discard(chave)


def voz_local(servidor: str, voz: str) -> tuple:
    """A voz já carregada. Se ainda não está, começa a preparar e avisa com VozPreparando."""
    chave = chave_voz_local(servidor, voz)
    with trava_voz_local:
        if chave in vozes_locais:
            return vozes_locais[chave]
        if chave in erros_voz_local:
            raise ErroVozLocal(erros_voz_local.pop(chave))  # a próxima tentativa prepara de novo
        if chave not in preparando_local:
            preparando_local.add(chave)
            threading.Thread(target=preparar_voz_local, args=(servidor, voz), daemon=True,
                             name="preparar voz").start()
    raise VozPreparando()


def soltar_vozes_locais():
    """Tira da memória as vozes do PC que não estão mais em uso (cada uma ocupa mais de 100 MB).
    Se uma delas ainda estiver gerando uma fala, ela termina antes de sair."""
    with trava_voz_local:
        em_uso = chave_voz_local(*voz_em_uso())
        for chave in [c for c in vozes_locais if c != em_uso]:
            del vozes_locais[chave]


def adiantar_voz_local():
    """Com o Piper ou o Kokoro escolhido, já começa a baixar e abrir a voz, sem esperar a primeira mensagem.
    A voz do PC que estava antes sai da memória."""
    soltar_vozes_locais()
    servidor, voz = voz_em_uso()
    if servidor in config.VOZES_LOCAIS:
        try:
            voz_local(servidor, voz)
        except (VozPreparando, ErroVozLocal):
            pass


def gerar_voz_local(servidor: str, voz: str, texto: str, velocidade: int, caminho: str):
    """Gera a fala no próprio PC e grava um .wav."""
    import wave
    modelo, trava = voz_local(servidor, voz)
    fator = max(0.5, min(2.0, 1 + velocidade / 10))
    with trava:  # o eSpeak não aguenta duas falas ao mesmo tempo, e num PC fraco não ganharia nada
        if servidor == "piper":
            from piper import SynthesisConfig
            with wave.open(caminho, "wb") as w:
                modelo.synthesize_wav(texto, w, syn_config=SynthesisConfig(length_scale=1 / fator))
            with wave.open(caminho) as w:
                if not w.getnframes():
                    raise SemAudio()
            return
        import numpy
        amostras, taxa = modelo.create(texto, voice=voz, speed=fator, lang="pt-br")
    if not len(amostras):
        raise SemAudio()
    with wave.open(caminho, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes((numpy.clip(amostras, -1, 1) * 32767).astype("<i2").tobytes())


def pedir_voz_paga(servidor: str, voz: str, texto: str, velocidade: int) -> bytes:
    """Gera a fala num servidor pago, com a chave da pessoa. Devolve o mp3."""
    from xml.sax.saxutils import escape, quoteattr
    fator = 1 + velocidade / 10  # velocidade -10 a 10 -> 0 a 2 vezes a normal
    chave = {"azure": config.CHAVE_AZURE, "google": config.CHAVE_GOOGLE, "elevenlabs": config.CHAVE_ELEVENLABS,
             "openai": config.CHAVE_OPENAI}[servidor]
    nome, do = config.SERVIDORES_VOZ[servidor], config.DO_SERVIDOR[servidor]
    if not chave:
        raise ErroDeConta(f"falta a chave {do} (em Configurações > Voz)")
    if not voz:
        raise ErroDeConta(f"falta escolher a voz {do}")
    if servidor == "azure":
        idioma = "-".join(voz.split("-")[:2])
        url = f"https://{config.REGIAO_AZURE or 'brazilsouth'}.tts.speech.microsoft.com/cognitiveservices/v1"
        corpo = (f"<speak version='1.0' xml:lang={quoteattr(idioma)}><voice name={quoteattr(voz)}>"
                 f"<prosody rate='{velocidade * 10:+d}%'>{escape(texto)}</prosody></voice></speak>").encode("utf-8")
        cabecalhos = {"Ocp-Apim-Subscription-Key": chave, "Content-Type": "application/ssml+xml",
                      "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3", "User-Agent": "leitor-chat"}
    elif servidor == "google":
        url = "https://texttospeech.googleapis.com/v1/text:synthesize?key=" + urllib.parse.quote(chave)
        corpo = json.dumps({"input": {"text": texto},
                            "voice": {"languageCode": "-".join(voz.split("-")[:2]), "name": voz},
                            "audioConfig": {"audioEncoding": "MP3", "speakingRate": max(0.25, min(4.0, fator))}})
        cabecalhos = {"Content-Type": "application/json"}
    elif servidor == "elevenlabs":
        url = (f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voz, safe='')}"
               "?output_format=mp3_44100_128")
        corpo = json.dumps({"text": texto, "model_id": "eleven_flash_v2_5", "language_code": "pt",
                            "voice_settings": {"speed": max(0.7, min(1.2, 1 + velocidade * 0.03))}})
        cabecalhos = {"xi-api-key": chave, "Content-Type": "application/json", "Accept": "audio/mpeg"}
    else:  # openai
        url = "https://api.openai.com/v1/audio/speech"
        corpo = json.dumps({"model": "tts-1", "input": texto, "voice": voz, "response_format": "mp3",
                            "speed": max(0.25, min(4.0, fator))})
        cabecalhos = {"Authorization": "Bearer " + chave, "Content-Type": "application/json"}
    if isinstance(corpo, str):
        corpo = corpo.encode("utf-8")
    pedido = urllib.request.Request(url, data=corpo, headers=cabecalhos, method="POST")
    try:
        with urllib.request.urlopen(pedido, timeout=ESPERA_VOZ_PAGA) as r:
            dados = r.read()
    except urllib.error.HTTPError as e:
        try:
            detalhe = " ".join(e.read(500).decode("utf-8", "replace").split())
        except Exception:
            detalhe = ""
        if e.code in (401, 402, 403, 429) or (e.code == 400 and servidor == "google" and "API key" in detalhe):
            motivo = {401: "chave errada", 402: "sem saldo", 403: "chave sem permissão ou região errada",
                      429: "limite ou cota da conta acabou"}.get(e.code, "chave errada")
            raise ErroDeConta(f"{nome} recusou ({motivo}). {detalhe[:200]}") from None
        if 400 <= e.code < 500:  # pedido recusado: quase sempre a voz escolhida não existe
            raise ErroDeConta(f"{nome} recusou o pedido (confira o nome da voz \"{voz}\"). {detalhe[:200]}") from None
        raise  # erro do servidor (500...): passa, tenta de novo
    if servidor == "google":
        dados = base64.b64decode(json.loads(dados)["audioContent"])
    if not dados:
        raise OSError(f"{nome} não mandou áudio")
    return dados


def apagar_arquivo(caminho: str):
    try:
        os.remove(caminho)
    except OSError:
        pass


def narrador():
    """Thread que fala as mensagens da fila, uma de cada vez.
    Enquanto uma fala toca, a próxima da fila já vai sendo baixada, para não ter espera entre elas.
    VOZ, VELOCIDADE e VOLUME são lidos a cada fala, para valer o que mudar durante a live.
    Se a voz neural falhar, a mensagem sai na voz do Windows, e a neural é tentada de novo depois."""
    import asyncio
    import glob
    import itertools
    import tempfile
    from concurrent.futures import ThreadPoolExecutor, wait
    import edge_tts
    from edge_tts.exceptions import NoAudioReceived

    pasta = tempfile.gettempdir()
    for velho in glob.glob(os.path.join(pasta, "tiktok_fala*")):  # sobras de quando o programa fechou falando
        apagar_arquivo(velho)
    numeros = itertools.count()
    baixador = ThreadPoolExecutor(max_workers=2, thread_name_prefix="voz")
    preparadas = {}  # (texto, voz, velocidade) -> a fala sendo baixada (ou já baixada) antes da vez dela
    sapi = None  # só criada se a voz do Windows for usada
    tentar_neural_em = 0.0  # até esta hora a voz neural falhou há pouco: usa a do Windows direto
    em_reserva = False      # já avisou que está na voz do Windows
    avisou_baixando = set()  # vozes do PC que já avisou que estão sendo baixadas

    def falar_windows(frase: str):
        nonlocal sapi
        if pular.is_set():
            return
        if sapi is None:
            sapi = voz_windows()
        sapi.Rate = config.VELOCIDADE
        sapi.Volume = config.VOLUME
        sapi.Speak(frase, 1)  # 1 = não espera terminar, para o !pular poder cortar
        while not sapi.WaitUntilDone(50):
            if pular.is_set():
                sapi.Speak("", 3)  # 2 = joga fora o que estava falando
                return

    def baixar(texto: str, servidor: str, voz: str, velocidade: int) -> str:
        """O serviço grátis da Microsoft falha à toa em cerca de 1 a cada 10 pedidos (conexão recusada,
        resposta vazia, pedido que trava), e na hora seguinte funciona. Por isso tenta algumas vezes antes
        de desistir. Nos pagos também, menos quando o problema é a conta (aí tentar de novo não adianta).
        As do PC (Piper e Kokoro) não dependem de rede, então não adianta tentar de novo."""
        if servidor in config.VOZES_LOCAIS:
            caminho = os.path.join(pasta, f"tiktok_fala_{next(numeros)}.wav")
            try:
                gerar_voz_local(servidor, voz, texto, velocidade, caminho)
            except BaseException:
                apagar_arquivo(caminho)
                raise
            return caminho
        caminho = os.path.join(pasta, f"tiktok_fala_{next(numeros)}.mp3")
        for tentativa in range(1, TENTATIVAS_VOZ_NEURAL + 1):
            try:
                if servidor == "gratis":
                    asyncio.run(asyncio.wait_for(
                        edge_tts.Communicate(texto, voz, rate=f"{velocidade * 10:+d}%").save(caminho),
                        ESPERA_VOZ_NEURAL))
                else:
                    with open(caminho, "wb") as f:
                        f.write(pedir_voz_paga(servidor, voz, texto, velocidade))
                return caminho
            except BaseException as e:
                apagar_arquivo(caminho)
                sem_letras = isinstance(e, NoAudioReceived) and not any(c.isalnum() for c in texto)
                if tentativa == TENTATIVAS_VOZ_NEURAL or sem_letras or isinstance(e, ErroDeConta) \
                        or not isinstance(e, Exception):
                    raise
                time.sleep(0.3)

    def chave(texto: str) -> tuple:
        return (texto, *voz_em_uso(), config.VELOCIDADE)

    def conta_atual() -> tuple:
        """Muda quando a pessoa troca o servidor, a voz, a chave ou a região: aí vale tentar de novo na hora."""
        return voz_em_uso(), config.CHAVE_AZURE, config.REGIAO_AZURE, config.CHAVE_GOOGLE, config.CHAVE_ELEVENLABS, config.CHAVE_OPENAI

    def usar_windows() -> bool:
        nonlocal tentar_neural_em, ultima_conta
        if conta_atual() != ultima_conta:
            ultima_conta = conta_atual()
            tentar_neural_em = 0.0
        return voz_em_uso()[0] == "windows" or time.time() < tentar_neural_em

    ultima_conta = conta_atual()

    def descartar(fala):
        """Fala baixada antes da hora que não vai mais ser usada (a voz mudou, ou o !limpar apagou a fila)."""
        if not fala.cancel():
            fala.add_done_callback(lambda f: f.exception() is None and apagar_arquivo(f.result()))

    def preparar_proxima():
        """Chamada enquanto uma fala toca: já baixa a próxima da fila. Uma resposta que chega no meio
        passa na frente, e é ela que passa a ser baixada."""
        if usar_windows():
            return
        with tem_fala:
            proxima = fila_avisos[0] if fila_avisos else fila_chat[0][1] if fila_chat else None
        if not isinstance(proxima, str) or chave(proxima) in preparadas:
            return
        while len(preparadas) >= 3:  # guarda poucas: a fila muda o tempo todo
            descartar(preparadas.pop(next(iter(preparadas))))
        preparadas[chave(proxima)] = baixador.submit(baixar, *chave(proxima))

    while True:
        texto = proxima_fala()
        try:
            if isinstance(texto, tuple):  # ("som", arquivo, volume): um !ai, por exemplo
                tocar_mp3(texto[1], preparar_proxima, texto[2])
                continue
            if usar_windows():
                falar_windows(texto)
                continue
            servidor = config.DO_SERVIDOR[voz_em_uso()[0]]
            fala = preparadas.pop(chave(texto), None) or baixador.submit(baixar, *chave(texto))
            while not wait([fala], timeout=0.05).done:
                if pular.is_set():
                    break
            if pular.is_set():
                descartar(fala)
                continue
            try:
                caminho = fala.result()
            except VozPreparando:
                # a voz do PC ainda está baixando ou abrindo. Só abrindo leva uns segundos: espera.
                # Baixando pode levar minutos: esta sai na do Windows, a próxima tenta de novo.
                atual = chave_voz_local(*voz_em_uso())
                baixando = any(not os.path.exists(os.path.join(PASTA_VOZES, a))
                               for a in arquivos_voz_local(*voz_em_uso()))
                caminho = None
                if not baixando:
                    limite = time.time() + ESPERA_ABRIR_VOZ_LOCAL
                    while caminho is None and time.time() < limite and not pular.is_set():
                        time.sleep(0.2)
                        try:
                            caminho = baixar(*chave(texto))
                        except VozPreparando:
                            pass
                        except Exception as erro:  # não abriu: esta sai na do Windows
                            eventos.log(f"*** A voz {servidor} não funcionou: {erro}")
                            break
                if caminho is None:
                    if baixando and atual not in avisou_baixando:
                        avisou_baixando.add(atual)
                        falar_windows(f"Estou baixando a voz {servidor}. Enquanto isso, vou usar a voz do Windows.")
                    falar_windows(texto)
                    continue
            except (NoAudioReceived, SemAudio):
                # mesmo depois das tentativas o serviço não mandou áudio: ou o texto só tem símbolos,
                # ou o serviço não quis ler este texto. O resto do chat segue na voz de sempre.
                if any(c.isalnum() for c in texto):
                    eventos.log(f"[a voz {servidor} não leu, indo na do Windows: {texto}]")
                    falar_windows(texto)
                else:
                    eventos.log(f"[nada para falar em: {texto}]")
                continue
            except Exception as e:
                # sem internet ou serviço fora do ar: a mensagem não se perde, sai na voz do Windows
                tentar_neural_em = time.time() + PAUSA_VOZ_NEURAL
                for f in preparadas.values():  # as já baixadas vão sair na voz do Windows
                    descartar(f)
                preparadas.clear()
                if not em_reserva:
                    em_reserva = True
                    if isinstance(e, ErroVozLocal):
                        eventos.log(f"*** A voz {servidor} não funcionou: {e}\n*** Usando a voz do Windows e "
                              f"tentando de novo a cada {PAUSA_VOZ_NEURAL} segundos.")
                        falar_windows(f"A voz {servidor} não funcionou. Vou usar a voz do Windows.")
                    elif isinstance(e, ErroDeConta):
                        eventos.log(f"*** A voz {servidor} não funcionou: {e}\n*** Usando a voz do Windows e "
                              f"tentando de novo a cada {PAUSA_VOZ_NEURAL} segundos (ou assim que mudar a chave).")
                        falar_windows(f"A voz {servidor} não funcionou. Confira a chave nas configurações. "
                                      "Vou usar a voz do Windows.")
                    else:
                        eventos.log(f"*** A voz {servidor} falhou ({type(e).__name__}: {e}). Usando a voz do "
                              f"Windows e tentando de novo a cada {PAUSA_VOZ_NEURAL} segundos.")
                        falar_windows("A voz da internet falhou. Vou usar a voz do Windows.")
                falar_windows(texto)
                continue
            if em_reserva:
                em_reserva = False
                eventos.log(f"[a voz {servidor} voltou]")
            try:
                tocar_mp3(caminho, preparar_proxima)
            finally:
                apagar_arquivo(caminho)
        except Exception as e:
            eventos.log(f"[erro na voz: {e}]")


def falar(texto):
    """Resposta ou aviso: passa na frente do chat. Com respostas demais, descarta as mais antigas."""
    with tem_fala:
        while len(fila_avisos) >= config.FILA_MAXIMA:
            fila_avisos.popleft()
        fila_avisos.append(texto)
        tem_fala.notify()


def tocar_som(som: dict):
    """Som de um comando (!ai), {"caminho", "volume"}: entra na fila como as respostas, para não tocar por cima da voz."""
    falar(("som", som["caminho"], som["volume"]))


def falar_chat(uid: str, texto: str):
    """Mensagem do chat; se o chat estiver muito rápido, descarta as mais antigas."""
    with tem_fala:
        while len(fila_chat) >= config.FILA_MAXIMA:
            fila_chat.popleft()
        fila_chat.append((uid, texto))
        tem_fala.notify()


def proxima_fala():
    """Espera ter algo para falar e devolve: primeiro as respostas e os avisos, depois o chat.
    Um som vem como ("som", arquivo, volume); o resto é o texto."""
    global falando
    with tem_fala:
        falando = False
        while not fila_avisos and not fila_chat:
            tem_fala.wait()
        falando = True
        pular.clear()  # o !pular vale só para a fala que estava tocando
        return fila_avisos.popleft() if fila_avisos else fila_chat.popleft()[1]


def pular_fala() -> bool:
    """!pular: corta a fala (ou o som) de agora; a fila continua. False se a voz não estava falando nada."""
    with tem_fala:
        if falando:
            pular.set()
        return falando


def limpar_fila():
    with tem_fala:
        fila_avisos.clear()
        fila_chat.clear()


def esquecer_silenciados():
    """Tira da fila o que os silenciados já tinham mandado, senão a voz continuaria lendo por um tempo."""
    silenciados = chat.lista_silenciados()
    with tem_fala:
        restantes = [m for m in fila_chat if m[0] not in silenciados]
        fila_chat.clear()
        fila_chat.extend(restantes)


# ---------------- Comandos do chat ----------------
pausado = False         # !mudo / !voltar


def mudar_mudo(pausar: bool):
    """!mudo (pausar=True) e !voltar, também pelos botões do app."""
    global pausado
    pausado = pausar
    if pausar:
        limpar_fila()
    eventos.emitir("estado", "mudo", pausar)
