"""Comandos personalizados: os que a pessoa cria no app (MEUS_COMANDOS no config.json).

Cada um fala um texto, toca um dos SONS, ou os dois. No texto:
    {nome}                   quem mandou o comando
    {texto}                  o que a pessoa escreveu depois do comando
    {contador}               quantas vezes o comando já foi usado (contadores.json, continua entre as lives)
    {sorteio:sim|não|talvez} uma das opções, sorteada na hora (as opções podem ter {nome}, {texto} e {contador})
"""


import json
import os
import random
import re
import threading

from leitor.nucleo import eventos
from leitor.nucleo import atalhos
from leitor.nucleo import chat
from leitor.nucleo import comandos
from leitor.nucleo import config
from leitor.nucleo import efeitos
from leitor.nucleo import fala


TAMANHO_NOME, TAMANHO_TEXTO = 20, 300
PADRAO = {"texto": "", "som": "", "so_mods": False, "ligado": True}
CAMPOS = ("nome", "texto", "contador")
SORTEIO = re.compile(r"\{sorteio:((?:[^{}]|\{[^{}]*\})*)\}", re.IGNORECASE)
CAMPO = re.compile(r"\{(" + "|".join(CAMPOS) + r")\}", re.IGNORECASE)


# ---------------- Contadores ----------------
# Num arquivo separado: o config.json seria regravado, e as telas refeitas, a cada uso do comando.
ARQUIVO_CONTADORES = os.path.join(config.PASTA, "contadores.json")
trava = threading.Lock()
_contadores = None  # comando -> quantas vezes; lido do arquivo na primeira vez


def _ler() -> dict:
    """Os contadores (chame com a trava)."""
    global _contadores
    if _contadores is None:
        _contadores = {}
        try:
            with open(ARQUIVO_CONTADORES, encoding="utf-8-sig") as f:
                lidos = json.load(f)
            _contadores = {n: v for n, v in lidos.items() if isinstance(v, int) and not isinstance(v, bool)}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as e:
            eventos.log(f"*** Não consegui ler o contadores.json ({e}). Os contadores recomeçam do zero.")
    return _contadores


def _gravar():
    try:
        with open(ARQUIVO_CONTADORES + ".tmp", "w", encoding="utf-8") as f:
            json.dump(_contadores, f, ensure_ascii=False, indent=2)
        os.replace(ARQUIVO_CONTADORES + ".tmp", ARQUIVO_CONTADORES)  # fechar no meio não estraga o arquivo
    except OSError as e:
        eventos.log(f"*** Não consegui gravar o contadores.json ({e}).")


def contador(nome: str) -> int:
    with trava:
        return _ler().get(nome, 0)


def somar(nome: str) -> int:
    with trava:
        _ler()[nome] = _ler().get(nome, 0) + 1
        _gravar()
        return _contadores[nome]


def mudar_contador(nome: str, valor):
    """valor None = apaga o contador."""
    with trava:
        antes = dict(_ler())
        if valor is None:
            _contadores.pop(nome, None)
        else:
            _contadores[nome] = max(0, int(valor))
        if _contadores != antes:
            _gravar()


# ---------------- O texto ----------------
def usa_contador(texto: str) -> bool:
    return "{contador}" in texto.lower()


def problema_no_texto(texto: str) -> str:
    """O que está errado nos { } do texto, explicado para a pessoa ("" = tudo certo)."""
    for opcoes in SORTEIO.findall(texto):
        if len([o for o in opcoes.split("|") if o.strip()]) < 2:
            return "O {sorteio:...} precisa de pelo menos duas opções, separadas por |. Ex.: {sorteio:sim|não|talvez}"
    resto = CAMPO.sub("", SORTEIO.sub(lambda m: m.group(1), texto))
    errado = re.search(r"\{[^{}]*\}?|\}", resto)
    if errado:
        return f"Não entendi {errado.group()} no texto. Dá para usar {{nome}}, {{texto}}, {{contador}} e {{sorteio:sim|não}}."
    return ""


def montar(texto: str, nome: str, arg: str, n: int) -> str:
    """O texto pronto para falar. O sorteio vem antes: o que a pessoa escreveu no chat nunca é interpretado."""
    def sortear(m):
        opcoes = [o.strip() for o in m.group(1).split("|") if o.strip()]
        return random.choice(opcoes) if opcoes else ""
    valores = {"nome": nome, "texto": arg, "contador": str(n)}
    pronto = CAMPO.sub(lambda m: valores[m.group(1).lower()], SORTEIO.sub(sortear, texto))
    return re.sub(r"\s+", " ", pronto).strip()


# ---------------- No chat ----------------
def achar(nome: str):
    """O comando personalizado com esse nome, ou None. Um comando do programa ganha dele (uma versão nova
    pode ter criado um comando com o nome de um que a pessoa já tinha)."""
    meu = config.MEUS_COMANDOS.get(nome)
    return meu if meu and nome not in comandos.reservados() else None


def nomes(so_mods=None) -> list:
    """so_mods: None = todos, True = os de você e dos mods, False = os de todo mundo."""
    return [n for n, c in config.MEUS_COMANDOS.items() if (so_mods is None or c["so_mods"] == so_mods) and achar(n)]


def executar(cmd: str, nome: str, arg: str, com_som: bool, dizer):
    """Alguém usou o comando (quem pode e a espera já foram conferidos). No mudo o contador anda do mesmo jeito."""
    meu = config.MEUS_COMANDOS[cmd]
    arg = chat.limpar(arg)
    if "{texto}" in meu["texto"].lower() and chat.tem_palavra_bloqueada(arg):
        eventos.log(f"[{config.PREFIXO}{cmd} de {nome} tem uma palavra bloqueada: ignorei]")
        return
    eventos.log(f"[comando {config.PREFIXO}{cmd}, de {nome}]")
    n = somar(cmd) if usa_contador(meu["texto"]) else 0
    if meu["som"] and com_som and not fala.pausado:
        arquivo = efeitos.sons_disponiveis().get(meu["som"])
        if arquivo:
            fala.tocar_som(arquivo)
        else:
            eventos.log(f"*** {config.PREFIXO}{cmd}: não achei o som {meu['som']} (ou o arquivo dele, na pasta sons).")
    frase = montar(meu["texto"], nome, arg, n)
    if frase:
        dizer(frase)


# ---------------- Conferir (config.json) ----------------
def conferir(meus: dict) -> tuple:
    """Arruma os MEUS_COMANDOS do config.json ou do app. Também vale só "comando": "texto".
    Devolve (comandos arrumados, avisos)."""
    certos, avisos = {}, []
    for comando, valor in meus.items():
        nome = efeitos.nome_de_som(comando)
        if isinstance(valor, str):
            valor = {"texto": valor}
        if not nome or not isinstance(valor, dict):
            avisos.append(f"o comando \"{comando}\" deveria ser \"nome\": {{\"texto\": \"o que a voz fala\"}}. Ignorei.")
            continue
        if nome in certos:
            avisos.append(f"o comando \"{comando}\" aparece duas vezes em meus_comandos. Usei o primeiro.")
            continue
        certo = {}
        for campo, padrao in PADRAO.items():
            v = valor.get(campo, padrao)
            if type(v) is not type(padrao):
                avisos.append(f"o \"{campo}\" do comando \"{nome}\" deveria ser {config.TIPOS[type(padrao)]}. "
                              f"Usei {json.dumps(padrao)}.")
                v = padrao
            certo[campo] = v
        certo["texto"] = certo["texto"].strip()
        certo["som"] = efeitos.nome_de_som(certo["som"])
        if not certo["texto"] and not certo["som"]:
            avisos.append(f"o comando \"{nome}\" precisa de um texto ou de um som. Ignorei.")
            continue
        problema = problema_no_texto(certo["texto"])
        if problema:
            avisos.append(f"comando \"{nome}\": {problema}")
        if nome in comandos.reservados():  # continua na lista, para a pessoa trocar o nome sem perder o texto
            avisos.append(f"{config.PREFIXO}{nome} é um comando do programa. Troque o nome do seu em Comandos e atalhos.")
        certos[nome] = certo
    return certos, avisos


def nomes_repetidos() -> list:
    """Avisos dos comandos com o mesmo nome de um som (só dá para fazer isso escrevendo no config.json)."""
    return [f"{config.PREFIXO}{n} é um som e também um comando seu: vale o comando." for n in config.MEUS_COMANDOS
            if n in config.SONS]


# ---------------- Mexer nos comandos (o app usa) ----------------
# Cada função devolve a mensagem do que fez; um problema vira ValueError com a explicação para a pessoa.
def conferir_texto(texto: str, som: str) -> str:
    """O texto arrumado, ou ValueError."""
    texto = re.sub(r"\s+", " ", texto).strip()
    if not texto and not som:
        raise ValueError("Escreva o que a voz fala, ou escolha um som.")
    if len(texto) > TAMANHO_TEXTO:
        raise ValueError(f"Texto comprido demais: use até {TAMANHO_TEXTO} letras (tem {len(texto)}).")
    problema = problema_no_texto(texto)
    if problema:
        raise ValueError(problema)
    if som and som not in config.SONS:
        raise ValueError(f"O som {som} não existe mais. Escolha outro, ou \"Nenhum\".")
    return texto


def salvar(nome: str, texto: str, som="", so_mods=False, antigo="") -> str:
    """Cria um comando ou muda um que já existe (antigo = o nome dele antes)."""
    nome = efeitos.nome_de_som(nome)
    p = config.PREFIXO
    if not nome:
        raise ValueError("Dê um nome ao comando, com letras ou números.")
    if len(nome) > TAMANHO_NOME:
        raise ValueError(f"Nome comprido demais: use até {TAMANHO_NOME} letras.")
    if nome in comandos.reservados():
        raise ValueError(f"{p}{nome} já é um comando do programa. Escolha outro nome.")
    if nome in config.SONS and nome != antigo:
        raise ValueError(f"{p}{nome} já é um som. Escolha outro nome (o comando pode tocar esse som).")
    if nome in config.MEUS_COMANDOS and nome != antigo:
        raise ValueError(f"Você já tem um comando {p}{nome}. Escolha outro nome, ou edite aquele.")
    texto = conferir_texto(texto, som)
    existia = config.MEUS_COMANDOS.get(antigo)
    novo = {"texto": texto, "som": som, "so_mods": bool(so_mods), "ligado": existia["ligado"] if existia else True}
    if not existia:
        config.mudar_config({"meus_comandos": {**config.MEUS_COMANDOS, nome: novo}})
        return f"Pronto: {p}{nome} já funciona no chat."
    mudancas = {"meus_comandos": {nome if n == antigo else n: novo if n == antigo else c
                                  for n, c in config.MEUS_COMANDOS.items()}}  # continua no mesmo lugar da lista
    if nome != antigo:
        n = contador(antigo)
        mudar_contador(antigo, None)
        if n:
            mudar_contador(nome, n)
        mudancas["atalhos"] = {t: _trocar_nome(c, antigo, nome) for t, c in config.ATALHOS.items()}
    config.mudar_config(mudancas)
    return f"{p}{nome} mudado."


def _trocar_nome(comando: str, antigo: str, nome: str) -> str:
    """O atalho de teclado que mandava o comando com o nome antigo passa a mandar o novo."""
    if atalhos.comando_base(comando) != antigo:
        return comando
    return " ".join([nome] + comando.split(maxsplit=1)[1:])


def ligar(nome: str, ligado: bool) -> str:
    if nome not in config.MEUS_COMANDOS:
        raise ValueError("Não achei esse comando.")
    config.mudar_config({"meus_comandos": {**config.MEUS_COMANDOS,
                                           nome: {**config.MEUS_COMANDOS[nome], "ligado": bool(ligado)}}})
    return f"{config.PREFIXO}{nome} {'ligado' if ligado else 'desligado'}."


def apagar(nome: str) -> str:
    if nome not in config.MEUS_COMANDOS:
        raise ValueError("Não achei esse comando.")
    config.mudar_config({"meus_comandos": {n: c for n, c in config.MEUS_COMANDOS.items() if n != nome}})
    mudar_contador(nome, None)
    return f"{config.PREFIXO}{nome} apagado."


def testar(texto: str, som: str, n: int) -> str:
    """Fala o texto como se alguém tivesse usado o comando, com o contador em n, sem mexer no de verdade."""
    texto = conferir_texto(texto, som)
    if som:
        efeitos.tocar(som)
    frase = montar(texto, "Fulano", "mensagem de teste", n + 1)
    if frase:
        fala.falar(frase)
    return f"testando o comando: {frase or 'som ' + som}"
