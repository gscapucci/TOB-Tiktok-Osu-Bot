"""Sons do chat, presentes e metas de curtidas."""


from collections import deque
import os
import re
import time

from leitor import jogos
from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import comandos
from leitor.nucleo import config
from leitor.nucleo import fala
from leitor.nucleo import pedidos
from leitor.nucleo import personalizados


# ---------------- Sons: comandos que tocam um áudio (SONS no config.json) ----------------
EXTENSOES_SOM = (".mp3", ".wav")
TAMANHO_MAXIMO_SOM = 5 * 1024 * 1024  # arquivo que o app aceita (5 MB já é um áudio bem longo)
ultimo_som = 0.0  # horário do último som que o chat tocou (para o ESPERA_SOM)


def nome_de_som(texto: str) -> str:
    """'Ai Que Susto' -> 'aiquesusto': o nome vira comando, então fica minúsculo, sem espaços nem símbolos."""
    return re.sub(r"\W", "", texto.lower())


def nome_reservado(nome: str) -> bool:
    """Nome de um comando do programa: o comando ganha do som."""
    return nome in comandos.reservados()


def conferir_sons(sons: dict) -> tuple:
    """Arruma os nomes dos comandos de som ("!Ai" -> "ai") e tira os que não dão. Cada som pode vir como
    "arquivo" ou {"arquivo": "...", "volume": 0 a 100, "ligado": true/false}.
    Devolve (sons arrumados no segundo jeito, avisos)."""
    limpos, avisos = {}, []
    for comando, valor in sons.items():
        nome = nome_de_som(comando.lstrip(config.PREFIXO))
        arquivo, volume, ligado = valor, 100, True
        if isinstance(valor, dict):
            arquivo, volume, ligado = valor.get("arquivo", ""), valor.get("volume", 100), valor.get("ligado", True)
            if not isinstance(ligado, bool):
                avisos.append(f"o \"ligado\" do som \"{comando}\" deveria ser true ou false. Deixei ligado.")
                ligado = True
            if not isinstance(volume, (int, float)) or isinstance(volume, bool):
                avisos.append(f"o volume do som \"{comando}\" deveria ser um número de 0 a 100. Usei 100.")
                volume = 100
            elif not 0 <= volume <= 100:
                avisos.append(f"o volume do som \"{comando}\" vai de 0 a 100. Usei {max(0, min(100, round(volume)))}.")
            volume = max(0, min(100, round(volume)))
        if not isinstance(arquivo, str):
            avisos.append(f"o som \"{comando}\" deveria ser \"arquivo\" ou "
                          f"{{\"arquivo\": \"...\", \"volume\": 100, \"ligado\": true}}. Ignorei.")
        elif not nome or not arquivo.strip():
            avisos.append(f"o som \"{comando}\" precisa de um nome (letras ou números) e de um arquivo. Ignorei.")
        elif nome_reservado(nome):
            avisos.append(f"\"{comando}\" já é um comando do programa: dê outro nome para esse som. Ignorei.")
        elif nome in limpos:
            avisos.append(f"o som \"{comando}\" aparece duas vezes. Usei o primeiro.")
        else:
            limpos[nome] = {"arquivo": arquivo.strip(), "volume": volume, "ligado": ligado}
    return limpos, avisos


def caminho_do_som(arquivo: str) -> str:
    """Só o nome do arquivo = está na pasta sons; senão, o caminho completo que a pessoa escreveu."""
    return arquivo if os.path.isabs(arquivo) else os.path.join(config.PASTA_SONS, arquivo)


def sons_configurados() -> tuple:
    """Devolve ({comando: {"caminho", "volume"}}, [avisos dos sons cujo arquivo não existe]).
    O arquivo é conferido a cada vez: se a pessoa colocar o arquivo durante a live, já vale."""
    sons, faltando = {}, []
    for nome, som in config.SONS.items():
        caminho = caminho_do_som(som["arquivo"])
        if os.path.isfile(caminho):
            sons[nome] = {"caminho": caminho, "volume": som["volume"]}
        else:
            faltando.append(f"{config.PREFIXO}{nome}: não achei o arquivo {som['arquivo']}")
    return sons, faltando


def sons_disponiveis() -> dict:
    return sons_configurados()[0]


# ---------------- Presentes: um presente da live toca um dos sons (PRESENTES no config.json) ----------------
presentes_vistos = deque(maxlen=30)  # presentes que chegaram desde que o programa abriu (o app sugere)
sequencias = {}  # (usuário, presente) -> (horário, quantos até agora): sequência (combo) que já tocou o som
SEQUENCIA_ESQUECIDA = 60  # sem o aviso de fim da sequência, depois disso ela conta como terminada


def conferir_presentes(presentes: dict) -> tuple:
    """Tira os espaços do nome do presente e arruma o nome do som ("!Fah" -> "fah").
    Devolve (presentes arrumados, avisos)."""
    limpos, avisos, vistos = {}, [], set()
    for presente, som in presentes.items():
        chave, som = nome_de_som(presente), nome_de_som(som.lstrip(config.PREFIXO))
        if not chave or not som:
            avisos.append(f"o presente \"{presente}\" precisa de um nome e de um som. Ignorei.")
        elif chave in vistos:
            avisos.append(f"o presente \"{presente}\" aparece duas vezes. Usei o primeiro.")
        else:
            vistos.add(chave)
            limpos[presente.strip()] = som
    return limpos, avisos


def presente_configurado(presente: str):
    """O nome como está em PRESENTES ("Rose" acha "rose"), ou None."""
    return next((p for p in config.PRESENTES if nome_de_som(p) == nome_de_som(presente)), None)


def receber_presente(user, presente: str, id_presente, streaking: bool, quantidade: int, dono: str):
    """Um presente da live: toca o som dele. Numa sequência (combo) o TikTok avisa a cada toque e no
    fim; o som toca só no primeiro aviso, para não virar uma metralhadora."""
    uid = (user.unique_id or "").lower()
    nome = chat.carregar_apelidos().get(uid, user.nick_name or user.unique_id)
    agora = time.time()
    for k in [k for k, (t, _) in sequencias.items() if agora - t > SEQUENCIA_ESQUECIDA]:
        del sequencias[k]
    chave = (uid, id_presente or presente)
    anterior = sequencias.pop(chave, None)
    if streaking:
        sequencias[chave] = (agora, max(quantidade, anterior[1] if anterior else 0))
    # cada aviso da sequência traz o total até ali: conta só os presentes novos
    novos = max(0, quantidade - anterior[1]) if anterior else quantidade
    if config.PEDIR_COM_PRESENTE and novos and uid:
        n = pedidos.mudar_creditos(uid, novos)
        eventos.log(f"[{nome} pode {jogos.atual().verbo} {pedidos.quantos(n)}]")
        if n == novos and not fala.pausado and not chat.silenciado(uid, dono):  # antes não podia: avisa como pedir
            fala.falar(f"{nome}, valeu pelo presente! Agora você pode {jogos.atual().verbo} {pedidos.um_ou_quantos(n)} "
                  f"com exclamação pedir.")
    if anterior:  # continuação ou fim de uma sequência que já tocou
        if not streaking and quantidade > 1:
            eventos.log(f"[{nome} mandou {quantidade}x {presente}]")
        return
    if presente in presentes_vistos:
        presentes_vistos.remove(presente)
    presentes_vistos.append(presente)
    configurado = presente_configurado(presente)
    som = config.PRESENTES[configurado] if configurado else None
    if som is None:
        eventos.log(f"[presente {presente} de {nome}]")
        return
    if chat.silenciado(uid, dono):
        eventos.log(f"[presente {presente} de {nome} (silenciado): o som {config.PREFIXO}{som} não tocou]")
        return
    if fala.pausado:
        eventos.log(f"[presente {presente} de {nome}: no mudo, o som {config.PREFIXO}{som} não tocou]")
        return
    arquivo = sons_disponiveis().get(som)
    if not arquivo:
        eventos.log(f"[presente {presente} de {nome}: não achei o som {config.PREFIXO}{som} (ou o arquivo dele)]")
        return
    eventos.log(f"[presente {presente} de {nome}: som {config.PREFIXO}{som}]")
    fala.tocar_som(arquivo)


# ---------------- Metas de curtidas do TikTok (METAS_CURTIDAS no config.json) ----------------
# O TikTok manda, junto com as curtidas, o total da live. A cada vez que o total passa de um múltiplo da meta
# (100, 200, 300... na meta de 100), toca o som dela. O que a live já tinha quando o programa conectou não toca.
curtidas_total = None  # total da live na última vez (None = ainda não chegou nenhuma nesta live)
marcas_curtidas = {}   # meta -> quantas vezes ela já foi batida (total // meta)
sala_curtidas = ""     # a live das curtidas: numa live nova, a contagem recomeça


def conferir_metas(metas: dict) -> tuple:
    """ "1.000": "!Fah" -> "1000": "fah". Devolve (metas arrumadas, em ordem, avisos)."""
    limpas, avisos = {}, []
    for meta, som in metas.items():
        texto = re.sub(r"[\s.]", "", meta)  # "1.000" e "1 000" também valem
        som = nome_de_som(som.lstrip(config.PREFIXO))
        if not texto.isdigit() or int(texto) < 1:
            avisos.append(f"a meta de curtidas \"{meta}\" precisa ser um número inteiro (ex.: \"100\"). Ignorei.")
        elif not som:
            avisos.append(f"a meta de {meta} curtidas precisa de um som. Ignorei.")
        elif str(int(texto)) in limpas:
            avisos.append(f"a meta de {meta} curtidas aparece duas vezes. Usei a primeira.")
        else:
            limpas[str(int(texto))] = som
    return dict(sorted(limpas.items(), key=lambda kv: int(kv[0]))), avisos


def nova_live_curtidas(sala):
    """Conectou numa live: se for outra (não a mesma que caiu e voltou), as metas recomeçam do total dela."""
    global curtidas_total, sala_curtidas
    if str(sala or "") != sala_curtidas:
        sala_curtidas, curtidas_total = str(sala or ""), None
        marcas_curtidas.clear()


def receber_curtidas(total: int):
    """Chegaram curtidas: total é o total da live até agora. Toca o som da maior meta que foi batida."""
    global curtidas_total
    if total <= 0:
        return
    if curtidas_total is None:  # a primeira desta live: o que já tinha não conta
        curtidas_total = total
        marcas_curtidas.clear()
        marcas_curtidas.update({int(m): total // int(m) for m in config.METAS_CURTIDAS})
        return
    if total <= curtidas_total:  # o TikTok às vezes manda um total atrasado
        return
    anterior, curtidas_total = curtidas_total, total
    batidas = []
    for meta, som in config.METAS_CURTIDAS.items():
        meta = int(meta)
        antes = marcas_curtidas.get(meta, anterior // meta)  # meta criada agora: conta a partir de agora
        marcas_curtidas[meta] = total // meta
        if total // meta > antes:
            batidas.append((meta, som))
    if not batidas:
        return
    meta, som = max(batidas)
    alcancado = chat.numero(total // meta * meta)
    if fala.pausado:
        eventos.log(f"[{alcancado} curtidas na live: no mudo, o som {config.PREFIXO}{som} não tocou]")
        return
    arquivo = sons_disponiveis().get(som)
    if not arquivo:
        eventos.log(f"[{alcancado} curtidas na live: não achei o som {config.PREFIXO}{som} (ou o arquivo dele)]")
        return
    eventos.log(f"[{alcancado} curtidas na live: som {config.PREFIXO}{som}]")
    fala.tocar_som(arquivo)


# ---------------- Mexer nos sons, presentes e metas (o app usa) ----------------
# Cada função devolve a mensagem do que fez; um problema vira ValueError com a explicação para a pessoa.
def adicionar_som(nome: str, origem: str) -> str:
    """Copia o arquivo para a pasta sons e cria o comando de som."""
    import shutil
    nome = nome_de_som(nome)
    ext = os.path.splitext(origem)[1].lower()
    if not nome:
        raise ValueError("Dê um nome ao som, com letras ou números.")
    if len(nome) > 20:
        raise ValueError("Nome comprido demais: use até 20 letras.")
    if nome_reservado(nome):
        raise ValueError(f"{config.PREFIXO}{nome} já é um comando do programa. Escolha outro nome.")
    if nome in config.SONS:
        raise ValueError(f"Já tem um som {config.PREFIXO}{nome}. Apague o antigo antes, ou use outro nome.")
    if nome in config.MEUS_COMANDOS:
        raise ValueError(f"Você já tem um comando {config.PREFIXO}{nome}. Escolha outro nome para o som.")
    if ext not in EXTENSOES_SOM:
        raise ValueError("Use um arquivo .mp3 ou .wav.")
    try:
        tamanho = os.path.getsize(origem)
    except OSError as e:
        raise ValueError(f"Não consegui abrir o arquivo ({e}).")
    if not tamanho:
        raise ValueError("O arquivo está vazio.")
    if tamanho > TAMANHO_MAXIMO_SOM:
        raise ValueError("Arquivo grande demais: o limite é 5 MB.")
    arquivo, n = nome + ext, 2
    while os.path.exists(caminho_do_som(arquivo)):  # não estraga um arquivo que já estava na pasta
        arquivo = f"{nome}_{n}{ext}"
        n += 1
    try:
        os.makedirs(config.PASTA_SONS, exist_ok=True)
        shutil.copyfile(origem, caminho_do_som(arquivo))
    except OSError as e:
        raise ValueError(f"Não consegui copiar o arquivo ({e}).")
    config.mudar_config({"sons": {**config.SONS, nome: {"arquivo": arquivo, "volume": 100, "ligado": True}}})
    eventos.log(f"[som {config.PREFIXO}{nome} criado]")
    return f"Pronto: {config.PREFIXO}{nome} já funciona no chat."


def mudar_som(nome: str, volume=None, ligado=None) -> str:
    if nome not in config.SONS:
        raise ValueError("Não achei esse som.")
    som = dict(config.SONS[nome])
    if volume is not None:
        som["volume"] = max(0, min(100, int(volume)))
    if ligado is not None:
        som["ligado"] = bool(ligado)
    config.mudar_config({"sons": {**config.SONS, nome: som}})
    return f"{config.PREFIXO}{nome}: volume {som['volume']}, {'ligado' if som['ligado'] else 'desligado'}."


def tocar(som: str) -> str:
    """Toca um som (botão Tocar do app), mesmo desligado."""
    arquivo = sons_disponiveis().get(som)
    if not arquivo:
        raise ValueError(f"Não achei o som {config.PREFIXO}{som} (ou o arquivo dele, na pasta sons).")
    fala.tocar_som(arquivo)
    return f"Tocando {config.PREFIXO}{som}."


def apagar_som(nome: str) -> str:
    """Tira o som, os presentes e as metas que usavam ele, e o arquivo (se for da pasta sons e mais ninguém usar)."""
    if nome not in config.SONS:
        raise ValueError("Não achei esse som.")
    arquivo = config.SONS[nome]["arquivo"]
    de_presentes = [p for p, s in config.PRESENTES.items() if s == nome]
    de_metas = [m for m, s in config.METAS_CURTIDAS.items() if s == nome]
    config.mudar_config({"sons": {n: s for n, s in config.SONS.items() if n != nome},
                         "presentes": {p: s for p, s in config.PRESENTES.items() if s != nome},
                         "metas_curtidas": {m: s for m, s in config.METAS_CURTIDAS.items() if s != nome}})
    eventos.log(f"[som {config.PREFIXO}{nome} apagado]")
    mensagem = f"Som {config.PREFIXO}{nome} apagado."
    if de_presentes:
        mensagem += f" Estes presentes não tocam mais som: {', '.join(de_presentes)}."
    if de_metas:
        mensagem += f" Estas metas de curtidas não tocam mais som: {', '.join(de_metas)}."
    de_comandos = [config.PREFIXO + n for n in personalizados.nomes() if config.MEUS_COMANDOS[n]["som"] == nome]
    if de_comandos:
        mensagem += f" Estes comandos seus ficaram sem som: {', '.join(de_comandos)}."
    if not os.path.isabs(arquivo) and arquivo not in (s["arquivo"] for s in config.SONS.values()):
        try:
            os.remove(caminho_do_som(arquivo))
        except FileNotFoundError:
            pass
        except OSError:
            mensagem += f" O arquivo {arquivo} ficou na pasta sons (talvez estivesse tocando)."
    return mensagem


def mudar_presente(presente: str, som: str) -> str:
    """Escolhe o som de um presente (novo ou não)."""
    presente = presente.strip()
    som = nome_de_som(som)
    if not nome_de_som(presente):
        raise ValueError("Escreva o nome do presente, como aparece em Ao vivo quando ele chega (ex.: Rose).")
    if len(presente) > 40:
        raise ValueError("Nome comprido demais.")
    if som not in config.SONS:
        raise ValueError("Escolha um dos sons. Para um som novo, crie antes em Sons.")
    nome = presente_configurado(presente) or presente  # mudar o som de um que já está na lista mantém o nome dele
    config.mudar_config({"presentes": {**config.PRESENTES, nome: som}})
    return f"Pronto: o {nome} toca {config.PREFIXO}{som}."


def tirar_presente(presente: str) -> str:
    nome = presente_configurado(presente)
    if not nome:
        raise ValueError("Não achei esse presente.")
    config.mudar_config({"presentes": {p: s for p, s in config.PRESENTES.items() if p != nome}})
    return f"O {nome} não toca mais som."


def mudar_meta(meta, som: str) -> str:
    texto = re.sub(r"[\s.]", "", str(meta))
    if not texto.isdigit() or int(texto) < 1:
        raise ValueError("Escreva de quantas em quantas curtidas (um número inteiro, como 100).")
    som = nome_de_som(som)
    if som not in config.SONS:
        raise ValueError("Escolha um dos sons. Para um som novo, crie antes em Sons.")
    meta = str(int(texto))
    config.mudar_config({"metas_curtidas": {**config.METAS_CURTIDAS, meta: som}})
    return f"Pronto: a cada {chat.numero(int(meta))} curtidas toca {config.PREFIXO}{som}."


def tirar_meta(meta: str) -> str:
    if meta not in config.METAS_CURTIDAS:
        raise ValueError("Não achei essa meta.")
    config.mudar_config({"metas_curtidas": {m: s for m, s in config.METAS_CURTIDAS.items() if m != meta}})
    return f"A meta de {chat.numero(int(meta))} curtidas foi tirada."
