@echo off
chcp 65001 > nul
title Servidor Local IA - Ternary Bonsai 1-bit (PrismML)

echo ========================================================================
echo   RSAC - Inicializador do Servidor Local Ternary Bonsai 1-bit (PrismML)
echo ========================================================================
echo.

set "MODEL_PATH=models\Ternary-Bonsai-8B-Q2_0.gguf"
if not exist "%MODEL_PATH%" (
    set "MODEL_PATH=models\Ternary-Bonsai-4B-Q2_0.gguf"
)

if not exist "%MODEL_PATH%" (
    echo [!] Nenhum modelo Bonsai GGUF encontrado na pasta models/.
    echo.
    echo Deseja executar o script de download automatico do Hugging Face agora?
    echo.
    set /p RESP="[S/N] (Padrao: S): "
    if /i "%RESP%"=="N" goto :END
    python scripts\download_bonsai_models.py
    if not exist "%MODEL_PATH%" (
        echo [!] Modelo ainda nao encontrado. Baixe o modelo e tente novamente.
        pause
        goto :END
    )
)

echo [✓] Modelo selecionado: %MODEL_PATH%
echo [i] Iniciando servidor OpenAI-Compatible na porta 8080 (http://localhost:8080/v1)...
echo.

REM 1. Verifica se existe llama-server no PATH ou em bin/
if exist "bin\llama-server.exe" (
    "bin\llama-server.exe" -m "%MODEL_PATH%" --port 8080 -c 8192
    goto :END
)

where llama-server >nul 2>nul
if %ERRORLEVEL% equ 0 (
    llama-server -m "%MODEL_PATH%" --port 8080 -c 8192
    goto :END
)

REM 2. Tenta via modulo python llama_cpp.server se instalado
python -c "import llama_cpp.server" >nul 2>nul
if %ERRORLEVEL% equ 0 (
    echo [i] Executando via modulo Python llama_cpp.server...
    python -m llama_cpp.server --model "%MODEL_PATH%" --port 8080 --host 127.0.0.1
    goto :END
)

echo [!] Nao foi localizado o executavel 'llama-server.exe' nem o modulo 'llama-cpp-python'.
echo.
echo Para executar o servidor local, voce pode:
echo   Opcao A: Baixar o executavel 'llama-server.exe' (ou do repositorio PrismML-Eng/llama.cpp) para a pasta bin/
echo   Opcao B: Instalar o servidor Python com: pip install "llama-cpp-python[server]"
echo   Opcao C: Usar o Ollama / LM Studio rodando em http://localhost:8080 ou http://localhost:11434
echo.
pause

:END
