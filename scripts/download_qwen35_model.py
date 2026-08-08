#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script para Download Automático do Modelo Alibaba Qwen-3.5-9B-Instruct (GGUF Q4_K_M).
Permite rodar localmente no RSAC de forma 100% gratuita, offline e com alta precisão.
"""

import os
import sys
import time
import urllib.request

MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models"))
os.makedirs(MODELS_DIR, exist_ok=True)

MODEL_INFO = {
    "name": "Alibaba Qwen-3.5-9B-Instruct (Q4_K_M)",
    "filename": "Qwen3.5-9B-Q4_K_M.gguf",
    "url": "https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-Q4_K_M.gguf",
    "size_str": "~5.7 GB"
}


def download_file(url: str, dest_path: str, name: str):
    print(f"\n==================================================")
    print(f"  Iniciando Download: {name}")
    print(f"  Destino: {dest_path}")
    print(f"==================================================")

    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 100 * 1024 * 1024:
        size_mb = os.path.getsize(dest_path) / (1024 * 1024)
        print(f"-> O arquivo ja existe e possui {size_mb:.1f} MB. Pulando download.")
        return True

    temp_path = dest_path + ".download"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (RSAC Local AI Downloader)"})

    try:
        with urllib.request.urlopen(req, timeout=30) as response, open(temp_path, "wb") as out_file:
            total_size = int(response.headers.get("content-length", 0))
            downloaded = 0
            block_size = 1024 * 1024  # 1MB
            start_time = time.time()
            last_print = 0

            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break
                downloaded += len(buffer)
                out_file.write(buffer)

                now = time.time()
                if now - last_print >= 0.5:
                    last_print = now
                    elapsed = now - start_time
                    speed = downloaded / elapsed if elapsed > 0 else 0
                    speed_mb = speed / (1024 * 1024)
                    pct = (downloaded / total_size * 100) if total_size > 0 else 0
                    dl_mb = downloaded / (1024 * 1024)
                    tot_mb = total_size / (1024 * 1024)
                    
                    sys.stdout.write(
                        f"\r  [{pct:5.1f}%] {dl_mb:6.1f} MB / {tot_mb:6.1f} MB | {speed_mb:5.1f} MB/s"
                    )
                    sys.stdout.flush()

        print(f"\n-> Download concluido com sucesso!")
        if os.path.exists(dest_path):
            os.remove(dest_path)
        os.rename(temp_path, dest_path)
        return True

    except Exception as e:
        print(f"\n[ERRO] Falha durante o download: {e}")
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
        return False


def main():
    dest = os.path.join(MODELS_DIR, MODEL_INFO["filename"])
    ok = download_file(MODEL_INFO["url"], dest, MODEL_INFO["name"])
    if ok:
        print(f"\n[OK] Modelo Qwen 3.5 9B instalado com sucesso na pasta 'models/'!")
        print(f"Para executar, use o script 'Iniciar_Servidor_Qwen3.5.bat' ou selecione no RSAC.")
    else:
        print(f"\n[FALHA] Nao foi possivel concluir o download do modelo.")
        sys.exit(1)


if __name__ == "__main__":
    main()
