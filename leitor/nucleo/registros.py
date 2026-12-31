"""Planilha da live (quem entrou e quantas mensagens mandou) e limpeza dos registros antigos."""


import csv
import os
import re
import threading
import time
from datetime import datetime, timedelta

from leitor.nucleo import eventos
from leitor.nucleo import chat
from leitor.nucleo import config


pessoas = {}  # unique_id -> {"nome", "entrou", "mensagens"}
trava = threading.Lock()
mudou = False
arquivo_atual = ""  # a planilha desta vez que o app abriu (criada ao conectar na live)


def registrar(user, mensagem=False):
    global mudou
    if user is None or not user.unique_id:
        return
    with trava:
        p = pessoas.setdefault(user.unique_id, {
            "nome": user.nick_name or user.unique_id,
            "entrou": datetime.now().strftime("%H:%M:%S"),
            "mensagens": 0,
        })
        if mensagem:
            p["mensagens"] += 1
        mudou = True


DIAS_REGISTROS = 7  # planilhas de live e logs do tosu mais antigos que isso são apagados quando o programa abre


def apagar_antigos(pasta, padrao, formato):
    """Apaga da pasta os arquivos cujo nome bate com o padrão e cuja data no nome (grupo 1, no formato dado) tem
    mais de DIAS_REGISTROS dias. Outros arquivos da pasta não são mexidos. Devolve quantos apagou."""
    limite = datetime.now() - timedelta(days=DIAS_REGISTROS)
    apagados = 0
    try:
        nomes = os.listdir(pasta)
    except OSError:
        return 0
    for nome in nomes:
        m = re.fullmatch(padrao, nome)
        if not m:
            continue
        try:
            if datetime.strptime(m.group(1), formato) < limite:
                os.remove(os.path.join(pasta, nome))
                apagados += 1
        except (ValueError, OSError):  # data estranha no nome, ou o arquivo aberto em outro programa: fica para a próxima
            pass
    return apagados


def apagar_registros_antigos():
    """Apaga as planilhas live_DATA_HORA.csv da pasta registros e os logs "DATA HORA.log" do tosu\\logs (o tosu
    guarda um por vez que abre e nunca apaga; numa live chega a 7 MB) de mais de DIAS_REGISTROS dias."""
    planilhas = apagar_antigos(config.PASTA_REGISTROS, r"live_(\d{4}-\d{2}-\d{2}_\d{2}-\d{2})\.csv", "%Y-%m-%d_%H-%M")
    logs = apagar_antigos(os.path.join(config.PASTA, "tosu", "logs"), r"(\d{4}-\d{2}-\d{2} \d{2}-\d{2}-\d{2})\.log",
                          "%Y-%m-%d %H-%M-%S")
    partes = []
    if planilhas:
        partes.append(f"{planilhas} {'registro' if planilhas == 1 else 'registros'}")
    if logs:
        partes.append(f"{logs} {'log' if logs == 1 else 'logs'} do tosu")
    if partes:
        eventos.log(f"[apaguei {' e '.join(partes)} de mais de {DIAS_REGISTROS} dias]")


def salvar(arquivo):
    """Salva a planilha (abre no Excel), ordenada por quem mais mandou mensagem."""
    global mudou
    with trava:
        if not mudou:
            return
        linhas = sorted(pessoas.items(), key=lambda kv: -kv[1]["mensagens"])
        mudou = False
    with open(arquivo, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Usuário", "Nome", "Plataforma", "Entrou às", "Mensagens"])
        for uid, p in linhas:
            w.writerow([f"@{chat.usuario_sem_plataforma(uid)}", p["nome"], chat.NOME_PLATAFORMA[chat.plataforma_de(uid)],
                        p["entrou"], p["mensagens"]])


def salvador_automatico(arquivo):
    while True:
        time.sleep(5)
        try:
            salvar(arquivo)
        except PermissionError:
            pass  # arquivo aberto no Excel; tenta de novo depois
