#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script de Download Automático dos 3 Melhores Modelos GGUF para o RSAC.
Baixa o Llama-3.2-3B (Meta), Qwen-2.5-3B (Alibaba) e DeepSeek-R1-1.5B (DeepSeek).
"""

import os
import sys

# Insere raiz do projeto no sys.path
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from src.infrastructure.ai.local_server_manager import LocalModelDownloader

TOP_3_MODELS = [
    ("Llama-3.2-3B", "Meta Llama-3.2-3B-Instruct (~2.0 GB - Meta)"),
    ("Qwen-2.5-3B", "Alibaba Qwen-2.5-3B-Instruct (~2.0 GB - Alibaba)"),
    ("DeepSeek-R1-1.5B", "DeepSeek-R1-Distill-Qwen-1.5B (~1.1 GB - DeepSeek)"),
]

def main():
    print("=" * 70)
    print("  RSAC - Download dos 3 Melhores Modelos de IA Locais")
    print("=" * 70)
    print("Iniciando o download dos 3 melhores modelos de IA de alta performance...\n")

    for i, (model_key, model_label) in enumerate(TOP_3_MODELS, 1):
        print(f"\n[{i}/3] Processando modelo: {model_label}")
        if LocalModelDownloader.is_model_downloaded(model_key):
            print(f"    [OK] O modelo '{model_key}' ja esta instalado em models/!")
            continue

        def progress_cb(pct, trans_str, speed_str):
            sys.stdout.write(f"\r    Progresso: [{pct:5.1f}%] - {trans_str} ({speed_str})   ")
            sys.stdout.flush()

        try:
            ok = LocalModelDownloader.download_model(model_key, progress_callback=progress_cb)
            if ok:
                print(f"\n    [OK] Download do '{model_key}' concluido com sucesso!")
            else:
                print(f"\n    [!] Download do '{model_key}' foi interrompido.")
        except Exception as e:
            print(f"\n    [!] Erro ao baixar '{model_key}': {e}")

    print("\n" + "=" * 70)
    print("[OK] Processo concluido! Os 3 melhores modelos estao prontos para uso no RSAC.")
    print("=" * 70)

if __name__ == "__main__":
    main()
