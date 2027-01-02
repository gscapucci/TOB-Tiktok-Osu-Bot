"""Só um programa aberto por vez no PC, de qualquer pasta.

Com dois abertos, o chat seria lido duas vezes, um apagaria os arquivos de voz temporários do outro, e na mesma
pasta um ainda desfaria o que o outro gravou no config.json.
"""

import sys

AVISO = ("O Leitor de Chat já está aberto. Só um pode ficar aberto por vez, senão o chat "
         "seria lido duas vezes: feche o outro antes.")
_trava = None  # o Windows solta sozinho quando o programa fecha, mesmo se ele travar


def ja_aberto() -> bool:
    """Marca que o programa está aberto. Devolve True se já tinha outro."""
    global _trava
    if sys.platform != "win32" or _trava:
        return False
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    _trava = k32.CreateMutexW(None, False, "Local\\LeitorDeChat")
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def soltar():
    """O programa está fechando e vai abrir outro no lugar (a versão nova)."""
    global _trava
    if _trava:
        import ctypes
        from ctypes import wintypes
        ctypes.WinDLL("kernel32").CloseHandle(wintypes.HANDLE(_trava))
        _trava = None
