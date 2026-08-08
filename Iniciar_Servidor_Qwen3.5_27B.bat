@echo off
chcp 65001 > nul
title Servidor Local IA - Alibaba Qwen 3.5 27B (VRAM + RAM Offload)

echo ========================================================================
echo   RSAC - Inicializador do Servidor Local Alibaba Qwen 3.5 27B
echo   Modo Offload Hibrido: VRAM (GPU) + RAM (32GB)
echo ========================================================================
echo.

set "MODEL_PATH=models\Qwen3.5-27B-Q4_K_M.gguf"

if not exist "%MODEL_PATH%" (
    echo [!] Modelo Qwen 3.5 27B GGUF nao encontrado na pasta models/.
    echo.
    echo Deseja executar o script de download automatico do Hugging Face (~16.7 GB) agora?
    echo (Possui suporte a retomar download caso seja interrompido)
    echo.
    set /p RESP="[S/N] (Padrao: S): "
    if /i "%RESP%"=="N" goto :END
    python scripts\download_qwen35_27b_model.py
    if not exist "%MODEL_PATH%" (
        echo [!] Modelo ainda nao encontrado. Baixe o modelo e tente novamente.
        pause
        goto :END
    )
)

echo [✓] Modelo selecionado: %MODEL_PATH%
echo [i] Carregando camadas na GPU (VRAM) e descarregando restante na RAM...
echo [i] Iniciando servidor OpenAI-Compatible na porta 8080 (http://localhost:8080/v1)...
echo.

REM 1. Executa com llama-server.exe usando -ngl 99 (offload total de camadas possiveis para GPU e resto em RAM)
if exist "bin\llama-server.exe" (
    "bin\llama-server.exe" -m "%MODEL_PATH%" --port 8080 -ngl 99 -c 8192 -t 8 -b 512 -ub 512
    goto :END
)

where llama-server >nul 2>nul
if %ERRORLEVEL% equ 0 (
    llama-server -m "%MODEL_PATH%" --port 8080 -ngl 99 -c 8192 -t 8 -b 512 -ub 512
    goto :END
)

echo [!] Executavel 'bin\llama-server.exe' nao encontrado.
echo Voce pode baixar o servidor com 1 clique pela interface grafica do RSAC (Configuracoes de IA).
echo.
pause

:END
