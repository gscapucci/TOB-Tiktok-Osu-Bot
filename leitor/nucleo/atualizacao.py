"""Procura uma versão nova nas releases do GitHub, baixa e troca os arquivos do programa.

procurar()  a versão nova, ou None se esta já é a mais recente
baixar()    baixa o zip, confere e deixa os arquivos prontos numa pasta ao lado do programa
trocar()    põe os arquivos novos no lugar. Só na hora de fechar: o .exe aberto ainda lê partes dele mesmo
limpar()    na próxima vez que abre, apaga o que sobrou (o .exe antigo não pode ser apagado enquanto está aberto)

Só o que vem no zip é trocado: o config.json, os apelidos, os registros e os sons de quem usa ficam como estão.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from dataclasses import dataclass

from leitor import VERSAO
from leitor.nucleo import config

REPOSITORIO = "gscapucci/TOB-Tiktok-Osu-Bot"
ULTIMA = f"https://api.github.com/repos/{REPOSITORIO}/releases/latest"
BAIXAR_DE = f"https://github.com/{REPOSITORIO}/releases/download/"
PASTA_TROCA = os.path.join(config.PASTA, "atualizacao_leitorchat")  # ao lado do programa: mover é só mudar o nome
NOVOS = os.path.join(PASTA_TROCA, "novos")
DO_ZIP = "LeitorChat/"  # a pasta que vem dentro do zip
EXE = "LeitorChat.exe"
_trava = threading.Lock()  # limpar() não pode apagar o que baixar() está baixando


@dataclass
class Nova:
    versao: str
    pagina: str
    url: str
    tamanho: int
    sha256: str


def pode_trocar() -> bool:
    """Só o .exe se atualiza sozinho; pelo código, quem cuida é o Git."""
    return bool(getattr(sys, "frozen", False)) and sys.platform == "win32"


def numeros(versao: str) -> tuple:
    """ "v2.10.0" -> (2, 10, 0). Vazio se não for uma versão."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", versao.strip())
    return tuple(map(int, m.groups())) if m else ()


def _abrir(url: str, espera: int):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "leitor-chat"}), timeout=espera)


def procurar():
    with _abrir(ULTIMA, 15) as r:
        release = json.load(r)
    versao = str(release.get("tag_name", ""))
    if numeros(versao) <= numeros(VERSAO):
        return None
    for a in release.get("assets", []):
        tipo, _, sha256 = str(a.get("digest") or "").partition(":")
        if (a["name"] == f"LeitorChat-{versao}.zip" and a["browser_download_url"].startswith(BAIXAR_DE)
                and tipo == "sha256" and sha256):
            return Nova(versao, release["html_url"], a["browser_download_url"], a["size"], sha256.lower())
    return None  # a release ainda não tem o zip


def baixar(nova: Nova, progresso=lambda porcento: None):
    """Baixa, confere e extrai. Se der erro, não sobra nada pela metade e o programa continua como estava."""
    with _trava:
        _baixar(nova, progresso)


def _baixar(nova, progresso):
    try:
        shutil.rmtree(PASTA_TROCA, ignore_errors=True)
        os.makedirs(NOVOS, exist_ok=True)
        arquivo_zip = os.path.join(PASTA_TROCA, "novo.zip")
        conta, recebido, ultimo = hashlib.sha256(), 0, -1
        with _abrir(nova.url, 30) as r, open(arquivo_zip, "wb") as f:
            while bloco := r.read(1 << 20):
                f.write(bloco)
                conta.update(bloco)
                recebido += len(bloco)
                porcento = min(100 * recebido // max(nova.tamanho, 1), 100)
                if porcento != ultimo:
                    ultimo = porcento
                    progresso(porcento)
        if conta.hexdigest() != nova.sha256:
            raise ValueError("o arquivo chegou incompleto ou diferente do original")
        _extrair(arquivo_zip)
        os.remove(arquivo_zip)
    except BaseException:
        shutil.rmtree(PASTA_TROCA, ignore_errors=True)
        raise


def _extrair(arquivo_zip: str):
    tem_tosu = os.path.exists(os.path.join(config.PASTA, "tosu", "tosu.exe"))
    with zipfile.ZipFile(arquivo_zip) as z:
        for info in z.infolist():
            nome = info.filename
            if info.is_dir() or not nome.startswith(DO_ZIP):
                continue
            partes = nome[len(DO_ZIP):].split("/")
            if any(p in ("", ".", "..") or "\\" in p or ":" in p for p in partes):
                raise ValueError(f"nome estranho no zip: {nome}")
            if partes[0] == "tosu" and tem_tosu:
                continue  # o tosu se atualiza sozinho: o daqui pode ser mais novo que o do zip
            destino = os.path.join(NOVOS, *partes)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with z.open(info) as de, open(destino, "wb") as para:
                shutil.copyfileobj(de, para, 1 << 20)
    if not os.path.exists(os.path.join(NOVOS, EXE)):
        raise ValueError(f"o zip não tem o {EXE}")


def _mover(de: str, para: str):
    """O antivírus pode estar olhando o arquivo bem na hora: tenta por alguns segundos."""
    for tentativa in range(10):
        try:
            return os.replace(de, para)
        except PermissionError:
            if tentativa == 9:
                raise
            time.sleep(0.5)


def trocar(exe: str = ""):
    """Troca os arquivos. Se o .exe não puder ser trocado, dá erro e fica tudo na versão antiga."""
    exe = exe or sys.executable  # a pessoa pode ter mudado o nome dele
    antigo = os.path.join(PASTA_TROCA, "antigo.exe")
    _mover(exe, antigo)  # o Windows não deixa apagar um .exe aberto, mas deixa mudar de lugar
    try:
        _mover(os.path.join(NOVOS, EXE), exe)
    except BaseException:
        _mover(antigo, exe)
        raise
    for raiz, _, nomes in os.walk(NOVOS):
        for nome in nomes:
            novo = os.path.join(raiz, nome)
            destino = os.path.join(config.PASTA, os.path.relpath(novo, NOVOS))
            try:
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                os.replace(novo, destino)
            except OSError:
                pass  # o guia aberto num leitor de PDF, por exemplo: fica o antigo, e o programa funciona igual


def reabrir():
    # sem essa variável o .exe novo acharia que faz parte do que está fechando, e usaria os arquivos dele
    ambiente = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([sys.executable], cwd=config.PASTA, env=ambiente)


def limpar():
    """Logo depois de atualizar, o programa antigo pode levar uns segundos para terminar de fechar."""
    with _trava:
        for _ in range(20):
            shutil.rmtree(PASTA_TROCA, ignore_errors=True)
            if not os.path.exists(PASTA_TROCA):
                return
            time.sleep(1)
