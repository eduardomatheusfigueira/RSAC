#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script para Download com Suporte a Resume do Modelo Alibaba Qwen-3.5-27B (GGUF Q4_K_M).
Modelo topo de linha para síntese complexa, raciocínio lógico avançado e extração com VRAM+RAM offload.
Tamanho: ~16.7 GB
"""

import os
import sys
import time
import urllib.request

MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models"))
os.makedirs(MODELS_DIR, exist_ok=True)

MODEL_INFO = {
    "name": "Alibaba Qwen-3.5-27B-Instruct (Q4_K_M / VRAM+RAM Offload)",
    "filename": "Qwen3.5-27B-Q4_K_M.gguf",
    "url": "https://huggingface.co/unsloth/Qwen3.5-27B-GGUF/resolve/main/Qwen3.5-27B-Q4_K_M.gguf",
    "size_str": "~16.7 GB"
}


def download_file_with_resume(url: str, dest_path: str, name: str):
    print("=" * 65)
    print(f"  RSAC - Download: {name}")
    print(f"  Arquivo destino: {dest_path}")
    print(f"  Tamanho estimado: {MODEL_INFO['size_str']}")
    print("=" * 65)

    temp_path = dest_path + ".part"
    existing_bytes = 0

    # Verifica se já está completo
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 10 * 1024 * 1024 * 1024:
        size_gb = os.path.getsize(dest_path) / (1024 * 1024 * 1024)
        print(f"-> O arquivo final ja existe ({size_gb:.2f} GB). Pulando download.")
        return True

    # Verifica se existe download parcial para continuar
    if os.path.exists(temp_path):
        existing_bytes = os.path.getsize(temp_path)
        print(f"-> Encontrado download parcial de {existing_bytes / (1024*1024):.1f} MB. Retomando...")

    headers = {"User-Agent": "Mozilla/5.0 (RSAC 27B Downloader)"}
    if existing_bytes > 0:
        headers["Range"] = f"bytes={existing_bytes}-"

    req = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=40) as response:
            status_code = getattr(response, "status", 200)
            content_range = response.headers.get("Content-Range")
            
            if existing_bytes > 0 and (status_code == 206 or content_range):
                total_size = existing_bytes + int(response.headers.get("Content-Length", 0))
                mode = "ab"
                downloaded = existing_bytes
            else:
                total_size = int(response.headers.get("Content-Length", 0))
                mode = "wb"
                downloaded = 0

            print(f"-> Conectado ao servidor! Tamanho total: {total_size / (1024*1024*1024):.2f} GB\n")

            block_size = 2 * 1024 * 1024  # 2MB chunks
            start_time = time.time()
            last_print = 0

            with open(temp_path, mode) as out_file:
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
                        speed = (downloaded - existing_bytes) / elapsed if elapsed > 0 else 0
                        speed_mb = speed / (1024 * 1024)
                        pct = (downloaded / total_size * 100) if total_size > 0 else 0
                        dl_gb = downloaded / (1024 * 1024 * 1024)
                        tot_gb = total_size / (1024 * 1024 * 1024)
                        
                        # ETA calculation
                        remaining_bytes = max(0, total_size - downloaded)
                        eta_seconds = int(remaining_bytes / speed) if speed > 0 else 0
                        eta_min = eta_seconds // 60
                        eta_sec = eta_seconds % 60
                        
                        sys.stdout.write(
                            f"\r  [{pct:5.1f}%] {dl_gb:5.2f} GB / {tot_gb:5.2f} GB | {speed_mb:5.1f} MB/s | ETA: {eta_min:02d}m{eta_sec:02d}s "
                        )
                        sys.stdout.flush()

        print("\n\n-> Download finalizado com sucesso!")
        if os.path.exists(dest_path):
            os.remove(dest_path)
        os.rename(temp_path, dest_path)
        return True

    except Exception as e:
        print(f"\n[ERRO] Ocorreu uma falha no download: {e}")
        print("Você pode executar o script novamente para continuar o download de onde parou.")
        return False


def main():
    dest = os.path.join(MODELS_DIR, MODEL_INFO["filename"])
    ok = download_file_with_resume(MODEL_INFO["url"], dest, MODEL_INFO["name"])
    if ok:
        print("\n" + "=" * 65)
        print(" [OK] Alibaba Qwen 3.5 27B instalado com sucesso!")
        print(" Para iniciar com offload de GPU+RAM, execute: Iniciar_Servidor_Qwen3.5_27B.bat")
        print("=" * 65)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
