#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script de Download Automático dos Modelos Ternary Bonsai 1-bit (PrismML) do Hugging Face.
Baixa os arquivos GGUF (4B e 8B com quantização Q2_0) diretamente para a pasta models/.
"""

import os
import sys
import time
import urllib.request

MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models"))

BONSAI_MODELS = {
    "1": {
        "name": "Ternary-Bonsai-8B (Recomendado - Melhor Qualidade)",
        "filename": "Ternary-Bonsai-8B-Q2_0.gguf",
        "url": "https://huggingface.co/prism-ml/Ternary-Bonsai-8B-gguf/resolve/main/Ternary-Bonsai-8B-Q2_0.gguf",
        "size_approx": "~2.2 GB",
        "vram_ram": "~2.2 GB RAM"
    },
    "2": {
        "name": "Ternary-Bonsai-4B (Mais Rápido / Ultraleve)",
        "filename": "Ternary-Bonsai-4B-Q2_0.gguf",
        "url": "https://huggingface.co/prism-ml/Ternary-Bonsai-4B-gguf/resolve/main/Ternary-Bonsai-4B-Q2_0.gguf",
        "size_approx": "~1.2 GB",
        "vram_ram": "~1.2 GB RAM"
    }
}


def format_bytes(size: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


def download_with_progress(url: str, dest_path: str) -> bool:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    temp_path = dest_path + ".part"

    print(f"\n[+] Iniciando download:")
    print(f"    Origem : {url}")
    print(f"    Destino: {dest_path}\n")

    start_time = time.time()

    def report_progress(blocks_transferred, block_size, total_size):
        transferred = blocks_transferred * block_size
        elapsed = time.time() - start_time
        speed = (transferred / elapsed) if elapsed > 0 else 0
        speed_str = f"{format_bytes(speed)}/s"

        if total_size > 0:
            percent = min(100.0, (transferred / total_size) * 100)
            trans_str = format_bytes(transferred)
            total_str = format_bytes(total_size)
            sys.stdout.write(f"\r    Progresso: [{percent:5.1f}%] - {trans_str} de {total_str} ({speed_str})   ")
        else:
            trans_str = format_bytes(transferred)
            sys.stdout.write(f"\r    Baixado: {trans_str} ({speed_str})   ")
        sys.stdout.flush()

    try:
        urllib.request.urlretrieve(url, temp_path, reporthook=report_progress)
        if os.path.exists(dest_path):
            os.remove(dest_path)
        os.rename(temp_path, dest_path)
        print(f"\n\n[✓] Download concluído com sucesso!")
        print(f"[✓] Arquivo salvo em: {dest_path}\n")
        return True
    except Exception as e:
        print(f"\n\n[!] Erro durante o download: {e}")
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
        return False


def main():
    print("=" * 70)
    print("   RSAC - Gerenciador de Download dos Modelos Ternary Bonsai (PrismML)")
    print("=" * 70)
    print("Os modelos Ternary Bonsai utilizam quantização ternária de 1.58 bits,")
    print("permitindo rodar localmente com consumo mínimo de memória RAM/VRAM.\n")

    print("Escolha o modelo que deseja baixar:")
    print(" [1] Ternary-Bonsai-8B-Q2_0.gguf (~2.2 GB - Maior precisão para triagem)")
    print(" [2] Ternary-Bonsai-4B-Q2_0.gguf (~1.2 GB - Ultrarrápido / Menor consumo)")
    print(" [3] Baixar Ambos os Modelos (4B e 8B)")
    print(" [0] Cancelar\n")

    choice = input("Opção desejada (padrão [1]): ").strip() or "1"

    if choice == "0":
        print("Operação cancelada.")
        return

    to_download = []
    if choice == "1":
        to_download.append(BONSAI_MODELS["1"])
    elif choice == "2":
        to_download.append(BONSAI_MODELS["2"])
    elif choice == "3":
        to_download.append(BONSAI_MODELS["1"])
        to_download.append(BONSAI_MODELS["2"])
    else:
        print("Opção inválida.")
        return

    for item in to_download:
        dest_file = os.path.join(MODELS_DIR, item["filename"])
        if os.path.exists(dest_file):
            print(f"\n[i] O arquivo '{item['filename']}' já existe em models/.")
            overwrite = input("    Deseja baixar novamente e sobrescrever? (s/N): ").strip().lower()
            if overwrite not in ['s', 'sim', 'y', 'yes']:
                continue
        download_with_progress(item["url"], dest_file)

    print("\n" + "=" * 70)
    print("Instruções para Iniciar o Servidor Local:")
    print("1. Para iniciar o servidor local com o modelo Bonsai, execute:")
    print("   Iniciar_Servidor_Bonsai.bat")
    print("2. No configurador RSAC (aba 'Configuração Geral'):")
    print("   • Selecione o provedor: 'Local Bonsai 1-bit / OpenAI-Compatible'")
    print("   • Clique em 'Testar Conexão com IA'")
    print("=" * 70)
    input("\nPressione ENTER para fechar...")


if __name__ == "__main__":
    main()
