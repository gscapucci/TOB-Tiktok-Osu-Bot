"""Página de configurações e fila de pedidos no navegador."""


import base64
import http.server
import ipaddress
import json
import os
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

from leitor.nucleo import chat
from leitor.nucleo import comandos
from leitor.nucleo import config
from leitor.nucleo import efeitos
from leitor.nucleo import fala
from leitor.nucleo import pedidos


# ---------------- Página de configurações ----------------
class PaginaConfig(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # não enche a janela com cada acesso à página

    def host_ok(self) -> bool:
        """Só aceita quem acessa pelo IP ou por localhost: impede que um site qualquer aberto
        no navegador se passe pela página e mude as configurações."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host == "localhost":
            return True
        try:
            ipaddress.ip_address(host)
            return True
        except ValueError:
            return False

    def responder(self, codigo: int, tipo: str, corpo: bytes):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def responder_json(self, dados, codigo=200):
        self.responder(codigo, "application/json; charset=utf-8",
                       json.dumps(dados, ensure_ascii=False).encode("utf-8"))

    def dados_da_pagina(self) -> dict:
        opcoes = {k: v for k, v in config.config_atual().items() if k not in config.SECRETAS and k != "jogos"}
        # a página tem os campos do osu! soltos, como antes dos módulos de jogo
        opcoes.update({k: v for k, v in config.JOGOS.get("osu", {}).items() if k != "osu_irc_senha"})
        atalhos = {}
        apelidos = comandos.apelidos_comando()
        for atalho, cmd in apelidos.items():
            atalhos.setdefault(cmd, []).append(atalho)

        def grupo(titulo, cmds):
            return {"titulo": titulo, "comandos": [{"cmd": c, "descricao": comandos.descricao(c),
                                                    "atalhos": atalhos.get(c, [])} for c in cmds]}
        sons, faltando = efeitos.sons_configurados()
        grupos = [grupo("Todo mundo", ["comandos"] + comandos.comandos_publicos()),
                  grupo("Você e os moderadores", comandos.comandos_mod()),
                  grupo("Só você", comandos.COMANDOS_DONO)]
        senha_osu = bool(config.JOGOS.get("osu", {}).get("osu_irc_senha", "").strip())
        return {"config": opcoes, "comandos": comandos.todos_comandos(), "apelidos": apelidos, "grupos": grupos,
                "sons": [{"nome": n, "arquivo": s["arquivo"], "volume": s["volume"], "ligado": s["ligado"],
                          "existe": n in sons}
                         for n, s in config.SONS.items()],
                "sons_faltando": faltando, "senha_salva": senha_osu,
                "salvas": {"osu_irc_senha": senha_osu,
                           **{k: bool(vars(config)[config.OPCOES[k]].strip()) for k in config.SECRETAS}},
                "presentes": [{"presente": p, "som": s, "existe": s in config.SONS} for p, s in config.PRESENTES.items()],
                "metas": [{"meta": m, "som": s, "existe": s in config.SONS} for m, s in config.METAS_CURTIDAS.items()],
                "presentes_vistos": [p for p in reversed(efeitos.presentes_vistos) if not efeitos.presente_configurado(p)]}

    def mexer_nos_presentes(self, d: dict):
        """Página: escolher o som de um presente (novo ou não), testar ou tirar. Devolve (resposta, código)."""
        acao, presente = d.get("acao"), str(d.get("presente", "")).strip()
        configurado = efeitos.presente_configurado(presente)
        if acao in ("tocar", "apagar") and not configurado:
            return {"erro": "Não achei esse presente. Clique em Recarregar."}, 404
        if acao == "tocar":
            som = efeitos.sons_disponiveis().get(config.PRESENTES[configurado])
            if not som:
                return {"erro": f"Não achei o som {config.PREFIXO}{config.PRESENTES[configurado]} (ou o arquivo dele)."}, 404
            fala.tocar_som(som)
            return {"mensagem": f"Tocando o som do {configurado}."}, 200
        if acao == "apagar":
            config.mudar_config({"presentes": {p: s for p, s in config.PRESENTES.items() if p != configurado}})
            print(f"[presente {configurado} tirado pela página]")
            return {"mensagem": f"O {configurado} não toca mais som.", **self.dados_da_pagina()}, 200
        if acao != "salvar":
            return {"erro": "dados inválidos"}, 400
        som = efeitos.nome_de_som(str(d.get("som", "")))
        if not efeitos.nome_de_som(presente):
            return {"erro": "Escreva o nome do presente, como aparece na janela do programa (ex.: Rose)."}, 400
        if len(presente) > 40:
            return {"erro": "Nome comprido demais."}, 400
        if som not in config.SONS:
            return {"erro": "Escolha um dos sons. Para um som novo, crie antes em Sons."}, 400
        nome = configurado or presente  # mudar o som de um presente que já está na lista mantém o nome dele
        config.mudar_config({"presentes": {**config.PRESENTES, nome: som}})
        print(f"[presente {nome}: som {config.PREFIXO}{som}, pela página]")
        return {"mensagem": f"Pronto: o {nome} toca {config.PREFIXO}{som}.", **self.dados_da_pagina()}, 200

    def mexer_nos_metas(self, d: dict):
        """Página: criar ou mudar uma meta de curtidas, testar o som dela ou tirar. Devolve (resposta, código)."""
        acao = d.get("acao")
        meta = re.sub(r"[\s.]", "", str(d.get("meta", "")))
        if not meta.isdigit() or int(meta) < 1:
            return {"erro": "Escreva de quantas em quantas curtidas (um número inteiro, como 100)."}, 400
        meta = str(int(meta))
        if acao in ("tocar", "apagar") and meta not in config.METAS_CURTIDAS:
            return {"erro": "Não achei essa meta. Clique em Recarregar."}, 404
        if acao == "tocar":
            som = efeitos.sons_disponiveis().get(config.METAS_CURTIDAS[meta])
            if not som:
                return {"erro": f"Não achei o som {config.PREFIXO}{config.METAS_CURTIDAS[meta]} (ou o arquivo dele)."}, 404
            fala.tocar_som(som)
            return {"mensagem": f"Tocando o som da meta de {chat.numero(int(meta))} curtidas."}, 200
        if acao == "apagar":
            config.mudar_config({"metas_curtidas": {m: s for m, s in config.METAS_CURTIDAS.items() if m != meta}})
            print(f"[meta de {meta} curtidas tirada pela página]")
            return {"mensagem": f"A meta de {chat.numero(int(meta))} curtidas foi tirada.", **self.dados_da_pagina()}, 200
        if acao != "salvar":
            return {"erro": "dados inválidos"}, 400
        som = efeitos.nome_de_som(str(d.get("som", "")))
        if som not in config.SONS:
            return {"erro": "Escolha um dos sons. Para um som novo, crie antes em Sons."}, 400
        config.mudar_config({"metas_curtidas": {**config.METAS_CURTIDAS, meta: som}})
        print(f"[meta de {meta} curtidas: som {config.PREFIXO}{som}, pela página]")
        return {"mensagem": f"Pronto: a cada {chat.numero(int(meta))} curtidas toca {config.PREFIXO}{som}.",
                **self.dados_da_pagina()}, 200

    def mexer_nos_sons(self, d: dict):
        """Página: tocar, apagar, adicionar, ligar/desligar ou mudar o volume de um som. Devolve (resposta, código)."""
        acao = d.get("acao")
        nome = efeitos.nome_de_som(str(d.get("nome", "")))
        if acao in ("tocar", "apagar", "volume", "ligar") and nome not in config.SONS:
            return {"erro": "Não achei esse som. Clique em Recarregar."}, 404
        if acao == "tocar":
            som = efeitos.sons_disponiveis().get(nome)
            if not som:
                return {"erro": f"Não achei o arquivo {config.SONS[nome]['arquivo']} na pasta sons."}, 404
            fala.tocar_som(som)
            return {"mensagem": f"Tocando {config.PREFIXO}{nome}."}, 200
        if acao == "volume":
            volume = d.get("volume")
            if not isinstance(volume, int) or isinstance(volume, bool) or not 0 <= volume <= 100:
                return {"erro": "O volume vai de 0 a 100."}, 400
            config.mudar_config({"sons": {**config.SONS, nome: {**config.SONS[nome], "volume": volume}}})
            print(f"[volume do som {config.PREFIXO}{nome}: {volume}, pela página]")
            return {"mensagem": f"Volume do {config.PREFIXO}{nome}: {volume}.", **self.dados_da_pagina()}, 200
        if acao == "ligar":
            ligado = d.get("ligado")
            if not isinstance(ligado, bool):
                return {"erro": "dados inválidos"}, 400
            config.mudar_config({"sons": {**config.SONS, nome: {**config.SONS[nome], "ligado": ligado}}})
            print(f"[som {config.PREFIXO}{nome} {'ligado' if ligado else 'desligado'} pela página]")
            return {"mensagem": f"Som {config.PREFIXO}{nome} {'ligado' if ligado else 'desligado'}.",
                    **self.dados_da_pagina()}, 200
        if acao == "apagar":
            arquivo = config.SONS[nome]["arquivo"]
            de_presentes = [p for p, s in config.PRESENTES.items() if s == nome]
            de_metas = [m for m, s in config.METAS_CURTIDAS.items() if s == nome]
            config.mudar_config({"sons": {n: s for n, s in config.SONS.items() if n != nome},
                          "presentes": {p: s for p, s in config.PRESENTES.items() if s != nome},
                          "metas_curtidas": {m: s for m, s in config.METAS_CURTIDAS.items() if s != nome}})
            print(f"[som {config.PREFIXO}{nome} apagado pela página]")
            mensagem = f"Som {config.PREFIXO}{nome} apagado."
            if de_presentes:
                mensagem += f" Estes presentes não tocam mais som: {', '.join(de_presentes)}."
            if de_metas:
                mensagem += f" Estas metas de curtidas não tocam mais som: {', '.join(de_metas)}."
            # o arquivo só vai embora se for da pasta sons e nenhum outro som usar
            if not os.path.isabs(arquivo) and arquivo not in (s["arquivo"] for s in config.SONS.values()):
                try:
                    os.remove(efeitos.caminho_do_som(arquivo))
                except FileNotFoundError:
                    pass
                except OSError:
                    mensagem += f" O arquivo {arquivo} ficou na pasta sons (talvez estivesse tocando)."
            return {"mensagem": mensagem, **self.dados_da_pagina()}, 200
        if acao != "adicionar":
            return {"erro": "dados inválidos"}, 400
        ext = str(d.get("extensao", "")).lower()
        if not nome:
            return {"erro": "Dê um nome ao som, com letras ou números."}, 400
        if len(nome) > 20:
            return {"erro": "Nome comprido demais: use até 20 letras."}, 400
        if efeitos.nome_reservado(nome):
            return {"erro": f"{config.PREFIXO}{nome} já é um comando do programa. Escolha outro nome."}, 400
        if nome in config.SONS:
            return {"erro": f"Já tem um som {config.PREFIXO}{nome}. Apague o antigo antes, ou use outro nome."}, 400
        if ext not in efeitos.EXTENSOES_SOM:
            return {"erro": "Use um arquivo .mp3 ou .wav."}, 400
        try:
            conteudo = base64.b64decode(str(d.get("arquivo", "")), validate=True)
        except ValueError:
            return {"erro": "O arquivo chegou estragado. Tente de novo."}, 400
        if not conteudo:
            return {"erro": "O arquivo está vazio."}, 400
        if len(conteudo) > efeitos.TAMANHO_MAXIMO_SOM:
            return {"erro": "Arquivo grande demais: o limite é 5 MB."}, 400
        arquivo = nome + ext
        numero = 2
        while os.path.exists(efeitos.caminho_do_som(arquivo)):  # não estraga um arquivo que já estava na pasta
            arquivo = f"{nome}_{numero}{ext}"
            numero += 1
        try:
            os.makedirs(config.PASTA_SONS, exist_ok=True)
            with open(efeitos.caminho_do_som(arquivo), "xb") as saida:
                saida.write(conteudo)
        except OSError as e:
            return {"erro": f"Não consegui gravar o arquivo ({e})."}, 500
        config.mudar_config({"sons": {**config.SONS, nome: {"arquivo": arquivo, "volume": 100, "ligado": True}}})
        print(f"[som {config.PREFIXO}{nome} criado pela página]")
        return {"mensagem": f"Pronto: {config.PREFIXO}{nome} já funciona no chat.", **self.dados_da_pagina()}, 200

    def do_GET(self):
        caminho = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        # a fila só mostra o que já aparece na live, então aceita qualquer nome (o LIVE Studio
        # recusa "localhost" e precisa de um como localtest.me, que aponta para este computador)
        if not self.host_ok() and caminho not in ("/pedidos", "/api/pedidos"):
            return self.responder(403, "text/plain; charset=utf-8", b"acesso negado")
        if caminho == "/":
            self.responder(200, "text/html; charset=utf-8", PAGINA.encode("utf-8"))
        elif caminho == "/api/config":
            self.responder_json(self.dados_da_pagina())
        elif caminho == "/pedidos":
            self.responder(200, "text/html; charset=utf-8", PAGINA_PEDIDOS.encode("utf-8"))
        elif caminho == "/api/pedidos":
            # só o que aparece na tela: nome e pedido (o @ e o link ficam de fora)
            self.responder_json({"pedidos": [{"nome": x["nome"], "texto": x["texto"]} for x in list(pedidos.pedidos)],
                                 "abertos": pedidos.pedidos_abertos, "fila": config.FILA_PEDIDOS, "prefixo": config.PREFIXO,
                                 "presente": config.PEDIR_COM_PRESENTE,
                                 "geral": pedidos.creditos.get(pedidos.GERAL, 0) if config.PEDIR_COM_PRESENTE else 0})
        else:
            self.responder(404, "text/plain; charset=utf-8", b"nada aqui")

    def do_POST(self):
        # exigir JSON faz o navegador barrar envios vindos de outros sites
        if not self.host_ok() or self.path not in ("/api/config", "/api/sons", "/api/presentes", "/api/metas", "/api/testar_voz") or \
                not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self.responder(403, "text/plain; charset=utf-8", b"acesso negado")
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
            if tamanho > efeitos.TAMANHO_MAXIMO_SOM * 2:  # o arquivo vem em base64, que ocupa 4/3 do tamanho
                return self.responder_json({"erro": "Arquivo grande demais: o limite é 5 MB."}, 413)
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
            if not isinstance(dados, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            return self.responder_json({"erro": "dados inválidos"}, 400)
        if self.path == "/api/sons":
            return self.responder_json(*self.mexer_nos_sons(dados))
        if self.path == "/api/presentes":
            return self.responder_json(*self.mexer_nos_presentes(dados))
        if self.path == "/api/metas":
            return self.responder_json(*self.mexer_nos_metas(dados))
        if self.path == "/api/testar_voz":
            servidor, _ = fala.voz_em_uso()
            fala.falar("Testando a voz. Um, dois, três.")
            nome = "Maria do Windows" if servidor == "windows" else config.SERVIDORES_VOZ[servidor]
            return self.responder_json({"mensagem": f"Testando a voz ({nome}). Se der erro, ele aparece na "
                                                    "janela do programa e a voz avisa."})
        # senha em branco = continua a que já está salva (a página nunca recebe a senha para mandar de volta)
        dados = {k: v for k, v in dados.items()
                 if k.lower() not in config.SECRETAS + ("osu_irc_senha",) or (isinstance(v, str) and v.strip())}
        do_osu = {k.lower(): dados.pop(k) for k in [k for k in dados if k.lower() in config.ANTIGAS_OSU]}
        if do_osu:  # os campos do osu! da página vão para "jogos"
            dados["jogos"] = {**config.JOGOS, "osu": {**config.JOGOS.get("osu", {}), **do_osu}}
        print("[configurações alteradas pela página]")
        avisos = config.mudar_config(dados)
        self.responder_json({"avisos": avisos, **self.dados_da_pagina()})


PAGINA_PEDIDOS = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fila de pedidos</title>
<style>
/* fundo transparente (fonte de link do LIVE Studio, fonte de navegador do OBS); a caixa escura
   deixa o texto legível em cima do jogo */
html, body { margin: 0; background: transparent; }
body { font: 700 26px/1.3 system-ui, "Segoe UI", sans-serif; color: #fff; overflow: hidden; padding: 8px; }
#painel { display: inline-block; min-width: 14em; max-width: calc(100vw - 16px); box-sizing: border-box;
  padding: 12px 18px 14px; text-shadow: 1px 1px 2px #000; background: rgba(0, 0, 0, .85); border-radius: 14px; }
h1 { font-size: 1.1em; margin: 0 0 6px; color: #fff; }
h1 small { font-size: .65em; color: #fff; font-weight: 600; }
ol { margin: 0; padding: 0; list-style: none; }
li { display: flex; gap: .45em; align-items: baseline; padding: 3px 0; }
.pos { color: #fff; min-width: 1.6em; font-variant-numeric: tabular-nums; }
.mapa { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 22em; }
.quem { font-size: .7em; color: #fff; font-weight: 600; white-space: nowrap; }
.geral { font-size: .85em; color: #ffd76a; }
.vazio, .mais { font-size: .75em; color: #fff; font-weight: 600; }
.so-geral h1, .so-geral ol { display: none; }
.so-geral #painel { min-width: 0; }
#topo:not(:empty) + ol:not(:empty) { margin-top: 6px; }  /* separa o "Peça com !pedir" da lista */
</style>
</head>
<body>
<div id="painel">
<h1>Pedidos <small id="estado"></small></h1>
<div id="topo"></div>
<ol id="lista"></ol>
<div id="extra"></div>
</div>
<script>
const params = new URLSearchParams(location.search);
const MAX = Math.max(1, parseInt(params.get("max")) || 5);
const SO_GERAL = params.get("so") === "geral";  // só o contador, sem a fila
document.body.classList.toggle("so-geral", SO_GERAL);
const $ = id => document.getElementById(id);

function el(tag, classe, texto) {
  const e = document.createElement(tag);
  e.className = classe; e.textContent = texto;
  return e;
}

async function atualizar() {
  let d;
  try {
    d = await (await fetch("/api/pedidos", {cache: "no-store"})).json();
  } catch (e) {
    return;  // programa fechado: mantém o que estava na tela e tenta de novo
  }
  const geral = el("div", "geral", `🎁 ${d.geral} ${d.geral === 1 ? "pedido" : "pedidos"} para todo mundo`);
  if (SO_GERAL) {
    $("painel").style.display = d.presente ? "" : "none";
    $("topo").replaceChildren(geral);
    return;
  }
  const n = d.pedidos.length;
  $("estado").textContent = !d.fila ? (n ? `(${n} ${n === 1 ? "guardado" : "guardados"})` : "(direto no osu!)") :
    !d.abertos ? "(fechados)" : n ? `(${n})` : "";
  $("lista").replaceChildren(...d.pedidos.slice(0, MAX).map((p, i) => {
    const li = document.createElement("li");
    const mapa = /^d?\\s*\\d+$/i.test(p.texto.trim()) ? "#" + p.texto.trim() : p.texto;
    li.append(el("span", "pos", (i + 1) + "."), el("span", "mapa", mapa), el("span", "quem", p.nome));
    return li;
  }));
  // como pedir fica sempre à vista enquanto os pedidos estão abertos, com ou sem gente na fila
  $("extra").replaceChildren(...(n > MAX ? [el("div", "mais", `+ ${n - MAX} na fila`)] : []));
  $("topo").replaceChildren(...[
    d.geral ? geral : null,
    d.abertos ? el("div", "vazio", (d.presente && !d.geral ? "Mande um presente e peça" : "Peça") +
                                   ` com ${d.prefixo}pedir <link, nome ou código>`) : null,
  ].filter(Boolean));
}

atualizar();
setInterval(atualizar, 2000);
</script>
</body>
</html>
"""


def ip_local() -> str:
    """IP deste PC na rede local (o que o celular usa para abrir a página)."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("8.8.8.8", 80))  # não envia nada, só descobre por qual placa de rede sairia
            return s.getsockname()[0]
        except OSError:
            return "IP-deste-PC"


pagina_iniciada = False


def iniciar_pagina():
    global pagina_iniciada
    if not config.WEB_PORTA or pagina_iniciada:
        return
    pagina_iniciada = True
    endereco = "0.0.0.0" if config.WEB_REDE_LOCAL else "127.0.0.1"
    try:
        servidor = http.server.ThreadingHTTPServer((endereco, config.WEB_PORTA), PaginaConfig)
    except OSError:
        print(f"*** Não consegui abrir a página de configurações na porta {config.WEB_PORTA} (outro programa usando?).\n"
              f"*** Troque \"web_porta\" no config.json para outro número, por exemplo 8766.\n")
        return
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(f"Página de configurações: http://localhost:{config.WEB_PORTA}")
    print(f"Fila de pedidos (fonte de link no LIVE Studio): http://localtest.me:{config.WEB_PORTA}/pedidos")
    if config.ABRIR_PAGINA:
        webbrowser.open(f"http://localhost:{config.WEB_PORTA}")
    if config.WEB_REDE_LOCAL:
        print(f"  no celular ou outro PC da mesma rede: http://{ip_local()}:{config.WEB_PORTA}")
    print()


PAGINA = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Leitor de Chat</title>
<style>
:root { color-scheme: light dark; --fundo: #f3f3f6; --cartao: #fff; --texto: #1d1d22; --suave: #666a75;
        --borda: #d9dbe1; --destaque: #e0245e; --erro: #c62828; }
@media (prefers-color-scheme: dark) {
  :root { --fundo: #16161a; --cartao: #212127; --texto: #ececf1; --suave: #9a9ca8; --borda: #36363e; --erro: #ef6c6c; }
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; font: 15px/1.45 system-ui, "Segoe UI", sans-serif; background: var(--fundo); color: var(--texto); }
main { max-width: 720px; margin: 0 auto; padding: 16px 16px 110px; }
h1 { font-size: 22px; margin: 8px 0 4px; }
.sub { color: var(--suave); margin: 0 0 16px; }
section { background: var(--cartao); border: 1px solid var(--borda); border-radius: 10px; padding: 14px 16px; margin-bottom: 14px; }
h2 { font-size: 16px; margin: 0 0 4px; }
label { display: block; margin: 12px 0 4px; font-weight: 600; }
small { display: block; color: var(--suave); font-weight: 400; }
input[type=text], input[type=password], input[type=number], select, textarea { width: 100%; padding: 8px; border: 1px solid var(--borda);
  border-radius: 6px; background: var(--fundo); color: inherit; font: inherit; }
textarea { min-height: 72px; resize: vertical; }
label.check { display: flex; gap: 8px; align-items: flex-start; }
.passos { border: 1px solid var(--borda); border-radius: 8px; padding: 10px 14px; margin: 6px 0 10px; }
.passos ol { margin: 6px 0; padding-left: 22px; }
.passos li { margin: 6px 0; }
.passos li small { display: block; margin-top: 4px; }
label.check input { margin-top: 4px; }
.faixa { display: flex; gap: 10px; align-items: center; }
.faixa input { flex: 1; }
.faixa output { min-width: 3ch; text-align: right; font-variant-numeric: tabular-nums; }
.cmds h3 { font-size: 14px; margin: 14px 0 2px; color: var(--suave); text-transform: uppercase; letter-spacing: .04em; }
.cmds label { font-weight: 400; margin: 0; display: flex; gap: 8px; align-items: flex-start; padding: 6px 0;
  border-top: 1px solid var(--borda); }
.cmds label input { margin-top: 4px; }
.cmds code { font-weight: 700; font-size: 15px; }
.cmds .atalhos { color: var(--suave); font-size: 13px; }
.som { display: flex; gap: 8px; align-items: center; padding: 6px 0; border-top: 1px solid var(--borda); }
.som span { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.som > input[type=checkbox] { flex: none; width: auto; margin: 0; }
.som.desligado span, .som.desligado .vol { opacity: .5; }
.som button { padding: 5px 12px; }
.som .vol { display: flex; gap: 6px; align-items: center; flex: 0 1 170px; min-width: 110px; margin: 0; font-weight: 400; }
.som .vol input { flex: 1; min-width: 0; }
.som .vol output { min-width: 3ch; text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; }
@media (max-width: 520px) { .som { flex-wrap: wrap; } .som span { flex-basis: 100%; } .som .vol { flex: 1 1 auto; } }
.atalho { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; padding: 6px 0; border-top: 1px solid var(--borda); }
.atalho input { flex: 1 1 150px; width: auto; min-width: 0; }
.atalho button { padding: 5px 12px; }
.novo { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.novo input[type=text] { flex: 1 1 140px; width: auto; }
.novo input[type=file] { flex: 1 1 200px; min-width: 0; }
.novo select, .som select { flex: 1 1 120px; width: auto; min-width: 0; }
.barra { position: fixed; left: 0; right: 0; bottom: 0; background: var(--cartao); border-top: 1px solid var(--borda);
  padding: 12px 16px; display: flex; gap: 10px; align-items: center; justify-content: center; flex-wrap: wrap; }
button { font: inherit; padding: 9px 18px; border-radius: 6px; border: 1px solid var(--borda); background: var(--fundo);
  color: inherit; cursor: pointer; }
button.principal { background: var(--destaque); border-color: var(--destaque); color: #fff; font-weight: 600; }
#status { color: var(--suave); flex: 1 1 260px; max-width: 420px; }
#status.erro { color: var(--erro); }
</style>
</head>
<body>
<main>
  <h1>Leitor de Chat</h1>
  <p class="sub">Ao salvar, as mudanças já valem na live e ficam gravadas no config.json.</p>

  <section>
    <h2>Link da fila de pedidos</h2>
    <div class="passos">
      <b>Para mostrar a fila na live, só uma vez:</b>
      <ol>
        <li>Clique em <b>Copiar o link da fila</b>: <button type="button" id="copiar_link">Copiar o link da fila</button>
          <small><code id="link_studio"></code> · <a href="/pedidos" target="_blank">ver a fila agora</a></small></li>
        <li>No TikTok LIVE Studio, adicione uma fonte de <b>link</b> (página da web) e cole com <b>Ctrl+V</b>.</li>
        <li>Arraste e ajuste o tamanho da fila na tela. Pronto: nas próximas lives ela aparece sozinha.</li>
      </ol>
      <small>Não precisa abrir nada: a fila aparece no LIVE Studio enquanto o programa estiver aberto.
        No OBS: fonte de navegador com <code id="link_pedidos"></code>. <code>?max=3</code> no fim mostra só os 3 primeiros.
        <code>?so=geral</code> mostra só quantos pedidos de presente o geral tem, sem a fila.</small>
    </div>
  </section>

  <section>
    <h2>Live</h2>
    <label for="tiktok_usuario">Seu usuário do TikTok<small>Sem o @. Se o programa estiver pedindo o usuário, entra na hora; senão, vale quando ele abre de novo.</small></label>
    <input type="text" id="tiktok_usuario" autocomplete="off" spellcheck="false">
    <label for="twitch_canal">Seu canal da Twitch<small>O que vem depois de twitch.tv/ (pode colar o link). Com o TikTok e a Twitch preenchidos, o programa lê as duas lives juntas; deixe vazio o que você não usa. Vale quando o programa abre de novo.</small></label>
    <input type="text" id="twitch_canal" autocomplete="off" spellcheck="false">
  </section>

  <section>
    <h2>Voz</h2>
    <label for="servidor_voz">Servidor da voz<small>Quem gera a voz. O grátis não precisa de nada, mas falha de vez em quando.
      Nos outros você usa a sua conta e a sua chave, e a cobrança é com você (todos têm uma cota grátis por mês).
      Se o servidor falhar, a mensagem sai na voz do Windows.</small></label>
    <select id="servidor_voz">
      <option value="gratis">Microsoft grátis (sem cadastro)</option>
      <option value="piper">Piper (grátis, no seu PC, sem internet, leve)</option>
      <option value="kokoro">Kokoro (grátis, no seu PC, sem internet, precisa de PC mais forte)</option>
      <option value="azure">Microsoft Azure (sua chave, as mesmas vozes do grátis, mais estável)</option>
      <option value="google">Google Cloud (sua chave)</option>
      <option value="elevenlabs">ElevenLabs (sua chave)</option>
      <option value="openai">OpenAI (sua chave)</option>
    </select>

    <div data-servidor="piper">
      <label for="voz_piper">Voz do Piper<small>Roda no seu PC, então nunca dá erro de rede. Soa um pouco mais robótica que as
        da internet. Na primeira vez a voz é baixada (uns 60 MB cada uma), e enquanto isso sai a voz do Windows. No chat: !voz cadu.</small></label>
      <select id="voz_piper">
        <option value="faber">Faber</option>
        <option value="cadu">Cadu (masculina)</option>
        <option value="jeff">Jeff (masculina)</option>
      </select>
    </div>
    <div data-servidor="kokoro">
      <label for="voz_kokoro">Voz do Kokoro<small>Roda no seu PC, então nunca dá erro de rede, e soa quase tão natural quanto as da
        internet. Mas usa bastante o processador: em PC fraco, ou com o jogo pesado aberto, a voz pode atrasar. Na primeira vez
        as vozes são baixadas (uns 120 MB), e enquanto isso sai a voz do Windows. No chat: !voz alex.</small></label>
      <select id="voz_kokoro">
        <option value="pf_dora">Dora (feminina)</option>
        <option value="pm_alex">Alex (masculina)</option>
        <option value="pm_santa">Santa (masculina)</option>
      </select>
    </div>
    <div data-servidor="azure">
      <label for="chave_azure">Chave da Azure<small>No portal.azure.com, crie um recurso de <b>Fala</b> (Speech) e copie a
        "Chave 1" em Chaves e Ponto de Extremidade.</small></label>
      <input type="password" id="chave_azure" autocomplete="new-password" spellcheck="false">
      <small id="chave_azure_estado"></small>
      <label for="regiao_azure">Região da Azure<small>A que aparece junto da chave, ex.: brazilsouth, eastus.</small></label>
      <input type="text" id="regiao_azure" autocomplete="off" spellcheck="false">
    </div>
    <div data-servidor="google">
      <label for="chave_google">Chave do Google Cloud<small>No console.cloud.google.com, ative a "Cloud Text-to-Speech API" e crie
        uma chave de API em APIs e serviços &gt; Credenciais.</small></label>
      <input type="password" id="chave_google" autocomplete="new-password" spellcheck="false">
      <small id="chave_google_estado"></small>
      <label for="voz_google">Voz do Google<small>O nome da voz, como na lista do Google (cloud.google.com/text-to-speech/docs/voices).
        Pode escrever qualquer uma da lista.</small></label>
      <input type="text" id="voz_google" list="vozes_google" autocomplete="off" spellcheck="false">
      <datalist id="vozes_google">
        <option value="pt-BR-Neural2-A">feminina</option>
        <option value="pt-BR-Neural2-B">masculina</option>
        <option value="pt-BR-Neural2-C">feminina</option>
        <option value="pt-BR-Wavenet-A">feminina</option>
        <option value="pt-BR-Wavenet-B">masculina</option>
        <option value="pt-BR-Standard-A">feminina, mais barata</option>
        <option value="pt-BR-Standard-B">masculina, mais barata</option>
      </datalist>
    </div>
    <div data-servidor="elevenlabs">
      <label for="chave_elevenlabs">Chave da ElevenLabs<small>No elevenlabs.io, em Developers &gt; API Keys.</small></label>
      <input type="password" id="chave_elevenlabs" autocomplete="new-password" spellcheck="false">
      <small id="chave_elevenlabs_estado"></small>
      <label for="voz_elevenlabs">Voice ID da ElevenLabs<small>Na biblioteca de vozes do site, abra a voz e copie o "Voice ID".
        Vale qualquer voz da sua conta, inclusive uma clonada.</small></label>
      <input type="text" id="voz_elevenlabs" autocomplete="off" spellcheck="false">
    </div>
    <div data-servidor="openai">
      <label for="chave_openai">Chave da OpenAI<small>No platform.openai.com, em API keys. A conta precisa ter crédito.</small></label>
      <input type="password" id="chave_openai" autocomplete="new-password" spellcheck="false">
      <small id="chave_openai_estado"></small>
      <label for="voz_openai">Voz da OpenAI</label>
      <select id="voz_openai">
        <option value="nova">Nova (feminina)</option>
        <option value="shimmer">Shimmer (feminina)</option>
        <option value="coral">Coral (feminina)</option>
        <option value="sage">Sage (feminina)</option>
        <option value="alloy">Alloy (neutra)</option>
        <option value="fable">Fable (neutra)</option>
        <option value="echo">Echo (masculina)</option>
        <option value="onyx">Onyx (masculina)</option>
        <option value="ash">Ash (masculina)</option>
      </select>
    </div>
    <small data-servidor="azure google elevenlabs openai">As chaves ficam só no config.json deste PC; a página nunca mostra
      a chave salva. Deixe em branco para manter a atual.</small>

    <div data-servidor="gratis azure">
    <label for="voz">Voz<small>Quem lê o chat. As neurais precisam de internet e soam mais naturais. No chat: !voz antonio.</small></label>
    <select id="voz">
      <option value="pt-BR-FranciscaNeural">Francisca (feminina)</option>
      <option value="pt-BR-ThalitaMultilingualNeural">Thalita (feminina)</option>
      <option value="pt-BR-AntonioNeural">Antonio (masculina)</option>
      <option value="pt-PT-RaquelNeural">Raquel (feminina, Portugal)</option>
      <option value="pt-PT-DuarteNeural">Duarte (masculina, Portugal)</option>
      <option value="windows">Maria do Windows (funciona sem internet)</option>
      <option value="en-US-AvaMultilingualNeural">Ava (feminina, EUA, sotaque de gringo)</option>
      <option value="en-US-EmmaMultilingualNeural">Emma (feminina, EUA, sotaque de gringo)</option>
      <option value="en-US-BrianMultilingualNeural">Brian (masculina, EUA, sotaque de gringo)</option>
      <option value="en-AU-WilliamMultilingualNeural">William (masculina, Austrália, sotaque de gringo)</option>
      <option value="fr-FR-VivienneMultilingualNeural">Vivienne (feminina, França, sotaque de gringo)</option>
      <option value="fr-FR-RemyMultilingualNeural">Remy (masculina, França, sotaque de gringo)</option>
      <option value="de-DE-SeraphinaMultilingualNeural">Seraphina (feminina, Alemanha, sotaque de gringo)</option>
      <option value="de-DE-FlorianMultilingualNeural">Florian (masculina, Alemanha, sotaque de gringo)</option>
      <option value="it-IT-GiuseppeMultilingualNeural">Giuseppe (masculina, Itália, sotaque de gringo)</option>
      <option value="ko-KR-HyunsuMultilingualNeural">Hyunsu (masculina, Coreia, sotaque de gringo)</option>
    </select>
    </div>
    <p style="margin:10px 0 0"><button type="button" id="testar_voz">Testar a voz</button>
      <small style="display:inline">Fala uma frase com o que está salvo.</small></p>
    <label for="velocidade">Velocidade<small>De -10 (bem lenta) a 10 (bem rápida). No chat: !velocidade 5 ou !vel 5.</small></label>
    <div class="faixa"><input type="range" id="velocidade" min="-10" max="10" step="1"><output for="velocidade"></output></div>
    <label for="volume">Volume<small>Volume da voz, de 0 a 100. No chat: !volume 70 ou !vol 70; !vol +10 e !vol -10 sobem e descem.</small></label>
    <div class="faixa"><input type="range" id="volume" min="0" max="100" step="1"><output for="volume"></output></div>
  </section>

  <section>
    <h2>Leitura do chat</h2>
    <label class="check"><input type="checkbox" id="ler_nome"><span>Falar o nome antes da mensagem<small>Ligado: "Fulano disse: mensagem". Desligado: só a mensagem. No chat: !nomes.</small></span></label>
    <label class="check"><input type="checkbox" id="ler_plataforma"><span>Falar de onde veio a mensagem<small>Para quem faz live no TikTok e na Twitch juntas. Ligado: "Fulano, na Twitch, disse: mensagem" (sem o nome: "Na Twitch: mensagem"). No chat: !plataforma.</small></span></label>
    <label for="tamanho_maximo">Tamanho máximo da mensagem<small>Quantas letras de cada mensagem são lidas; o resto é cortado. No chat: !tamanho 150.</small></label>
    <input type="number" id="tamanho_maximo" min="1">
    <label for="fila_maxima">Tamanho da fila de fala<small>Quantas mensagens podem esperar a voz. Se o chat passar disso, as mais antigas são puladas para a voz não ficar atrasada. No chat: !fila 10.</small></label>
    <input type="number" id="fila_maxima" min="1">
    <label for="palavras_bloqueadas">Palavras bloqueadas<small>Uma por linha. Mensagens com elas não são lidas em voz alta, e pedidos com elas são recusados. No chat: !bloquear palavra.</small></label>
    <textarea id="palavras_bloqueadas"></textarea>
    <label for="usuarios_silenciados">Pessoas silenciadas<small>Usuários, sem @, um por linha (os da Twitch com twitch: na frente, como twitch:fulano). A voz não lê essas pessoas e os comandos delas são ignorados. Não vale para você e os mods. No chat: !silenciar nome e !liberar nome.</small></label>
    <textarea id="usuarios_silenciados"></textarea>
  </section>

  <section>
    <h2>Comandos</h2>
    <label for="prefixo">Prefixo<small>O símbolo que marca um comando no começo da mensagem (o "!" de !pedir). Só muda por aqui ou pelo config.json.</small></label>
    <input type="text" id="prefixo" maxlength="5">
    <label for="moderadores">Moderadores<small>Usuários, sem @, um por linha (os da Twitch com twitch: na frente, como twitch:fulano). Podem usar os comandos de moderação e não têm a espera entre comandos. No chat (só você): !mod usuario.</small></label>
    <textarea id="moderadores"></textarea>
    <label for="espera_comando">Espera entre comandos (segundos)<small>Anti-spam: quanto cada pessoa espera entre um comando e outro. Comandos a mais são ignorados. Não vale para você e os mods. No chat: !espera 10.</small></label>
    <input type="number" id="espera_comando" min="0">
    <label>Comandos ligados<small>Desmarque para desligar um comando (e os atalhos dele). Desligado, ele é
      ignorado em silêncio e sai do !comandos. Os sons ligam e desligam logo abaixo, em Sons.</small></label>
    <div class="cmds" id="cmds"></div>
  </section>

  <section>
    <h2>Sons</h2>
    <p class="sub" style="margin:4px 0 0">Cada som vira um comando que todo mundo pode usar: o som <b>ai</b> toca com
      <code>!ai</code>. O <code>!sons</code> fala a lista. No mudo, os sons não tocam. A caixinha liga e desliga o som
      (no chat: !desligar ai), e a barrinha é o volume dele (100 = igual ao volume da voz). Os dois mudam na hora e ficam
      no config.json.</p>
    <div id="lista_sons"></div>
    <small id="sons_faltando" style="color:var(--erro)"></small>
    <label for="som_nome">Novo som<small>O nome do comando (só letras e números) e um arquivo .mp3 ou .wav de até 5 MB.
      O arquivo vai para a pasta <b>sons</b>, ao lado do programa, e o som fica no config.json, em "sons".</small></label>
    <div class="novo">
      <input type="text" id="som_nome" placeholder="ex.: ai" maxlength="20" autocomplete="off" spellcheck="false">
      <input type="file" id="som_arquivo" accept=".mp3,.wav,audio/mpeg,audio/wav">
      <button type="button" id="som_adicionar">Adicionar</button>
    </div>
    <label for="espera_som">Espera entre sons (segundos)<small>Depois de um som, o chat espera isso para tocar outro; os que chegarem antes são ignorados. Não vale para você e os mods. No chat: !esperasom 5.</small></label>
    <input type="number" id="espera_som" min="0">
  </section>

  <section>
    <h2>Presentes</h2>
    <p class="sub" style="margin:4px 0 0">Quando alguém manda um destes presentes na live, toca o som escolhido (um dos
      sons acima). Numa sequência de presentes (combo), o som toca uma vez, no começo. O som do presente não espera o
      tempo entre sons e toca mesmo com a caixinha do som desmarcada (ela vale só para o comando do chat). No mudo, e
      para as pessoas silenciadas, não toca. Fica no config.json, em "presentes".<br>
      Na Twitch, os presentes são: <b>Bits</b> (cada vez que alguém manda bits), <b>Sub</b> (sub e resub) e
      <b>Sub de presente</b> (alguém dá subs: o som toca uma vez, e cada sub vale um pedido no "pedir só com
      presente").</p>
    <div id="lista_presentes"></div>
    <label for="presente_nome">Novo presente<small>O nome do presente como aparece na janela do programa quando alguém
      manda (ex.: Rose, GG, Finger Heart; maiúsculas e espaços tanto faz). Os que já chegaram nesta live aparecem como
      sugestão ao clicar na caixa.</small></label>
    <div class="novo">
      <input type="text" id="presente_nome" list="presentes_vistos" placeholder="ex.: Rose" maxlength="40" autocomplete="off" spellcheck="false">
      <datalist id="presentes_vistos"></datalist>
      <select id="presente_som" aria-label="Som do novo presente"></select>
      <button type="button" id="presente_adicionar">Adicionar</button>
    </div>
  </section>

  <section>
    <h2>Metas de curtidas</h2>
    <p class="sub" style="margin:4px 0 0">Só no TikTok. A cada tantas curtidas na live, toca o som escolhido: com uma
      meta de 100, toca nas 100, 200, 300 curtidas... Se duas metas baterem juntas (100 e 1000, nas 1000 curtidas),
      toca só a da maior. As curtidas que a live já tinha quando o programa conectou não contam. No mudo não toca.
      Fica no config.json, em "metas_curtidas".</p>
    <div id="lista_metas"></div>
    <label for="meta_numero">Nova meta<small>De quantas em quantas curtidas o som toca.</small></label>
    <div class="novo">
      <input type="number" id="meta_numero" min="1" step="1" placeholder="ex.: 100">
      <select id="meta_som" aria-label="Som da nova meta"></select>
      <button type="button" id="meta_adicionar">Adicionar</button>
    </div>
  </section>

  <section>
    <h2>Pedidos de mapas</h2>
    <label for="pedidos_maximos">Tamanho máximo da fila de pedidos<small>Com a fila cheia, novos pedidos são recusados. No chat: !limitepedidos 20.</small></label>
    <input type="number" id="pedidos_maximos" min="1">
    <label for="pedidos_por_pessoa">Pedidos por pessoa<small>Quantos pedidos cada pessoa pode ter na fila ao mesmo tempo. 0 = sem limite. Não vale para você e os mods. No chat: !porpessoa 2.</small></label>
    <input type="number" id="pedidos_por_pessoa" min="0">
    <label class="check"><input type="checkbox" id="fila_pedidos"><span>Usar fila de pedidos<small>Desligado: cada pedido vai direto
      para o seu chat do osu! (precisa do nome e da senha de IRC) e a voz não anuncia. No chat: !filapedidos.</small></span></label>
    <label class="check"><input type="checkbox" id="pedir_com_presente"><span>Pedir só com presente<small>Cada presente
      que a pessoa manda vale um pedido (numa sequência, cada presente conta). Quem pede sem ter mandado presente ouve
      como fazer. Se o pedido sair da fila sem ser atendido (!cancelar, !remover, !zerarpedidos), a pessoa pode pedir de
      novo. Os pedidos que cada um ainda pode fazer ficam guardados em pedidos_por_presente.json, mesmo fechando o
      programa. Não vale para você e os mods. No chat: !pedidopresente.</small></span></label>
    <label for="presente_geral_lives">Lives até ir para o geral<small>Com o pedir só com presente ligado: quem passa esse
      número de lives sem pedir tem os pedidos mandados para o geral, e qualquer um usa com o !pedir. A live em que o
      presente chegou não conta. 0 = nunca vão.</small></label>
    <input type="number" id="presente_geral_lives" min="0">
  </section>

  <section>
    <h2>Atalhos de teclado</h2>
    <p class="sub" style="margin:4px 0 0">Cada tecla faz o mesmo que você mandar um comando no chat, mesmo com o jogo na
      frente: Ctrl+Alt+N para o <code>!proximo</code>, Ctrl+Alt+M para o <code>!mudo</code>, Ctrl+Alt+↑ para o
      <code>!volume +10</code>... Vale qualquer comando, com o que vem depois dele, e também os sons (<code>!ai</code>).
      Para escolher a tecla, clique na caixa da esquerda e aperte; Backspace apaga. O jogo não recebe essas teclas, então
      escolha as que você não usa nele. Só no Windows. Clique em <b>Salvar</b> para valer.</p>
    <div id="lista_atalhos"></div>
    <datalist id="comandos_atalho"></datalist>
    <p style="margin:10px 0 0"><button type="button" id="atalho_adicionar">Novo atalho</button></p>
  </section>

  <section>
    <h2>osu!</h2>
    <label class="check"><input type="checkbox" id="avisar_mapa"><span>Avisar mapa novo<small>Fala "Agora: Artista - Música" quando você começa um mapa. No chat: !avisos mapa.</small></span></label>
    <label class="check"><input type="checkbox" id="avisar_recorde"><span>Avisar recorde de PP da live<small>Fala quando você bate o maior PP desta live. No chat: !avisos recorde.</small></span></label>
    <label for="tosu_url">Endereço do tosu<small>De onde o programa lê os dados do osu! (!np, !pp, !rank, avisos). Só mude se tiver mudado no tosu.</small></label>
    <input type="text" id="tosu_url">
    <label for="osu_usuario">Seu nome no osu!<small>Com ele e a senha de IRC, o !proximo manda o pedido no seu chat do osu!.
</small></label>
    <input type="text" id="osu_usuario" autocomplete="off">
    <label for="osu_irc_senha">Senha de IRC do osu!<small>Não é a senha da conta: é a de osu.ppy.sh &gt; Configurações &gt;
      Legacy API. Por segurança a página nunca mostra a senha salva; deixe em branco para manter a atual.</small></label>
    <input type="password" id="osu_irc_senha" autocomplete="new-password" spellcheck="false">
    <small id="osu_irc_senha_estado"></small>
  </section>

  <section>
    <h2>Esta página</h2>
    <p class="sub" style="margin:4px 0 0">Estas valem quando o programa abre de novo.</p>
    <label class="check"><input type="checkbox" id="abrir_pagina"><span>Abrir esta página sozinha<small>Abre no navegador quando o programa começa.</small></span></label>
    <label for="web_porta">Porta<small>0 desliga a página.</small></label>
    <input type="number" id="web_porta" min="0" max="65535">
    <label class="check"><input type="checkbox" id="web_rede_local"><span>Abrir na rede local<small>Para mexer pelo celular. Qualquer pessoa no mesmo Wi-Fi também vai conseguir.</small></span></label>
  </section>
</main>

<div class="barra">
  <span id="status" role="status"></span>
  <button type="button" id="recarregar">Recarregar</button>
  <button type="button" class="principal" id="salvar">Salvar</button>
</div>

<script>
const $ = id => document.getElementById(id);
const LISTAS = ["palavras_bloqueadas", "usuarios_silenciados", "moderadores"];
const SEGREDOS = ["osu_irc_senha", "chave_azure", "chave_google", "chave_elevenlabs", "chave_openai"];

// mostra só os campos do servidor de voz escolhido
function mostrarServidor() {
  const s = $("servidor_voz").value;
  document.querySelectorAll("[data-servidor]").forEach(e => e.hidden = !e.dataset.servidor.split(" ").includes(s));
}

async function testarVoz() {
  if (Object.keys(mudancas(base)).length) return status("Salve antes de testar: o teste usa o que está salvo.", true);
  await sons({}, "/api/testar_voz");
}
let comandos = [], apelidos = {}, chaves = [];
let base = {};  // como a página estava quando recebeu os dados: o que difere disto é o que a pessoa mudou

function status(texto, erro) {
  $("status").textContent = texto;
  $("status").className = erro ? "erro" : "";
}

function el(tag, classe, texto) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto) e.textContent = texto;
  return e;
}

function mostrarSons(d) {
  const p = d.config.prefixo;
  $("lista_sons").replaceChildren(...(d.sons.length ? d.sons.map(s => {
    const linha = el("div", s.ligado ? "som" : "som desligado"), texto = el("span"), tocar = el("button", "", "Tocar"),
          apagar = el("button", "", "Apagar"), ligado = el("input");
    ligado.type = "checkbox"; ligado.checked = s.ligado;
    ligado.title = "Ligado"; ligado.setAttribute("aria-label", "Ligar o " + p + s.nome);
    ligado.onchange = async () => {
      if (!await sons({acao: "ligar", nome: s.nome, ligado: ligado.checked})) ligado.checked = !ligado.checked;
    };
    tocar.type = apagar.type = "button";
    texto.append(el("code", "", p + s.nome), el("small", "", s.arquivo + (s.ligado ? "" : " (desligado)") +
      (s.existe ? "" : " (arquivo não encontrado)")));
    const vol = el("label", "vol"), barra = el("input"), valor = el("output", "", String(s.volume));
    barra.type = "range"; barra.min = 0; barra.max = 100; barra.value = s.volume;
    barra.setAttribute("aria-label", "Volume do " + p + s.nome);
    barra.oninput = () => valor.textContent = barra.value;
    barra.onchange = () => sons({acao: "volume", nome: s.nome, volume: Number(barra.value)});
    vol.append(barra, valor);
    tocar.onclick = () => sons({acao: "tocar", nome: s.nome});
    apagar.onclick = () => confirm("Apagar o som " + p + s.nome + "?") && sons({acao: "apagar", nome: s.nome});
    linha.append(ligado, texto, vol, tocar, apagar);
    return linha;
  }) : [el("small", "", "Nenhum som ainda.")]));
  $("sons_faltando").textContent = d.sons_faltando.length ? "Estes não tocam, porque o arquivo não está na pasta sons: " +
    d.sons_faltando.join("; ") + "." : "";
  mostrarPresentes(d);
  mostrarMetas(d);
  // sugestões da caixa do comando dos atalhos: os comandos e os sons
  $("comandos_atalho").replaceChildren(...d.comandos.concat(d.sons.map(s => s.nome)).map(x => new Option(p + x)));
}

// uma linha dos atalhos de teclado: a tecla, o comando e o botão de tirar
function linhaAtalho(tecla, comando) {
  const linha = el("div", "atalho"), t = el("input"), c = el("input"), tirar = el("button", "", "Tirar");
  t.type = c.type = "text";
  t.className = "tecla"; t.readOnly = true; t.value = tecla; t.placeholder = "clique e aperte a tecla";
  t.setAttribute("aria-label", "Tecla do atalho");
  c.className = "comando"; c.value = comando; c.placeholder = "ex.: " + prefixo() + "mudo";
  c.setAttribute("list", "comandos_atalho"); c.autocomplete = "off"; c.spellcheck = false;
  c.setAttribute("aria-label", "Comando do atalho");
  tirar.type = "button";
  tirar.onclick = () => linha.remove();
  linha.append(t, c, tirar);
  return linha;
}

function prefixo() { return base.prefixo || $("prefixo").value || "!"; }

function mostrarAtalhos(d) {
  $("lista_atalhos").replaceChildren(...Object.entries(d.config.atalhos).map(([t, c]) => linhaAtalho(t, d.config.prefixo + c)));
}

// os atalhos como vão para o config.json; as linhas sem tecla ou sem comando ficam de fora
function lerAtalhos() {
  const a = {};
  for (const l of $("lista_atalhos").children) {
    const t = l.querySelector(".tecla").value, c = l.querySelector(".comando").value.trim();
    if (t && c) a[t] = c;
  }
  return a;
}

// o que impede de salvar os atalhos, ou "" se estiver tudo certo
function problemaNosAtalhos() {
  const vistas = new Set();
  for (const l of $("lista_atalhos").children) {
    const t = l.querySelector(".tecla").value, c = l.querySelector(".comando").value.trim();
    if (!t && c) return "Falta a tecla do atalho " + c + ": clique na caixa da esquerda e aperte a tecla.";
    if (t && !c) return "Falta o comando do atalho " + t + " (ex.: " + prefixo() + "mudo).";
    if (vistas.has(t)) return "A tecla " + t + " está em mais de um atalho. Escolha outra ou tire um deles.";
    if (t) vistas.add(t);
  }
  return "";
}

// caixa de escolher o som de um presente
function escolhaDeSom(d, atual) {
  const s = el("select");
  if (!d.sons.length) s.add(new Option("(crie um som antes)", ""));
  for (const x of d.sons) s.add(new Option(d.config.prefixo + x.nome, x.nome));
  if (atual && !d.sons.some(x => x.nome === atual)) s.add(new Option(d.config.prefixo + atual + " (não existe)", atual));
  if (atual) s.value = atual;
  return s;
}

function mostrarPresentes(d) {
  $("lista_presentes").replaceChildren(...(d.presentes.length ? d.presentes.map(x => {
    const linha = el("div", x.existe ? "som" : "som desligado"), texto = el("span"), som = escolhaDeSom(d, x.som),
          tocar = el("button", "", "Testar"), apagar = el("button", "", "Tirar");
    tocar.type = apagar.type = "button";
    texto.append(el("b", "", x.presente));
    if (!x.existe) texto.append(el("small", "", "Esse som não existe mais: escolha outro."));
    som.setAttribute("aria-label", "Som do presente " + x.presente);
    som.onchange = async () => {
      if (!await sons({acao: "salvar", presente: x.presente, som: som.value}, "/api/presentes")) som.value = x.som;
    };
    tocar.onclick = () => sons({acao: "tocar", presente: x.presente}, "/api/presentes");
    apagar.onclick = () => confirm("O " + x.presente + " não vai mais tocar som. Tirar?") &&
      sons({acao: "apagar", presente: x.presente}, "/api/presentes");
    linha.append(texto, som, tocar, apagar);
    return linha;
  }) : [el("small", "", "Nenhum presente toca som ainda.")]));
  const escolhido = $("presente_som").value;
  $("presente_som").replaceWith(Object.assign(escolhaDeSom(d, ""), {id: "presente_som"}));
  if (d.sons.some(x => x.nome === escolhido)) $("presente_som").value = escolhido;
  $("presente_som").setAttribute("aria-label", "Som do novo presente");
  $("presentes_vistos").replaceChildren(...d.presentes_vistos.map(p => new Option(p, p)));
}

function mostrarMetas(d) {
  const mil = n => Number(n).toLocaleString("pt-BR");
  $("lista_metas").replaceChildren(...(d.metas.length ? d.metas.map(x => {
    const linha = el("div", x.existe ? "som" : "som desligado"), texto = el("span"), som = escolhaDeSom(d, x.som),
          tocar = el("button", "", "Testar"), apagar = el("button", "", "Tirar");
    tocar.type = apagar.type = "button";
    texto.append("A cada ", el("b", "", mil(x.meta)), " curtidas");
    if (!x.existe) texto.append(el("small", "", "Esse som não existe mais: escolha outro."));
    som.setAttribute("aria-label", "Som da meta de " + x.meta + " curtidas");
    som.onchange = async () => {
      if (!await sons({acao: "salvar", meta: x.meta, som: som.value}, "/api/metas")) som.value = x.som;
    };
    tocar.onclick = () => sons({acao: "tocar", meta: x.meta}, "/api/metas");
    apagar.onclick = () => confirm("Tirar a meta de " + mil(x.meta) + " curtidas?") &&
      sons({acao: "apagar", meta: x.meta}, "/api/metas");
    linha.append(texto, som, tocar, apagar);
    return linha;
  }) : [el("small", "", "Nenhuma meta de curtidas ainda.")]));
  const escolhido = $("meta_som").value;
  $("meta_som").replaceWith(Object.assign(escolhaDeSom(d, ""), {id: "meta_som"}));
  if (d.sons.some(x => x.nome === escolhido)) $("meta_som").value = escolhido;
  $("meta_som").setAttribute("aria-label", "Som da nova meta");
}

async function adicionarMeta() {
  const meta = $("meta_numero").value.trim();
  if (!meta) return status("Escreva de quantas em quantas curtidas (ex.: 100).", true);
  if (await sons({acao: "salvar", meta, som: $("meta_som").value}, "/api/metas")) $("meta_numero").value = "";
}

async function adicionarPresente() {
  const presente = $("presente_nome").value.trim();
  if (!presente) return status("Escreva o nome do presente (ex.: Rose).", true);
  if (await sons({acao: "salvar", presente, som: $("presente_som").value}, "/api/presentes")) $("presente_nome").value = "";
}

// tocar, apagar, adicionar, ligar/desligar ou mudar o volume de um som (ou mexer num presente,
// com url = "/api/presentes"). Devolve true se deu certo.
async function sons(pedido, url = "/api/sons") {
  try {
    const r = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"},
                                        body: JSON.stringify(pedido)});
    const d = await r.json();
    if (!r.ok) { status(d.erro || "Não deu certo.", true); return false; }
    if (d.sons) {
      // a lista de sons muda na hora; o resto só se não tiver nada esperando o Salvar
      if (Object.keys(mudancas(base)).length) mostrarSons(d);
      else preencher(d);
    }
    status(d.mensagem);
    return true;
  } catch (e) {
    status("Não consegui falar com o programa. Ele está aberto?", true);
    return false;
  }
}

function adicionarSom() {
  const arquivo = $("som_arquivo").files[0];
  if (!arquivo) return status("Escolha um arquivo .mp3 ou .wav.", true);
  const ponto = arquivo.name.lastIndexOf(".");
  const nome = $("som_nome").value.trim() || arquivo.name.slice(0, ponto);
  const leitor = new FileReader();
  leitor.onload = async () => {
    status("Enviando...");
    const ok = await sons({acao: "adicionar", nome, extensao: arquivo.name.slice(ponto),
                           arquivo: leitor.result.split(",")[1] || ""});
    if (ok) { $("som_nome").value = ""; $("som_arquivo").value = ""; }
  };
  leitor.readAsDataURL(arquivo);
}

function atualizarFaixas() {
  document.querySelectorAll(".faixa").forEach(f => f.querySelector("output").textContent = f.querySelector("input").value);
}

function preencher(d) {
  comandos = d.comandos; apelidos = d.apelidos;
  const c = d.config;
  chaves = Object.keys(c);
  const voz = $("voz");
  if (![...voz.options].some(o => o.value === c.voz)) voz.add(new Option(c.voz, c.voz));
  for (const k of chaves) {
    const el = $(k);
    if (!el) continue;
    if (el.type === "checkbox") el.checked = c[k];
    else if (LISTAS.includes(k)) el.value = c[k].join("\\n");
    else el.value = c[k];
  }
  const desligados = new Set(c.comandos_desativados.map(x => {
    x = x.replace(/^!+/, "").toLowerCase();
    return apelidos[x] || x;
  }));
  $("cmds").replaceChildren(...d.grupos.flatMap(g => [el("h3", "", g.titulo), ...g.comandos.map(x => {
    const l = el("label"), i = el("input"), texto = el("span");
    i.type = "checkbox"; i.value = x.cmd; i.checked = !desligados.has(x.cmd);
    texto.append(el("code", "", c.prefixo + x.cmd));
    if (x.atalhos.length) texto.append(" ", el("span", "atalhos", "(atalho: " + x.atalhos.map(a => c.prefixo + a).join(", ") + ")"));
    texto.append(el("small", "", x.descricao));
    l.append(i, texto);
    return l;
  })]));
  mostrarSons(d);
  mostrarAtalhos(d);
  for (const [k, salva] of Object.entries(d.salvas)) {
    $(k).value = "";
    $(k).placeholder = salva ? "•••••••• (salva)" : "";
    const qual = k === "osu_irc_senha" ? "senha" : "chave";
    $(k + "_estado").textContent = salva ? "Tem uma " + qual + " salva." : "Nenhuma " + qual + " salva ainda.";
  }
  atualizarFaixas();
  mostrarServidor();
  base = coletar();
}

function coletar() {
  const c = {};
  for (const k of chaves) {
    const el = $(k);
    if (!el) continue;
    if (el.type === "checkbox") c[k] = el.checked;
    else if (LISTAS.includes(k)) c[k] = el.value.split("\\n").map(s => s.trim()).filter(Boolean);
    else if (el.type === "number" || el.type === "range") c[k] = Number(el.value);
    else c[k] = el.value;
  }
  for (const k of SEGREDOS) {
    const valor = $(k).value.trim();
    if (valor) c[k] = valor;
  }
  c.comandos_desativados = [...document.querySelectorAll("#cmds input")].filter(i => !i.checked).map(i => i.value);
  c.atalhos = lerAtalhos();
  return c;
}

async function carregar() {
  try {
    const r = await fetch("/api/config");
    preencher(await r.json());
    status("");
  } catch (e) {
    status("Não consegui falar com o programa. Ele está aberto?", true);
  }
}

// só o que a pessoa mudou nesta página: uma aba aberta há horas não pode desfazer o que o chat mudou
function mudancas(atual) {
  const c = coletar(), m = {};
  const comando = x => { x = x.replace(/^!+/, "").toLowerCase(); return apelidos[x] || x; };
  for (const k of Object.keys(c)) {
    if (JSON.stringify(c[k]) === JSON.stringify(base[k])) continue;
    if (!Array.isArray(c[k])) { m[k] = c[k]; continue; }
    // lista: aplica o que entrou e o que saiu em cima da lista de agora, que o chat pode ter mudado
    const chave = k === "comandos_desativados" ? comando : x => x.toLowerCase();
    const antes = new Set(base[k].map(chave)), depois = new Set(c[k].map(chave));
    const ficam = atual[k].filter(x => antes.has(chave(x)) ? depois.has(chave(x)) : true);
    const tem = new Set(ficam.map(chave));
    m[k] = ficam.concat(c[k].filter(x => !antes.has(chave(x)) && !tem.has(chave(x))));
  }
  return m;
}

async function salvar() {
  const problema = problemaNosAtalhos();
  if (problema) return status(problema, true);
  status("Salvando...");
  try {
    const m = mudancas((await (await fetch("/api/config")).json()).config);
    if (!Object.keys(m).length) {
      await carregar();
      return status("Nada para salvar: você não mudou nada aqui.");
    }
    const r = await fetch("/api/config", {method: "POST", headers: {"Content-Type": "application/json"},
                                          body: JSON.stringify(m)});
    const d = await r.json();
    if (!r.ok) throw new Error(d.erro || r.status);
    preencher(d);
    if (d.avisos.length) status("Salvo, mas: " + d.avisos.join(" "), true);
    else status("Salvo! Já está valendo.");
  } catch (e) {
    status("Não consegui salvar. O programa está aberto?", true);
  }
}

// ao voltar para a aba, mostra o que o chat mudou enquanto isso (sem apagar o que a pessoa está editando)
addEventListener("focus", async () => {
  if (Object.keys(mudancas(base)).length) return;
  try {
    preencher(await (await fetch("/api/config")).json());
  } catch (e) {}
});

document.addEventListener("input", e => { if (e.target.type === "range") atualizarFaixas(); });
// atalhos de teclado: a caixa da tecla grava a tecla apertada ("ctrl+alt+n"), no mesmo jeito do config.json
const TECLAS_ATALHO = {" ": "espaco", "Enter": "enter", "Insert": "insert", "Delete": "delete", "Home": "home",
  "End": "end", "PageUp": "pageup", "PageDown": "pagedown", "ArrowUp": "cima", "ArrowDown": "baixo",
  "ArrowLeft": "esquerda", "ArrowRight": "direita", "Pause": "pause", "ScrollLock": "scrolllock"};
$("lista_atalhos").addEventListener("keydown", e => {
  if (!e.target.classList.contains("tecla") || e.key === "Tab") return;  // Tab: deixa sair da caixa pelo teclado
  e.preventDefault();
  if (["Backspace", "Escape"].includes(e.key)) { e.target.value = ""; return; }
  if (["Control", "Alt", "Shift", "Meta", "AltGraph"].includes(e.key)) return;  // espera a tecla de verdade
  let tecla = /^F([1-9]|1[0-9]|2[0-4])$/.test(e.key) ? e.key.toLowerCase()
    : /^Numpad[0-9]$/.test(e.code) ? "num" + e.code.slice(6)
    : /^Key[A-Z]$/.test(e.code) ? e.code.slice(3).toLowerCase()
    : /^Digit[0-9]$/.test(e.code) ? e.code.slice(5)
    : TECLAS_ATALHO[e.key];
  if (!tecla) return;
  const mods = [e.ctrlKey && "ctrl", e.altKey && "alt", e.shiftKey && "shift", e.metaKey && "win"].filter(Boolean);
  e.target.value = [...mods, tecla].join("+");
  e.target.dispatchEvent(new Event("input", {bubbles: true}));
});
$("link_pedidos").textContent = location.origin + "/pedidos";
$("link_studio").textContent = "http://localtest.me:" + (location.port || 80) + "/pedidos";
$("copiar_link").onclick = async () => {
  const link = $("link_studio").textContent;
  try {
    await navigator.clipboard.writeText(link);
    status("Link copiado. Agora cole no LIVE Studio com Ctrl+V.");
  } catch (e) {
    getSelection().selectAllChildren($("link_studio"));
    status("Não consegui copiar sozinho: o link ficou selecionado, aperte Ctrl+C.", true);
  }
};
$("atalho_adicionar").onclick = () => {
  $("lista_atalhos").append(linhaAtalho("", ""));
  $("lista_atalhos").lastChild.querySelector(".tecla").focus();
};
$("salvar").onclick = salvar;
$("servidor_voz").onchange = mostrarServidor;
$("testar_voz").onclick = testarVoz;
$("som_adicionar").onclick = adicionarSom;
$("presente_adicionar").onclick = adicionarPresente;
$("meta_adicionar").onclick = adicionarMeta;
$("meta_numero").onkeydown = e => { if (e.key === "Enter") adicionarMeta(); };
$("presente_nome").onkeydown = e => { if (e.key === "Enter") adicionarPresente(); };
$("recarregar").onclick = carregar;
carregar();
</script>
</body>
</html>
"""
