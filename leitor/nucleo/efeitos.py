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


# ---------------- Sons: comandos que tocam um áudio (SONS no config.json) ----------------
EXTENSOES_SOM = (".mp3", ".wav")
TAMANHO_MAXIMO_SOM = 5 * 1024 * 1024  # arquivo que a página aceita (5 MB já é um áudio bem longo)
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
presentes_vistos = deque(maxlen=30)  # presentes que chegaram desde que o programa abriu (a página sugere)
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
