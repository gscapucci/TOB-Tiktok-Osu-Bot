@echo off
rem Gera o LeitorChat.exe a partir do leitor_chat.py, instalando antes o que faltar.
cd /d "%~dp0"
call "%~dp0instalar.bat"
if errorlevel 1 (
    pause
    exit /b 1
)
rem O torch, o transformers e o tensorflow ficam de fora: o programa não usa, mas o PyInstaller leva se estiverem
rem instalados neste PC (o onnxruntime cita eles), e o .exe demora muito mais e fica enorme
echo Gerando o LeitorChat.exe, isso leva uns três minutos...
"%PY%" -m PyInstaller --noconfirm --onefile --collect-all TikTokLive --collect-all edge_tts --hidden-import comtypes.client --collect-data piper --collect-binaries piper --collect-all espeakng_loader --collect-data kokoro_onnx --collect-data phonemizer --exclude-module torch --exclude-module transformers --exclude-module tensorflow --distpath dist --windowed --icon "%~dp0icone.ico" --name LeitorChat --workpath build --specpath build leitor_chat.py
if errorlevel 1 goto erro
rmdir /s /q build 2>nul
echo.
echo Pronto: dist\LeitorChat.exe atualizado.
pause
exit /b 0

:erro
echo.
echo *** Deu erro ao gerar o exe.
pause
exit /b 1
