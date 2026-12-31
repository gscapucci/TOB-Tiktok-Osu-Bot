"""
Leitor de Chat: lê o chat da sua live do TikTok, da Twitch e do YouTube em voz alta (pt-BR).

Uso:
    python leitor_chat.py           abre o app
    python leitor_chat.py teste     abre o app no modo de teste (sem live: você escreve as mensagens do chat)

Tudo é configurado no app (fica gravado no config.json): as lives, o jogo, a voz, os sons, os presentes,
as metas de curtidas, os comandos e os atalhos de teclado. A fila de pedidos também fica no app.
O programa fica no pacote leitor\\ (nucleo, jogos, plataformas e app); este arquivo só abre ele.
"""

import sys

from leitor.app.principal import main

if __name__ == "__main__":
    sys.exit(main())
