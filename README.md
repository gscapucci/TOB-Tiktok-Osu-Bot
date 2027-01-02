# Leitor de Chat — Manual

Programa que lê o chat da sua live do TikTok, da Twitch e do YouTube em voz alta, responde a comandos
e se conecta ao osu! (via tosu) para falar sobre o mapa, o PP e o seu perfil.

---

## Sumário

1. [Como abrir](#1-como-abrir)
2. [Como ligar e desligar as coisas](#2-como-ligar-e-desligar-as-coisas)
3. [Leitura do chat em voz alta](#3-leitura-do-chat-em-voz-alta)
4. [Comandos para todo mundo](#4-comandos-para-todo-mundo)
5. [Comandos de moderação](#5-comandos-de-moderação)
6. [Pedidos de mapas do osu!](#6-pedidos-de-mapas-do-osu)
7. [osu! ao vivo (tosu)](#7-osu-ao-vivo-tosu)
8. [Arquivos que o programa cria](#8-arquivos-que-o-programa-cria)
9. [Tabela-resumo: liga/desliga](#9-tabela-resumo-ligadesliga)
10. [Problemas comuns](#10-problemas-comuns)

---

## 1. Como abrir

1. Abra o **osu!** (se for jogar ele; o programa funciona com qualquer jogo)
2. Abra o **LeitorChat.exe** (ou o `iniciar.bat`). Na primeira vez ele pergunta o seu usuário do TikTok, os canais da
   Twitch e do YouTube e o jogo; tudo fica guardado e, das próximas vezes, ele conecta sozinho
3. **Comece a live**, antes ou depois de abrir o programa, tanto faz

O menu do lado esquerdo tem seis telas: **Ao vivo** (conexões, chat e modo de teste), **Pedidos**, **Sons e
presentes**, **Comandos e atalhos**, **Configurações** e **Ajuda** (o guia de uso; o botão **Ajuda** das outras telas abre ele
na parte certa). Só um Leitor de Chat pode ficar aberto por vez.

O programa abre o **tosu** (`tosu\tosu.exe`) sozinho, em segundo plano (sem janela), se ele ainda
não estiver aberto, e fecha ele junto no final (se foi o programa que abriu). O painel do tosu não abre no navegador; se quiser que
abra, ligue **Abrir o painel do tosu no navegador** em **Configurações**, na parte Jogo.

> Se a live ainda não começou, o programa espera e conecta sozinho quando ela começar.
> Se a conexão cair no meio da live, ele avisa pela voz e volta sozinho
> ("Voltei a ler o chat da live."). Nenhuma mensagem é lida duas vezes.
> Para fechar: feche a janela. A planilha da live é salva nessa hora.
>
> O usuário do TikTok fica em `tiktok_usuario` no `config.json`, e também dá para trocar
> em **Configurações** (depois, clique em **Conectar de novo**).

### Twitch

O programa também lê o chat da **Twitch**, sozinho ou junto com o TikTok e o YouTube (para quem faz live em
mais de um lugar ao mesmo tempo). Na primeira vez ele pergunta também o seu canal da
Twitch (o que vem depois de `twitch.tv/`); deixe vazio o que você não usa. O
canal fica em `twitch_canal` no `config.json` e também dá para trocar em **Configurações**.
Não precisa de conta, senha nem token: o programa só lê o chat.

Tudo funciona igual em todas: voz, comandos, sons, pedidos, presentes e planilha. Detalhes:

- **Quem é da Twitch** aparece para o programa como `twitch:fulano`. O `fulano` do TikTok e o
  `fulano` da Twitch são pessoas diferentes, para ninguém virar moderador criando uma conta com o
  nome de um mod da outra plataforma. Nos comandos (`!mod`, `!apelido`, `!silenciar`...), o nome
  vale para a plataforma de onde o comando veio; para outra, escreva `twitch:fulano` ou
  `tiktok:fulano`. Na lista `moderadores`, `usuarios_silenciados` e no `apelidos.txt`, os da
  Twitch ficam com `twitch:` na frente.
- **Você na Twitch** (o dono do canal) é dono do mesmo jeito que no TikTok. Os moderadores do
  canal na Twitch **não** viram moderadores do programa sozinhos: use `!mod fulano` no chat da
  Twitch.
- **Presentes na Twitch:** `Bits` (cada vez que alguém manda bits), `Sub` (sub e resub) e
  `Sub de presente` (alguém dá subs; o som toca uma vez e cada sub vale um pedido no "pedir só
  com presente"). Escolha o som de cada um na parte **Presentes**  de **Sons e presentes**, como os do TikTok.
- **De onde veio:** com mais de uma ligada, a janela mostra `[Twitch]`, `[TikTok]` ou `[YouTube]` antes de cada
  mensagem. Para a voz falar também ("Fulano, na Twitch, disse: oi"), ligue `ler_plataforma`
  no programa ou use `!plataforma` no chat.

### YouTube

O chat das lives do **YouTube** também é lido, sozinho ou junto com as outras. Coloque o `@` do seu canal (ou o link do
canal, não o de um vídeo) na primeira vez ou em **Configurações**; ele fica em `youtube_canal` no `config.json`. Não
precisa de senha nem de chave. O programa acha a live sozinho quando ela começa.

- **Quem é do YouTube** aparece como `youtube:fulano` (o `@` da pessoa), com as mesmas regras da Twitch. Os moderadores
  do canal também não viram moderadores do programa sozinhos: use `!mod fulano`.
- **Presentes no YouTube:** `Super Chat`, `Super Sticker`, `Membro` (membro novo, ou a mensagem de quem já é) e
  `Membro de presente` (o som toca uma vez e cada um vale um pedido no "pedir só com presente").
- **A live precisa ser pública e ter o chat ligado.** Live privada, não listada ou para crianças não funciona.
- As mensagens chegam uns 3 segundos depois de escritas.
- O programa lê o chat pelo site, que não é uma forma oficial. Se o YouTube mudar o site, a leitura pode parar até sair
  uma versão nova do programa.

| Arquivo | Para que serve |
|---|---|
| `LeitorChat.exe` | O programa pronto. Não precisa de Python. |
| `iniciar.bat` | Abre o programa direto pelo `leitor_chat.py`. Na primeira vez, instala sozinho o Python, as bibliotecas e o tosu que faltarem. |
| `config.json` | **Todas as configurações** (veja a [seção 2](#2-como-ligar-e-desligar-as-coisas)). O programa cria na primeira vez que abre; não vem no zip nem no Git, por isso é só seu. |
| `leitor_chat.py` | Abre o programa. O código fica na pasta `leitor`. |
| `tosu\tosu.exe` | O tosu, que lê os dados do osu! (do GitHub oficial `tosuapp/tosu`). Se não estiver na pasta, o `instalar.bat` baixa a versão mais recente; depois ele mesmo se atualiza. |
| `README.md` | Este manual. |
| `Guia de uso - Leitor de Chat.pdf` | Guia de uso passo a passo, em PDF. É o mesmo texto da tela **Ajuda** do programa. |

Arquivos para quem for mexer no código:

| Arquivo | Para que serve |
|---|---|
| `gerar_exe.bat` | Gera o `LeitorChat.exe` de novo, na pasta `dist\`. |
| `gerar_manual.bat` | Gera o guia em PDF de novo (usa o `gerar_manual.py`). O texto fica em `leitor\guia.py`, o mesmo da tela Ajuda. |
| `gerar_licencas.py` | Gera a pasta `dist\licencas\` com as licenças de tudo o que vai no zip (bibliotecas do `.exe`, Python e tosu). |
| `gerar_zip.py` | Gera o zip de distribuição em `dist\` (`python gerar_zip.py v0.1.1`), sem o `config.json` nem os dados das lives. Antes, mude a `VERSAO` em `leitor\__init__.py` e rode os outros scripts de gerar. |
| `LICENSE` | A licença do projeto (MIT). |
| `instalar.bat` | Instala o que falta: o Python 3.13 (pelo winget), as bibliotecas do `requirements.txt` e o tosu (uns 50 MB). Os outros `.bat` já chamam ele sozinhos. Se o download do tosu falhar, o chat funciona do mesmo jeito, só os recursos de osu! ficam sem resposta. |
| `requirements.txt` | Lista das bibliotecas Python e versões usadas. |

Na primeira vez, os `.bat` podem demorar alguns minutos para instalar tudo. Nas
próximas, eles só conferem (menos de 1 segundo) e já rodam. Se o Windows não
tiver o winget, o `instalar.bat` abre o site do Python para instalar à mão —
marque a opção **"Add python.exe to PATH"** na instalação.

> Extraia o zip inteiro para uma pasta antes de usar — não rode o programa de
> dentro do zip, senão ele não consegue salvar planilhas, apelidos e pedidos.

---

## 2. Como ligar e desligar as coisas

Existem **quatro jeitos**, dependendo do que você quer mudar:

### A) Durante a live, pelo chat (vale na hora)

Você (ou um moderador) digita no chat do TikTok, por exemplo `!volume 70`,
`!voz antonio`, `!desligar copiar`. Os comandos que mudam uma configuração
ficam gravados no `config.json`; os de controle da live (`!mudo`,
`!fecharpedidos`...) valem até fechar o programa. Veja a
[seção 5](#5-comandos-de-moderação). É o jeito de os moderadores mexerem de
qualquer lugar, sem precisar de nada instalado.

### B) Pelas telas do programa (vale na hora e para sempre)

Todas as opções do `config.json` estão nas telas do programa, cada uma com a explicação do que faz. Cada campo
grava sozinho quando você termina de mexer (não tem botão Salvar) e já vale na live.

### C) Configurações fixas, no `config.json` (vale para sempre)

Abra o `config.json` com o Bloco de Notas, mude o que quiser, **salve e abra o
programa de novo**. Não precisa fazer mais nada — vale tanto para o `.exe`
quanto para o `iniciar.bat`.

```json
{
  "tiktok_usuario": "seu_usuario",
  "voz": "pt-BR-FranciscaNeural",
  "velocidade": 1,
  "volume": 100,
  "ler_nome": true,
  ...
  "comandos_desativados": [],
  "avisar_mapa": true,
  "avisar_recorde": true
}
```

Regras do formato JSON:
- `true` = ligado, `false` = desligado (**tudo minúsculo**).
- Textos ficam entre aspas duplas: `"assim"`.
- Listas ficam entre colchetes: `["copiar", "top"]`.
- Uma **vírgula entre cada linha**, mas **nenhuma depois da última**.

Se o arquivo tiver um erro, o programa avisa a **linha do problema** e abre com
as configurações padrão (não fecha no meio da live). Opções com nome escrito
errado ou com valor do tipo errado também são avisadas.

Se você apagar o `config.json`, o programa cria um novo com os valores padrão.
Se faltar alguma opção (por exemplo, uma opção nova de uma versão mais nova do
programa), ele acrescenta só ela, com o valor padrão, sem mexer nas outras.

**Para atualizar o programa**, use o botão no fim do menu. Ao abrir, o programa procura uma versão nova no GitHub; quando
tem, o botão vira **Atualizar**: ele baixa em segundo plano, confere o arquivo (SHA-256) e, em **Reiniciar e atualizar**
(ou quando você fechar o programa), troca os arquivos. Da v2.4.0 para trás não tem o botão: extraia o zip da versão nova
por cima da pasta, o que continua funcionando sempre. Rodando pelo código, o botão só abre a página da versão nova.
O zip não traz o `config.json` (nem `apelidos.txt`, `pedidos.txt`, `pedidos_por_presente.json` e
`registros\`), então as suas configurações continuam as mesmas.

### D) Desligar comandos específicos

Coloque o nome do comando (sem o `!`) em `comandos_desativados`:

```json
"comandos_desativados": ["copiar", "top", "pedir"]
```

O comando desligado passa a ser **ignorado em silêncio** (nem responde, nem é
lido em voz alta) e some da lista falada pelo `!comandos`.

---

## 3. Leitura do chat em voz alta

Toda mensagem do chat é falada: **"Fulano disse: mensagem"**.

Tratamentos automáticos:
- Só são lidas as mensagens escritas depois que o programa abriu, e nenhuma é lida duas vezes (mesmo se a conexão cair e voltar)
- Links viram a palavra **"link"**
- Letras repetidas são encurtadas: "kkkkkkkk" → "kkk"
- Mensagens longas são cortadas
- Se o chat estiver rápido demais, as mensagens mais antigas são puladas para a voz não ficar atrasada
- Respostas de comandos e avisos passam na frente das mensagens do chat
- Mensagens com palavras bloqueadas não são lidas; se a palavra estiver no nome da pessoa, a voz fala "Alguém" no lugar do nome
- Pessoas silenciadas não são lidas
- Se a voz da internet falhar várias vezes seguidas, a voz avisa uma vez e a mensagem sai na voz do Windows; a da internet é tentada de novo a cada minuto

### Servidor da voz

Quem gera a voz neural. Escolha no programa (seção **Voz**) ou em `servidor_voz` no `config.json`.
O botão **Testar a voz** fala uma frase com o que está salvo.

| Servidor | Precisa de | Vozes |
|---|---|---|
| `"gratis"` (padrão) | Nada | As da lista de `voz` (Francisca, Antonio...). Falha de vez em quando: o programa tenta de novo sozinho. |
| `"piper"` | Nada (roda no seu PC, sem internet) | `faber`, `cadu` ou `jeff`, em `voz_piper`. Leve, mas um pouco robótica. |
| `"kokoro"` | Nada (roda no seu PC, sem internet) | `pf_dora` (feminina), `pm_alex` ou `pm_santa` (masculinas), em `voz_kokoro`. Soa quase tão natural quanto as da internet, mas usa bastante o processador. |
| `"azure"` | Conta e chave da Microsoft Azure (recurso de **Fala**/Speech) | As mesmas do grátis, pelo serviço oficial, que não fica falhando |
| `"google"` | Chave do Google Cloud com a "Cloud Text-to-Speech API" ativada | Qualquer uma da [lista do Google](https://cloud.google.com/text-to-speech/docs/voices), em `voz_google` |
| `"elevenlabs"` | Chave da ElevenLabs | Qualquer voz da conta (até clonada), pelo Voice ID, em `voz_elevenlabs` |
| `"openai"` | Chave da OpenAI, com crédito | `nova`, `shimmer`, `coral`, `sage`, `alloy`, `fable`, `echo`, `onyx` ou `ash`, em `voz_openai` |

O **Piper** e o **Kokoro** rodam no próprio PC: nunca dão erro de rede e não custam nada. Na primeira
vez que forem escolhidos, a voz é baixada para a pasta `vozes`, ao lado do programa (Piper: uns 60 MB
por voz; Kokoro: uns 120 MB, com todas as vozes). Enquanto baixa, as mensagens saem na voz do Windows.
O Kokoro precisa de um PC razoável: num processador antigo (testado num AMD FX-8350), ele gera a fala
mais ou menos na mesma velocidade em que ela é falada, então com o jogo pesado aberto a voz pode atrasar.
O Piper é bem mais leve (gera a fala umas 6 vezes mais rápido do que ela é falada).

Nos pagos, cada um usa a **própria conta**: a cobrança é na conta dona da chave, e todos têm uma cota grátis
por mês. As chaves ficam só no `config.json` deste PC, e o programa nunca mostra a chave salva. Se a chave
estiver errada ou o saldo acabar, a voz avisa ("Confira a chave nas configurações"), a janela mostra o motivo e
as mensagens saem na voz do Windows até a chave ser trocada. Com o Google, ElevenLabs ou OpenAI, o `!voz`
do chat não troca a voz: ela se escolhe no programa. Com o Piper e o Kokoro, o `!voz` troca entre as
vozes deles (`!voz cadu`, `!voz alex`).

| Configuração | O que faz | Padrão |
|---|---|---|
| `servidor_voz` | `"gratis"`, `"piper"`, `"kokoro"`, `"azure"`, `"google"`, `"elevenlabs"` ou `"openai"` | `"gratis"` |
| `voz_piper` | `"faber"`, `"cadu"` ou `"jeff"` | `"faber"` |
| `voz_kokoro` | `"pf_dora"`, `"pm_alex"` ou `"pm_santa"` | `"pf_dora"` |
| `chave_azure` / `regiao_azure` | Chave e região do recurso de Fala da Azure (a região aparece junto da chave, ex.: `"brazilsouth"`) | `""` / `"brazilsouth"` |
| `chave_google` / `voz_google` | Chave de API do Google Cloud e o nome da voz | `""` / `"pt-BR-Neural2-A"` |
| `chave_elevenlabs` / `voz_elevenlabs` | Chave da ElevenLabs e o Voice ID | `""` / `"JBFqnCBsd6RMkjVDRZzb"` |
| `chave_openai` / `voz_openai` | Chave da OpenAI e a voz | `""` / `"nova"` |
| `voz` | Qual voz usar: `"pt-BR-FranciscaNeural"` (feminina), `"pt-BR-ThalitaMultilingualNeural"` (feminina), `"pt-BR-AntonioNeural"` (masculina), `"pt-PT-RaquelNeural"` (Portugal, feminina), `"pt-PT-DuarteNeural"` (Portugal, masculina) ou `"windows"` (voz do Windows, funciona sem internet). Também há vozes de outros países que falam português com sotaque: `"en-US-AvaMultilingualNeural"`, `"en-US-EmmaMultilingualNeural"`, `"en-US-BrianMultilingualNeural"`, `"en-AU-WilliamMultilingualNeural"`, `"fr-FR-VivienneMultilingualNeural"`, `"fr-FR-RemyMultilingualNeural"`, `"de-DE-SeraphinaMultilingualNeural"`, `"de-DE-FlorianMultilingualNeural"`, `"it-IT-GiuseppeMultilingualNeural"` e `"ko-KR-HyunsuMultilingualNeural"`. | `"pt-BR-FranciscaNeural"` |
| `velocidade` | De `-10` (lento) a `10` (rápido) | `1` |
| `volume` | De `0` a `100` | `100` |
| `ler_nome` | `true` fala "Fulano disse:", `false` fala só a mensagem | `true` |
| `ler_plataforma` | `true` fala de onde veio: "Fulano, na Twitch, disse:" (ou "Na Twitch:", sem o nome) | `false` |
| `tamanho_maximo` | Quantos caracteres no máximo de cada mensagem | `200` |
| `fila_maxima` | Quantas mensagens podem ficar esperando para serem lidas | `15` |
| `palavras_bloqueadas` | Mensagens com essas palavras não são lidas. Ex.: `["spam", "feio"]` | `[]` |
| `usuarios_silenciados` | Usuários, sem @, que a voz não lê e cujos comandos são ignorados (os da Twitch e do YouTube com `twitch:` ou `youtube:` na frente) | `[]` |

**Durante a live:** `!mudo` / `!voltar`, `!voz`, `!velocidade`, `!volume`, `!nomes`,
`!bloquear` / `!desbloquear`, `!silenciar` / `!liberar`, `!tamanho`, `!fila` (veja a [seção 5](#5-comandos-de-moderação)).

### Apelidos

A voz pode chamar alguém por um apelido em vez do nome do TikTok. Os apelidos
ficam no arquivo `apelidos.txt`, um por linha:

```
usuario_do_tiktok = Apelido
```

Pode editar esse arquivo **durante a live** — vale na hora. Você e os
moderadores também podem dar um apelido pelo chat: `!apelido fulano Aninha`.
O público não pode escolher o próprio apelido, senão a voz falaria qualquer
coisa que alguém quisesse.

---

## 4. Comandos para todo mundo

Todo comando começa com **`!`** no início da mensagem. Maiúsculas não importam
(`!NP` = `!np`). As respostas são **faladas pela voz** (o programa não escreve
no chat do TikTok). Vários comandos têm um [atalho](#atalhos) mais curto, como `!msg`
para `!mensagens`.

| Comando | O que a voz responde | Para desligar |
|---|---|---|
| `!comandos` (ou `!ajuda`) | Lista os comandos ligados. Para você e os mods, fala os de moderação; `!comandos chat` fala os de todo mundo e `!comandos todos`, todos | `"comandos"` em `comandos_desativados` |
| `!mensagens` | "Fulano, você mandou 12 mensagens nesta live." | `"mensagens"` |
| `!top` | As 3 pessoas que mais mandaram mensagem | `"top"` |
| `!sons` | Lista os sons — veja [Sons](#sons) abaixo | `"sons"` |
| `!ai` (ou o nome de qualquer som) | Toca o som — veja [Sons](#sons) abaixo | `"ai"` |
| `!discord` (ou o nome de um comando seu) | O texto que você escreveu — veja [Comandos personalizados](#comandos-personalizados) abaixo | `"ligado": false` no comando |
| `!np` (ou `!mapa`) | Mapa atual — veja a [seção 7](#7-osu-ao-vivo-tosu) | `"np"` |
| `!pp` | PP do SS com os mods atuais — [seção 7](#7-osu-ao-vivo-tosu) | `"pp"` |
| `!rank` | Seu rank global — [seção 7](#7-osu-ao-vivo-tosu) | `"rank"` |
| `!recorde` | Recorde de PP da live — [seção 7](#7-osu-ao-vivo-tosu) | `"recorde"` |
| `!pedir` | Pede um mapa — [seção 6](#6-pedidos-de-mapas-do-osu) | `"pedir"` |
| `!pedidos` | Tamanho da fila de pedidos — [seção 6](#6-pedidos-de-mapas-do-osu) | `"pedidos"` |
| `!cancelar` | Tira da fila o próprio pedido — [seção 6](#6-pedidos-de-mapas-do-osu) | `"cancelar"` |

### Anti-spam

Cada pessoa só pode usar um comando a cada **15 segundos**. Comandos a mais
são ignorados em silêncio. Você e os moderadores não têm esse limite.

| Configuração | O que faz | Padrão |
|---|---|---|
| `espera_comando` | Segundos entre um comando e outro, por pessoa | `15` |
| `prefixo` | O símbolo que marca um comando | `"!"` |

### Comandos personalizados

Você cria comandos que falam o que você quiser: alguém escreve `!discord` e a voz responde
"Ana, o link do Discord está na bio!". Em **Comandos e atalhos**, na parte **Meus comandos**, clique em
**Criar comando...**, escreva o nome e o que a voz fala e clique em **Salvar**. Vale na hora. O botão
**Testar** fala o texto antes de salvar.

No texto dá para usar:

| No texto | Vira |
|---|---|
| `{nome}` | Quem usou o comando |
| `{texto}` | O que a pessoa escreveu depois do comando |
| `{contador}` | Quantas vezes o comando já foi usado. Continua de uma live para a outra, e dá para mudar o número em **Editar** |
| `{sorteio:sim\|não\|talvez}` | Uma das opções, sorteada na hora |

Exemplos:

| Comando | O que a voz fala | Quem usa |
|---|---|---|
| `!mortes` | `Já morri {contador} vezes.` | Você e os mods (para o chat não mudar a conta) |
| `!abraco` | `{nome} deu um abraço em {texto}!` | Todo mundo |
| `!sorte` | `{nome}, {sorteio:hoje é seu dia\|melhor nem jogar\|talvez}.` | Todo mundo |

- **Som:** o comando também pode tocar um dos [sons](#sons), antes da fala ou sozinho.
- **Quem usa:** todo mundo, ou só você e os moderadores.
- **No teclado:** funciona em [Atalhos de teclado](#atalhos-de-teclado), como qualquer comando. Bom para o `!mortes`.
- **Ligar e desligar:** a chave ao lado do comando, ou `!desligar mortes` / `!ligar mortes` no chat.
- **O nome** não pode ser o de um comando do programa nem o de um som, e tem até 20 letras. O texto, até 300.
- A espera entre comandos vale para eles também. Se o texto tem `{texto}` e a pessoa escreve uma palavra
  bloqueada, o comando é ignorado.
- No `!mudo` a voz não responde, mas o contador continua contando.

### Sons

Você cria comandos que tocam um áudio: o som **ai** toca quando alguém escreve `!ai`.
Todo mundo pode usar, e o som entra na fila da voz, então nunca toca por cima de uma fala.

Os sons ficam no `config.json`, na opção `sons`: cada item é o comando (sem o `!`), o arquivo
que ele toca, o volume dele, de `0` a `100`, e se ele está ligado (`true` ou `false`). Os arquivos
ficam na pasta `sons`, ao lado do programa.

```json
"sons": {
  "ai": {"arquivo": "ai.mp3", "volume": 100, "ligado": true},
  "banido": {"arquivo": "banido_FzWiL58.mp3", "volume": 60, "ligado": true},
  "zap": {"arquivo": "som-do-zap-zap-estourado.mp3", "volume": 40, "ligado": false}
}
```

Um som desligado continua na lista, com o arquivo e o volume, mas o chat não toca e ele sai do
`!sons`. Para ligar e desligar: a caixinha ao lado do som no programa, `!ligar zap` / `!desligar zap`
no chat, ou o `"ligado"` no `config.json`.

O volume do som é uma parte do volume geral (`volume` / `!volume`): com `100` o som sai na mesma
altura da voz, com `50` na metade. No programa, cada som tem um volume, que vale na hora
e já grava no `config.json`. O jeito antigo, só `"ai": "ai.mp3"`, ainda funciona (vale como volume
`100` e ligado), e o programa regrava no jeito novo ao abrir.

Para criar um som, tem dois jeitos:

- **Pelo programa**, em **Sons e presentes** (o mais fácil): clique em **Adicionar som**,
  escolha o arquivo (`.mp3` ou `.wav`, até 5 MB) e escreva o nome do comando. O programa copia o arquivo
  para a pasta `sons` e coloca o som no `config.json`. Vale na hora. Ali também dá para tocar,
  apagar e mudar o volume dos sons.
- **Pelo `config.json`**: coloque o arquivo na pasta `sons`, feche o programa, acrescente uma linha
  em `"sons"` e abra de novo. Dá para usar um arquivo de outra pasta com o caminho completo
  (`"C:\\Sons\\ai.mp3"`, com as barras dobradas).

O programa já vem com 7 sons, e os arquivos deles vêm na pasta `sons` do zip:

| Comando | Arquivo |
|---|---|
| `!ai` | `ai-ai-ai.mp3` |
| `!ban` e `!banido` | `banido_FzWiL58.mp3` |
| `!cano` e `!quecano` | `metal-pipe-clang.mp3` |
| `!zap` | `som-do-zap-zap-estourado.mp3` |
| `!fah` | `fahhhhhhhhhhhhhh.mp3` |

Para tirar um, apague no programa (ou a linha no `config.json`); para só desligar, desmarque a caixinha
dele no programa ou use `!desligar zap`.

O nome do comando fica só com letras, números e `_` (maiúsculas, espaços e o `!` são tirados). Um
som com o nome de um comando do programa (como `pedir`) é ignorado, e um som cujo arquivo não está
na pasta não toca: o programa avisa na janela ao abrir, e a tela **Sons e presentes** mostra quais são.

Para o chat não virar uma mesa de som, depois de um som os outros esperam **10 segundos**
(`espera_som`, ou `!esperasom 5` no chat). Os que chegarem antes são ignorados em silêncio.
A espera entre comandos de cada pessoa também vale. Você e os mods não esperam. No `!mudo`, os
sons não tocam. Para desligar um som: `!desligar ai`, ou desmarque a caixinha dele na tela **Sons e presentes**.

| Configuração | O que faz | Padrão |
|---|---|---|
| `sons` | Os comandos de som: `{"comando": {"arquivo": "ai.mp3", "volume": 100, "ligado": true}}` | os 7 sons padrão (abaixo) |
| `espera_som` | Segundos entre um som e outro, para o chat todo | `10` |

### Presentes

Um presente da live pode tocar um dos sons: por exemplo, quando alguém manda uma **Rose**, toca o
`!fah`. Dá para escolher um som diferente para cada presente.

- **Pelo programa**, em **Sons e presentes**, na parte **Presentes**: escreva o nome do presente, escolha o
  som e clique em **Adicionar**. Os presentes que já chegaram na live aparecem como sugestão ao
  clicar na caixa do nome. Ali também dá para trocar o som, testar e tirar.
- **Pelo `config.json`**, na opção `presentes`: o nome do presente e o som (sem o `!`):

```json
"presentes": {
  "Rose": "fah",
  "Finger Heart": "zap"
}
```

O nome do presente é o que aparece na janela do programa quando alguém manda um
(`[presente Rose de Fulano]`); maiúsculas e espaços tanto faz. Numa sequência de presentes (combo),
o som toca uma vez só, no começo. O som do presente não espera o `espera_som` e toca mesmo com o
som desligado (o desligado vale só para o comando do chat, então dá para ter um som que só toca com
presente). No `!mudo`, e para as pessoas silenciadas, não toca. Apagar um som pelo programa tira
também os presentes que usavam ele.

No modo de teste, `#presente Rose` (ou `Fulano: #presente Rose`) simula um presente.

| Configuração | O que faz | Padrão |
|---|---|---|
| `presentes` | Qual som cada presente toca: `{"Rose": "fah"}` | `{}` (nenhum) |

### Metas de curtidas

Só no TikTok. A cada tantas curtidas na live, toca um dos sons: com uma meta de **100**, toca nas
100, 200, 300 curtidas, e assim por diante. Dá para ter várias metas, cada uma com o seu som, por
exemplo o `!ai` a cada 100 e o `!fah` a cada 1000. Se duas baterem juntas (nas 1000 curtidas, as
duas), toca só a da maior.

- **Pelo programa**, em **Sons e presentes**, na parte **Metas de curtidas**: escreva de quantas em quantas
  curtidas, escolha o som e clique em **Adicionar**. Ali também dá para trocar o som, testar e tirar.
- **Pelo `config.json`**, na opção `metas_curtidas`: `{"100": "ai", "1000": "fah"}`.

A contagem é o total de curtidas da live, que o TikTok informa. As que a live já tinha quando o
programa conectou não tocam, e cair e voltar na mesma live não toca de novo. No `!mudo` não toca.
Apagar um som pelo programa tira também as metas que usavam ele.

No modo de teste, `#curtidas 150` simula 150 curtidas chegando.

| Configuração | O que faz | Padrão |
|---|---|---|
| `metas_curtidas` | Qual som toca a cada tantas curtidas: `{"100": "ai"}` | `{}` (nenhuma) |

---

## 5. Comandos de moderação

Só funcionam para **você** (o dono da live) e para quem estiver na lista
`moderadores` (usuários, sem @; os da Twitch e do YouTube com a plataforma na frente, como `twitch:fulano` e `youtube:fulano`). Se outra pessoa tentar, é ignorado
em silêncio. Para pôr alguém na lista, use `!mod usuario` no chat, as **Configurações** do
programa ou o `config.json`:

```json
"moderadores": ["usuario1", "usuario2"]
```

Os comandos que mudam uma configuração (coluna da direita) ficam **gravados no
`config.json`**, como se você tivesse mudado pelo programa. Os outros controlam a
live e valem até fechar o programa.

| Comando | O que faz | Configuração que muda |
|---|---|---|
| `!mudo` | Para de ler o chat (e apaga o que estava esperando). Os avisos automáticos e as respostas dos comandos do público (`!np`, `!top`...) também param, mas os pedidos de mapas (`!pedir`) continuam entrando, em silêncio. | — |
| `!voltar` | Volta a ler o chat | — |
| `!pular` | Corta a mensagem (ou o som) que a voz está falando agora e vai para a próxima (atalho **Ctrl+Alt+P**) | — |
| `!limpar` | Apaga as mensagens que estavam esperando para serem lidas | — |
| `!apelido fulano Aninha` | A voz passa a chamar o usuário `fulano` de Aninha. "Beleza, agora vou chamar fulano de Aninha." | `apelidos.txt` |
| `!copiar texto` | Copia o texto para o seu **Ctrl+C**. "Copiei a mensagem de Fulano." É só de você e dos mods, para ninguém trocar o que você copiou. | — |
| `!voz antonio` | Troca a voz: `francisca`, `thalita`, `antonio`, `raquel`, `duarte` ou `maria` (do Windows, sem internet). Com sotaque de gringo: `ava`, `emma`, `brian`, `william`, `vivienne`, `remy`, `seraphina`, `florian`, `giuseppe` ou `hyunsu`. No Piper: `faber`, `cadu` ou `jeff`; no Kokoro: `dora`, `alex` ou `santa`. Sem nome, fala a lista. | `voz` |
| `!velocidade 5` | Muda a velocidade da voz (-10 a 10) | `velocidade` |
| `!volume 70` | Muda o volume (0 a 100). `!volume +10` e `!volume -10` sobem e descem a partir do volume de agora | `volume` |
| `!nomes` | Liga/desliga o "Fulano disse:" | `ler_nome` |
| `!plataforma` | Liga/desliga a voz falar de onde veio a mensagem: "Fulano, na Twitch, disse:" | `ler_plataforma` |
| `!bloquear palavra` | Bloqueia uma palavra (a voz não repete a palavra, só aparece na janela) | `palavras_bloqueadas` |
| `!desbloquear palavra` | Desbloqueia uma palavra | `palavras_bloqueadas` |
| `!silenciar Fulano` | A voz para de ler a pessoa, o que ela já mandou sai da fila e os comandos dela são ignorados. Aceita o nome que aparece no chat ou o usuário. A voz não repete quem foi, e o silêncio não vale para você e os mods. | `usuarios_silenciados` |
| `!liberar Fulano` | Tira a pessoa dos silenciados | `usuarios_silenciados` |
| `!desligar copiar` / `!ligar copiar` | Desliga / religa um comando (nome sem o `!`). O `!ligar` e o `!desligar` não podem ser desligados pelo chat. | `comandos_desativados` |
| `!avisos mapa` / `!avisos recorde` | Liga/desliga o aviso de mapa novo ou de recorde. Só `!avisos` fala como estão. | `avisar_mapa` / `avisar_recorde` |
| `!espera 10` | Segundos que cada pessoa espera entre comandos (anti-spam) | `espera_comando` |
| `!esperasom 5` | Segundos entre um som e outro, para o chat todo — veja [Sons](#sons) | `espera_som` |
| `!tamanho 150` | Quantas letras de cada mensagem são lidas | `tamanho_maximo` |
| `!fila 10` | Quantas mensagens podem ficar esperando a voz | `fila_maxima` |
| `!proximo` | Abre o próximo pedido de mapa — [seção 6](#6-pedidos-de-mapas-do-osu) | — |
| `!remover 3` | Tira da fila o pedido da posição 3, sem abrir o mapa | — |
| `!fecharpedidos` / `!abrirpedidos` | Para / volta a aceitar pedidos | — |
| `!zerarpedidos` | Apaga a fila de pedidos | — |
| `!limitepedidos 20` | Tamanho máximo da fila de pedidos (também aceita `!limite pedidos 20`) | `pedidos_maximos` |
| `!porpessoa 2` | Quantos pedidos cada pessoa pode ter na fila (`0` = sem limite) | `pedidos_por_pessoa` |

**Só você** (o dono da live):

| Comando | O que faz | Configuração que muda |
|---|---|---|
| `!mod usuario` | Torna alguém moderador | `moderadores` |
| `!desmod usuario` | Tira alguém dos moderadores | `moderadores` |

Os moderadores não podem criar outros moderadores: assim, se um deles fizer
besteira, ele não consegue dar acesso a mais ninguém.

Pelo chat **não** dá para mudar o `prefixo` nem o `tosu_url`:
um erro de digitação no meio da live quebraria os comandos ou
a conexão com o osu!. Essas ficam em **Configurações** e no `config.json`.

Todos esses comandos também podem ser desligados em `comandos_desativados`.

### Atalhos

Os comandos mais compridos também funcionam com um nome curto. O atalho faz
exatamente o mesmo que o comando completo, e quem não pode usar o comando
também não pode usar o atalho. Desligar um comando em `comandos_desativados`
desliga os atalhos dele junto.

| Atalho | É o mesmo que | Quem pode |
|---|---|---|
| `!ajuda`, `!cmd` | `!comandos` | Todo mundo |
| `!mapa` | `!np` | Todo mundo |
| `!rec` | `!recorde` | Todo mundo |
| `!msg` | `!mensagens` | Todo mundo |
| `!ap fulano Aninha` | `!apelido fulano Aninha` | Você e mods |
| `!pula` | `!pular` | Você e mods |
| `!vel 5` | `!velocidade 5` | Você e mods |
| `!vol 70` | `!volume 70` | Você e mods |
| `!bl palavra` / `!dbl palavra` | `!bloquear` / `!desbloquear` | Você e mods |
| `!prox` (ou `!próx`, `!próximo`) | `!proximo` | Você e mods |
| `!fechar` / `!abrir` | `!fecharpedidos` / `!abrirpedidos` | Você e mods |
| `!zerar` | `!zerarpedidos` | Você e mods |
| `!limite 20` | `!limitepedidos 20` | Você e mods |

### Atalhos de teclado

Você pode pôr qualquer comando numa tecla. Apertar a tecla faz o mesmo que você mandar o comando no chat,
e funciona mesmo com o osu! na frente, sem sair do jogo. Já vêm dois:
**Ctrl+Alt+N** faz o `!proximo` e **Ctrl+Alt+P** faz o `!pular`.

Para criar, na parte **Atalhos de teclado** de **Comandos e atalhos**: clique no campo
da tecla e aperte a combinação, escolha ou escreva o comando e clique em **Adicionar**. **Tirar** apaga o atalho. No config.json, os atalhos ficam em `"atalhos"`:

```json
"atalhos": {
  "ctrl+alt+n": "proximo",
  "ctrl+alt+p": "pular",
  "ctrl+alt+m": "mudo",
  "ctrl+alt+v": "voltar",
  "ctrl+alt+l": "limpar",
  "ctrl+alt+cima": "volume +10",
  "ctrl+alt+baixo": "volume -10",
  "f13": "volume 50",
  "ctrl+alt+a": "ai"
}
```

- **O comando** pode ser qualquer um, com o que vem depois dele (`volume 50`, `volume +10`, `fechar pedidos`), e também
  um som (`ai`). Com ou sem o `!` na frente, tanto faz. O comando vale como se você tivesse mandado no
  chat, e um comando desligado também não funciona pelo atalho.
- **A tecla** pode ser sozinha (`pause`, `f13`) ou com `ctrl`, `alt`, `shift` e `win` (`ctrl+alt+n`,
  `ctrl+shift+p`). Valem as letras, os números, `f1` a `f24`, o teclado numérico (`num0` a `num9`),
  `espaco`, `enter`, `tab`, `esc`, `insert`, `delete`, `home`, `end`, `pageup`, `pagedown`, as setas
  (`cima`, `baixo`, `esquerda`, `direita`), `pause`, `scrolllock` e `printscreen`.
- O Windows entrega a tecla só para o programa, então **o jogo não a recebe**: escolha teclas que você não
  usa nele. Se outro programa já usar a tecla, a janela avisa.
- Só no Windows.

---

## 6. Pedidos de mapas do osu!

O chat pede mapas, eles entram numa fila e você abre um de cada vez.

| Comando | Quem | O que faz |
|---|---|---|
| `!pedir https://osu.ppy.sh/beatmapsets/...` | Todos | Pede pelo link |
| `!pedir Freedom Dive` | Todos | Pede pelo nome (útil porque o TikTok costuma bloquear links). A busca mostra mapas de qualquer status, ranqueados ou não |
| `!pedir 123456` | Todos | Pede pelo código do set (o número depois de `beatmapsets/` no link). `!pedir s123456` faz o mesmo |
| `!pedir d1234567` | Todos | Pede uma dificuldade específica (o número depois de `#osu/`, com `d` ou `b` na frente: `!pedir b1234567` faz o mesmo) |
| `!pedidos` | Todos | "Tem 5 pedidos na fila. O seu é o número 3." |
| `!cancelar` | Todos | Tira da fila o próprio pedido, para corrigir um pedido errado. Não espera os 15 segundos entre comandos, mas o próximo `!pedir` espera |
| `!proximo` | Você/mods | Manda o próximo no seu chat do osu! (ou abre no navegador) e fala de quem é |
| `!remover 3` | Você/mods | Tira da fila o pedido da posição 3, sem abrir o mapa |
| `!fecharpedidos` / `!abrirpedidos` | Você/mods | Para / volta a aceitar pedidos (também aceita `!fechar pedidos`) |
| `!zerarpedidos` | Você/mods | Apaga a fila inteira |
| `!limitepedidos 20` | Você/mods | Muda o tamanho máximo da fila (fica gravado) |
| `!porpessoa 2` | Você/mods | Muda quantos pedidos cada pessoa pode ter na fila; `0` = sem limite (fica gravado) |
| `!filapedidos` | Você/mods | Liga/desliga a fila. Desligada, cada pedido vai direto para o seu chat do osu!, sem a voz anunciar (fica gravado) |
| `!pedidopresente` | Você/mods | Liga/desliga o pedido por presente: cada presente vale um `!pedir` (fica gravado) |

- **No chat do osu!:** com o seu nome e a senha de IRC preenchidos (na parte **Jogo** de **Configurações**, ou
  `osu_usuario` e `osu_irc_senha` no `config.json`), o `!proximo`
  manda o pedido numa mensagem sua para você mesmo, dentro do jogo. Clicando, pedido com link abre o
  mapa direto no jogo. A senha é a de **IRC** (osu.ppy.sh → Configurações → Legacy API), não a da conta,
  e o programa nunca mostra ela (o campo fica em branco; só preencha para trocar). Se o envio falhar, o pedido abre no navegador.
  O programa entra no chat do osu! uma vez só, no primeiro pedido, e fica conectado até fechar
  (entrar a cada pedido seriam muitos logins seguidos, e o osu! pode deslogar o jogo). Se a conexão
  cair, entra de novo sozinho no próximo pedido.
- Sem isso, pedido com **link** abre a página do mapa no navegador; pedido com **nome** abre a busca do site do osu!.
- No **lazer**: baixe o mapa no site (logado) e dê dois cliques no `.osz`.
- Cada pessoa pode ter **um pedido por vez** na fila (muda com `!porpessoa 3`, ou `pedidos_por_pessoa`;
  `0` = sem limite). Você e os mods não têm esse limite. Com mais de um, o `!cancelar` tira o mais recente.
- A fila fica visível no arquivo **`pedidos.txt`**, atualizado na hora.
- **Fila na tela da live:** em **Pedidos**, clique em **Janela da fila**. Abre uma janelinha só com a fila, em letra
  grande; no **TikTok LIVE Studio** ou no **OBS**, adicione uma **captura de janela** dela. Ela mostra os 8
  próximos pedidos e se atualiza sozinha. No alto fica como pedir (no osu!, `Peça com !pedir <id/link/nome>`); troque o
  texto em **Texto da Janela da fila**. Precisa ser aberta de novo a cada vez que o programa abre.
- A fila **zera** quando o programa é fechado.
- **Sem fila** (`!filapedidos` ou `"fila_pedidos": false`): cada `!pedir` vai na hora para o seu chat do
  osu! e a voz não anuncia. Sem limite por pessoa nem de tamanho; `!fecharpedidos`, palavras bloqueadas
  e a espera entre comandos continuam valendo. Precisa do chat do osu! configurado; se o envio falhar
  (ou o chat não estiver configurado), a voz avisa e o pedido fica guardado na fila, para sair com o
  `!proximo` (o navegador não abre sozinho no meio da partida).
- **Atalho de teclado:** o **Ctrl+Alt+N** faz o mesmo que o `!proximo`, mesmo com o osu! na frente, sem
  sair do jogo. Para trocar a tecla, ou pôr `!fecharpedidos` e outros comandos em teclas também, veja
  [Atalhos de teclado](#atalhos-de-teclado).
- **Pedir só com presente** (vem desligado; `!pedidopresente`, a caixinha na tela **Pedidos**,
  ou `"pedir_com_presente": true`): cada presente que a pessoa manda vale **um pedido**.
  Numa sequência, cada presente conta (5 rosas = 5 pedidos), mas o limite por pessoa continua valendo:
  quem tem 5 pedidos e `pedidos_por_pessoa` 1 pede um, espera ser atendido e pede o próximo.
  Quem manda o primeiro presente ouve "valeu pelo presente! Agora você pode pedir um mapa";
  quem pede sem ter mandado ouve como fazer, e o `!pedidos` fala quantos a pessoa ainda pode pedir.
  Se o pedido sair da fila sem ser atendido (`!cancelar`, `!remover`, `!zerarpedidos`), a pessoa
  pode pedir de novo. Só presentes que chegam com a opção ligada contam. O que cada um ainda pode
  pedir fica no arquivo `pedidos_por_presente.json` e continua lá mesmo fechando o programa ou
  numa outra live. O pedido que ainda estava na fila quando o programa fechou também volta: a pessoa
  pode pedir de novo. Você e os mods pedem sem presente.
- **Pedidos para todo mundo** (vem desligado; `presente_geral_lives`, ou no programa): quem passa esse número
  de lives inteiras sem pedir tem os pedidos mandados para o **geral**, e qualquer um usa com o `!pedir`, mesmo
  sem ter mandado presente. A live em que o presente chegou não conta: com `2`, o presente de hoje vai para o
  geral no começo da terceira live depois desta. Fazer um pedido recomeça a contagem. Cada um gasta os seus
  antes dos do geral, e o `!pedidos` fala quantos o geral tem. Só contam lives que começam com o pedido por
  presente ligado; cair a conexão ou reabrir o programa não conta como outra live.

| Configuração | O que faz | Padrão |
|---|---|---|
| `texto_fila` | O texto em destaque na Janela da fila (vazio = o do jogo escolhido) | `""` |
| `pedidos_maximos` | Tamanho máximo da fila | `30` |
| `pedidos_por_pessoa` | Quantos pedidos cada pessoa pode ter na fila ao mesmo tempo (`0` = sem limite) | `1` |
| `fila_pedidos` | `false`: pedidos vão direto para o chat do osu!, sem fila e sem a voz anunciar | `true` |
| `pedir_com_presente` | `true`: cada presente que a pessoa manda vale um `!pedir` | `false` |
| `presente_geral_lives` | Depois de quantas lives sem a pessoa pedir os pedidos dela vão para o geral (`0` = nunca) | `0` |
| Desligar tudo | `"comandos_desativados": ["pedir", "pedidos", "cancelar", "proximo", "remover", "fecharpedidos", "abrirpedidos", "zerarpedidos"]` | — |

---

## 7. osu! ao vivo (tosu)

Precisa do **tosu** aberto junto com o osu! (stable ou lazer). O programa abre o
`tosu\tosu.exe` sozinho quando começa; se mesmo assim o tosu estiver fechado, o chat funciona normal e esses comandos respondem
"Não consegui ver o osu agora."

> Para conferir se o tosu está funcionando: abra **http://127.0.0.1:24050** no navegador.

### Comandos

| Comando | Exemplo do que a voz fala |
|---|---|
| `!np` / `!mapa` | "Agora: Rhapsody - Emerald Sword, dificuldade Paladin, 6,5 estrelas, com HD DT." |
| `!pp` | "SS com HD DT HR vale 1.773 PP. Com 98 por cento, 1.630, e com 95, 1.471." |
| `!rank` | "capucci está em número 124.519 no mundo, com 4.796 PP e 97,36 por cento de precisão." |
| `!recorde` | "O recorde da live é 513 PP em Chronostasis, com HD DT." |

O `!pp` usa os **mods selecionados no momento** — trocou os mods na lista de
músicas, o próximo `!pp` já usa os novos.

### Avisos automáticos

| Aviso | Quando acontece | O que a voz fala | Configuração |
|---|---|---|---|
| Mapa novo | Quando você **começa a jogar** um mapa diferente do anterior (não fala enquanto você só navega pela lista) | "Agora: Artista - Música, dificuldade X, 5,6 estrelas." | `avisar_mapa` |
| Recorde da live | Quando você **passa** um mapa com mais PP que qualquer jogada anterior da live (fail não conta) | "Novo recorde da live! 513 PP em Chronostasis, com HD DT." | `avisar_recorde` |

- Para desligar: `!avisos mapa` / `!avisos recorde` no chat, ou `"avisar_mapa": false` e/ou `"avisar_recorde": false`.
- Durante a live, o `!mudo` também silencia os avisos.
- O recorde **começa do zero** cada vez que o programa é aberto.

| Configuração | O que faz | Padrão |
|---|---|---|
| `tosu_url` | Endereço do tosu (só mude se mudou a porta no tosu) | `"http://127.0.0.1:24050/json/v2"` |
| `abrir_painel_tosu` | Abre o painel do tosu no navegador quando o programa abre o tosu (vale da próxima vez que o programa abrir) | `false` |
| `osu_usuario` | Seu nome no osu! (para o `!proximo` mandar no chat do osu!) | `""` |
| `osu_irc_senha` | Senha de IRC do osu! (não é a da conta). Vazio: `!proximo` abre no navegador | `""` |

---

## 8. Arquivos que o programa cria

Todos ficam na mesma pasta do programa.

| Arquivo | O que tem |
|---|---|
| `registros\live_DATA_HORA.csv` | Planilha (abre no Excel) com quem entrou na live, horário e quantas mensagens mandou. Salva sozinha a cada 5 segundos. As de mais de 7 dias são apagadas sozinhas quando o programa abre (copie para outra pasta a que quiser guardar). |
| `tosu\logs\` | Logs do tosu, um por vez que ele abre (numa live chega a 7 MB). Os de mais de 7 dias também são apagados sozinhos quando o programa abre. |
| `apelidos.txt` | Apelidos usados pela voz. Pode editar à vontade. |
| `pedidos.txt` | Fila de pedidos de mapas, atualizada na hora. |
| `pedidos_por_presente.json` | Com o pedido por presente ligado: quantos pedidos cada pessoa ainda pode fazer, contando os que estão na fila. Apagar um nome dali (com o programa fechado) tira os pedidos dela. |
| `contadores.json` | Os contadores dos seus comandos personalizados. |
| `sons\` | Os arquivos dos sons. Qual comando toca cada um fica no `config.json`, em `sons`. |

> Se a planilha estiver aberta no Excel, o programa não consegue salvar —
> feche o Excel antes de encerrar o programa para salvar a versão final.

---

## 9. Tabela-resumo: liga/desliga

Tudo o que está na coluna `config.json` também muda pelas telas do
programa. Os comandos de chat que mudam uma configuração gravam no
`config.json`.

| Funcionalidade | Durante a live (chat) | Fixo (`config.json`) |
|---|---|---|
| Ler o chat | `!mudo` / `!voltar` | — |
| Falar "Fulano disse:" | `!nomes` | `"ler_nome": true/false` |
| Falar de onde veio (TikTok/Twitch/YouTube) | `!plataforma` | `"ler_plataforma": true/false` |
| Voz | `!voz nome` | `"voz": "..."` |
| Velocidade da voz | `!velocidade N` | `"velocidade": N` |
| Volume | `!volume N` | `"volume": N` |
| Palavras bloqueadas | `!bloquear` / `!desbloquear palavra` | `"palavras_bloqueadas": [...]` |
| Pessoas silenciadas | `!silenciar` / `!liberar nome` | `"usuarios_silenciados": [...]` |
| Qualquer comando | `!desligar` / `!ligar nome` | `"comandos_desativados": ["nome"]` |
| Aceitar pedidos | `!fecharpedidos` / `!abrirpedidos` | — |
| Aviso de mapa novo | `!avisos mapa` | `"avisar_mapa": true/false` |
| Aviso de recorde | `!avisos recorde` | `"avisar_recorde": true/false` |
| Quem é moderador | `!mod` / `!desmod usuario` (só você) | `"moderadores": ["usuario"]` |
| Tempo anti-spam | `!espera N` | `"espera_comando": N` |
| Tempo entre sons | `!esperasom N` | `"espera_som": N` |
| Comandos de som, o volume e o ligado de cada um | tela **Sons e presentes** | `"sons": {"ai": {"arquivo": "ai.mp3", "volume": 100, "ligado": true}}` |
| Comandos personalizados | tela **Comandos e atalhos** | `"meus_comandos": {"discord": {"texto": "O link está na bio!", "som": "", "so_mods": false, "ligado": true}}` |
| Som de cada presente | tela **Sons e presentes** | `"presentes": {"Rose": "fah"}` |
| Som a cada tantas curtidas | tela **Sons e presentes** | `"metas_curtidas": {"100": "ai"}` |
| Tamanho das mensagens lidas | `!tamanho N` | `"tamanho_maximo": N` |
| Fila de fala | `!fila N` | `"fila_maxima": N` |
| Tamanho da fila de pedidos | `!limitepedidos N` | `"pedidos_maximos": N` |
| Pedidos por pessoa | `!porpessoa N` | `"pedidos_por_pessoa": N` |
| Pedir só com presente | `!pedidopresente` | `"pedir_com_presente": true/false` |
| Atalhos de teclado | tela **Comandos e atalhos** | `"atalhos": {"ctrl+alt+n": "proximo"}` |
| Prefixo, tosu | — | `"prefixo"`, `"tosu_url"` |

---

## 10. Problemas comuns

| Problema | Solução |
|---|---|
| "@fulano não está ao vivo agora" | Normal: o programa espera e conecta sozinho quando a live começar. |
| "Não achei a live de @fulano" | O usuário pode estar errado: troque em **Configurações** (ou `tiktok_usuario` no `config.json`) e abra o programa de novo. Quem nunca fez live também vê essa mensagem até começar a primeira. |
| O Windows diz "O Windows protegeu o computador" | Clique em **Mais informações → Executar assim mesmo** (acontece porque o programa não tem assinatura digital). |
| A voz não fala nada | Veja se alguém usou `!mudo` e se apareceu algum erro de voz na janela. Sem internet, o programa já passa sozinho para a voz do Windows. |
| A voz mudou para a do Windows sozinha | A voz da internet falhou (conexão ou serviço fora do ar). O programa tenta de novo a cada minuto e volta sozinho. Se acontece muito com o servidor grátis, dá para usar um pago com a sua chave (veja [Servidor da voz](#servidor-da-voz)). |
| "A voz da Azure (ou do Google, ElevenLabs, OpenAI) não funcionou" | A janela mostra o motivo: chave errada, região errada (Azure), sem saldo ou cota acabou, ou nome da voz errado. Corrija no programa e use **Testar a voz**. |
| `!np`/`!pp`/`!rank` respondem "Não consegui ver o osu agora" | Veja se o osu! está aberto e se http://127.0.0.1:24050 abre no navegador. Se não abrir, o tosu está fechado (ele roda sem janela): abra o `tosu\tosu.exe` ou reinicie o programa |
| Aparece "tosu não encontrado na pasta tosu" | Falta o `tosu.exe` dentro da pasta `tosu`, ao lado do programa. Extraia o zip de novo (ou rode o `instalar.bat`). O chat funciona; só os comandos do osu! não respondem. |
| Aparece "o relógio do computador está X minutos adiantado" (ou atrasado) | O programa já usa a hora da internet e funciona normal. Para acertar o Windows: Configurações → Hora e idioma → Data e hora → **Sincronizar agora**. |
| Mudei o `config.json` e nada mudou | Feche e abra o programa de novo. Veja também se apareceu um aviso de erro no `config.json` ao abrir. |
| A planilha não salvou | Feche o Excel e encerre o programa de novo. |
| Um som não toca | Veja se alguém usou `!mudo`, se o som não está desligado e se não tocou outro som há menos de 10 segundos (`espera_som`). Se a janela mostrar "não consegui abrir", o arquivo está estragado ou não é um `.mp3`/`.wav` de verdade. |
| Quero testar sem estar ao vivo | Em **Ao vivo**, clique em **Modo de teste**. O que você escrever na caixa de baixo entra como mensagem do chat (`Fulano: oi` manda como outra pessoa). |

---

## Licença

O Leitor de Chat é distribuído sob a licença [MIT](LICENSE).

O zip de distribuição leva junto programas e bibliotecas de outros autores,
cada um com a sua licença: o **tosu** (LGPL-3.0), o **TikTokLive** (AGPL-3.0
com uma exceção que permite o uso em bots de live) e as bibliotecas
empacotadas no `.exe` (em geral MIT, BSD e Apache). Os textos e os links
para o código-fonte de cada um ficam na pasta `licencas\` do zip, gerada
pelo `gerar_licencas.py`.
