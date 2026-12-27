"""
Leitor de chat da live do TikTok e da Twitch em voz alta (pt-BR).

Uso:
    python leitor_chat.py seu_usuario
    (sem o @; fica guardado no config.json. Se a live não começou ou cair, ele espera e volta sozinho)

Twitch: com "twitch_canal" no config.json (ou na página), lê também o chat da Twitch, junto com o TikTok ou
    sozinho. Tudo funciona igual; para o programa, quem vem da Twitch é "twitch:fulano" (em moderadores,
    silenciados e apelidos). Bits, subs e subs de presente contam como presentes. !plataforma (ou
    LER_PLATAFORMA) liga/desliga a voz falar de onde veio a mensagem.

Comandos do chat (as respostas são faladas):
    Todo mundo:  !comandos  !mensagens  !top  !sons
                 e os comandos de som do config.json ("sons": {"ai": "ai.mp3"} -> !ai)
    Você e MODERADORES:  !mudo  !voltar  !limpar  !velocidade <-10 a 10>  !volume <0 a 100, +10 ou -10>
                         !apelido <usuário> <apelido>  !copiar <texto>
                         !voz <francisca, antonio, maria...>  !nomes  !bloquear <palavra>
                         !desbloquear <palavra>  !silenciar <nome ou usuário>  !liberar <nome ou usuário>
                         !ligar <comando>  !desligar <comando>
                         !avisos <mapa ou recorde>  !espera <segundos>  !tamanho <letras>  !fila <mensagens>
                         !esperasom <segundos>  !plataforma
    Só você:  !mod <usuário>  !desmod <usuário>
    (o que estes comandos mudam fica gravado no config.json)

Pedidos de mapas do osu! (a fila fica salva em pedidos.txt):
    Todo mundo:  !pedir <link, nome, código do set ou d + código da dificuldade>  !pedidos  !cancelar
    Você e MODERADORES:  !proximo (abre no navegador)  !remover <posição>  !fecharpedidos
                         !abrirpedidos  !zerarpedidos  !limitepedidos <número>  !porpessoa <número>
                         !filapedidos (liga/desliga a fila: desligada, cada pedido vai direto para o osu!)
                         !pedidopresente (liga/desliga: cada presente vale um !pedir)
    Atalhos de teclado (ATALHOS): cada tecla faz o mesmo que um comando no chat, sem sair do jogo.
    Vem com o Ctrl+Alt+N para o !proximo.

osu! (o tosu abre sozinho, se estiver na pasta tosu):  !np (mapa atual)  !pp  !rank  !recorde
    e avisos automáticos de mapa novo (AVISAR_MAPA) e de recorde de PP da live (AVISAR_RECORDE)

Presentes: cada presente da live pode tocar um dos sons ("presentes": {"Rose": "fah"} no config.json).
Metas de curtidas (TikTok): a cada tantas curtidas na live toca um som ("metas_curtidas": {"100": "ai"}).

Sem live: rode com o usuário "teste" e digite as mensagens do chat na janela (#presente Rose simula um presente, #curtidas 100 simula curtidas).

Configurações: pelo config.json ou pela página http://localhost:8765 (WEB_PORTA),
    que muda tudo na hora, sem reabrir o programa.
"""

# O programa fica no pacote leitor\ (nucleo, jogos, plataformas); este arquivo só abre ele.
from leitor.console import main

if __name__ == "__main__":
    main()
