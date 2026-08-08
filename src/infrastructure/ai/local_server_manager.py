#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Gerenciador do Servidor e Download de Modelos Locais de IA (Bonsai 1-bit / OpenAI-Compatible).
Permite iniciar/parar o processo do servidor local e realizar o download dos arquivos GGUF
com relatórios de progresso em tempo real para a interface gráfica.
"""

import os
import sys
import time
import socket
import logging
import subprocess
import threading
import urllib.request
from typing import Optional, Callable, Dict, Any

logger: logging.Logger = logging.getLogger(__name__)

MODELS_INFO = {
    "Qwen-3.5-27B": {
        "name": "Alibaba Qwen-3.5-27B (Máxima Inteligência & Raciocínio - Q4_K_M)",
        "filename": "Qwen3.5-27B-Q4_K_M.gguf",
        "url": "https://huggingface.co/unsloth/Qwen3.5-27B-GGUF/resolve/main/Qwen3.5-27B-Q4_K_M.gguf",
        "size_str": "~16.7 GB",
        "ram_str": "~6GB VRAM + ~12GB RAM (Offload)"
    },
    "Qwen-3.5-9B": {
        "name": "Alibaba Qwen-3.5-9B (Raciocínio Avançado & Multilíngue - Q4_K_M)",
        "filename": "Qwen3.5-9B-Q4_K_M.gguf",
        "url": "https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-Q4_K_M.gguf",
        "size_str": "~5.7 GB",
        "ram_str": "~6.5 GB RAM"
    },
    "Qwen-3.5-4B": {
        "name": "Alibaba Qwen-3.5-4B (Equilíbrio & Velocidade - Q4_K_M)",
        "filename": "Qwen3.5-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf",
        "size_str": "~2.7 GB",
        "ram_str": "~3.5 GB RAM"
    },
    "Llama-3.2-3B": {
        "name": "Meta Llama-3.2-3B-Instruct (Recomendado - 100% Compatível)",
        "filename": "Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "url": "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "size_str": "~2.0 GB",
        "ram_str": "~2.0 GB RAM"
    },
    "Qwen-2.5-3B": {
        "name": "Alibaba Qwen-2.5-3B-Instruct (Raciocínio & Português)",
        "filename": "qwen2.5-3b-instruct-q4_k_m.gguf",
        "url": "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf",
        "size_str": "~2.0 GB",
        "ram_str": "~2.0 GB RAM"
    },
    "DeepSeek-R1-1.5B": {
        "name": "DeepSeek-R1-Distill-Qwen-1.5B (Raciocínio Lógico Ultraleve)",
        "filename": "DeepSeek-R1-Distill-Qwen-1.5B-Q4_K_M.gguf",
        "url": "https://huggingface.co/unsloth/DeepSeek-R1-Distill-Qwen-1.5B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-1.5B-Q4_K_M.gguf",
        "size_str": "~1.1 GB",
        "ram_str": "~1.1 GB RAM"
    },
    "Phi-3.5-Mini": {
        "name": "Microsoft Phi-3.5-mini-instruct (Alta Precisão)",
        "filename": "Phi-3.5-mini-instruct-Q4_K_M.gguf",
        "url": "https://huggingface.co/bartowski/Phi-3.5-mini-instruct-GGUF/resolve/main/Phi-3.5-mini-instruct-Q4_K_M.gguf",
        "size_str": "~2.2 GB",
        "ram_str": "~2.2 GB RAM"
    },
    "Ternary-Bonsai-8B": {
        "name": "Ternary-Bonsai-8B (PrismML 1-bit / Requer fork PrismML)",
        "filename": "Ternary-Bonsai-8B-Q2_0.gguf",
        "url": "https://huggingface.co/prism-ml/Ternary-Bonsai-8B-gguf/resolve/main/Ternary-Bonsai-8B-Q2_0.gguf",
        "size_str": "~2.2 GB",
        "ram_str": "~2.2 GB RAM"
    },
    "Ternary-Bonsai-4B": {
        "name": "Ternary-Bonsai-4B (PrismML 1-bit / Requer fork PrismML)",
        "filename": "Ternary-Bonsai-4B-Q2_0.gguf",
        "url": "https://huggingface.co/prism-ml/Ternary-Bonsai-4B-gguf/resolve/main/Ternary-Bonsai-4B-Q2_0.gguf",
        "size_str": "~1.2 GB",
        "ram_str": "~1.2 GB RAM"
    }
}


class LocalModelDownloader:
    """Responsável por baixar modelos GGUF com callbacks assíncronos de progresso."""

    @staticmethod
    def get_models_dir() -> str:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "models"))
        os.makedirs(base_dir, exist_ok=True)
        return base_dir

    @staticmethod
    def get_model_path(model_key: str) -> str:
        info = MODELS_INFO.get(model_key, MODELS_INFO["Ternary-Bonsai-8B"])
        return os.path.join(LocalModelDownloader.get_models_dir(), info["filename"])

    @staticmethod
    def is_model_downloaded(model_key: str) -> bool:
        path = LocalModelDownloader.get_model_path(model_key)
        return os.path.exists(path) and os.path.getsize(path) > 10 * 1024 * 1024  # Maior que 10MB

    @staticmethod
    def download_model(
        model_key: str,
        progress_callback: Optional[Callable[[float, str, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> bool:
        """
        Baixa o modelo GGUF selecionado do Hugging Face.
        progress_callback(percent, downloaded_str, speed_str)
        """
        info = MODELS_INFO.get(model_key)
        if not info:
            raise ValueError(f"Modelo desconhecido: {model_key}")

        url = info["url"]
        dest_path = LocalModelDownloader.get_model_path(model_key)
        temp_path = dest_path + ".part"

        start_time = time.time()

        def format_bytes(size_bytes: float) -> str:
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size_bytes < 1024.0:
                    return f"{size_bytes:.1f} {unit}"
                size_bytes /= 1024.0
            return f"{size_bytes:.1f} TB"

        def reporthook(blocks_transferred, block_size, total_size):
            if cancel_check and cancel_check():
                raise InterruptedError("Download cancelado pelo usuário.")

            transferred = blocks_transferred * block_size
            elapsed = time.time() - start_time
            speed = (transferred / elapsed) if elapsed > 0 else 0
            speed_str = f"{format_bytes(speed)}/s"

            if total_size > 0:
                percent = min(100.0, (transferred / total_size) * 100)
                trans_str = f"{format_bytes(transferred)} de {format_bytes(total_size)}"
            else:
                percent = 0.0
                trans_str = format_bytes(transferred)

            if progress_callback:
                progress_callback(percent, trans_str, speed_str)

        try:
            urllib.request.urlretrieve(url, temp_path, reporthook=reporthook)
            if os.path.exists(dest_path):
                os.remove(dest_path)
            os.rename(temp_path, dest_path)
            return True
        except InterruptedError:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass
            return False
        except Exception as e:
            logger.error(f"Erro ao baixar modelo '{model_key}': {e}")
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass
class LocalServerDownloader:
    """Responsável por baixar e extrair o executável autônomo llama-server.exe para Windows."""

    DEFAULT_RELEASE_URL = "https://github.com/ggml-org/llama.cpp/releases/download/b4000/llama-b4000-bin-win-avx2-x64.zip"

    @staticmethod
    def get_bin_dir() -> str:
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        bin_dir = os.path.join(project_root, "bin")
        os.makedirs(bin_dir, exist_ok=True)
        return bin_dir

    @staticmethod
    def is_binary_installed() -> bool:
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        possible = [
            os.path.join(project_root, "bin", "llama-server.exe"),
            os.path.join(project_root, "bin", "llama-server"),
            os.path.join(project_root, "llama-server.exe"),
        ]
        return any(os.path.exists(p) for p in possible)

    @staticmethod
    def download_and_extract_server(
        url: Optional[str] = None,
        progress_callback: Optional[Callable[[float, str, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> bool:
        import zipfile
        target_url = url or LocalServerDownloader.DEFAULT_RELEASE_URL
        bin_dir = LocalServerDownloader.get_bin_dir()
        zip_path = os.path.join(bin_dir, "llama_server_win.zip")

        start_time = time.time()

        def format_bytes(size_bytes: float) -> str:
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size_bytes < 1024.0:
                    return f"{size_bytes:.1f} {unit}"
                size_bytes /= 1024.0
            return f"{size_bytes:.1f} TB"

        def reporthook(blocks_transferred, block_size, total_size):
            if cancel_check and cancel_check():
                raise InterruptedError("Download cancelado pelo usuário.")

            transferred = blocks_transferred * block_size
            elapsed = time.time() - start_time
            speed = (transferred / elapsed) if elapsed > 0 else 0
            speed_str = f"{format_bytes(speed)}/s"

            if total_size > 0:
                percent = min(100.0, (transferred / total_size) * 100)
                trans_str = f"{format_bytes(transferred)} de {format_bytes(total_size)}"
            else:
                percent = 0.0
                trans_str = format_bytes(transferred)

            if progress_callback:
                progress_callback(percent, trans_str, speed_str)

        try:
            req = urllib.request.Request(
                target_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            )
            with urllib.request.urlopen(req) as resp, open(zip_path, "wb") as out_file:
                total_size = int(resp.headers.get("Content-Length", 0))
                transferred = 0
                block_size = 64 * 1024
                blocks = 0
                while True:
                    if cancel_check and cancel_check():
                        raise InterruptedError("Download cancelado.")
                    chunk = resp.read(block_size)
                    if not chunk:
                        break
                    out_file.write(chunk)
                    transferred += len(chunk)
                    blocks += 1
                    reporthook(blocks, block_size, total_size)

            # Extrai os arquivos para bin/
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(bin_dir)

            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
            return True
        except InterruptedError:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
            return False
        except Exception as e:
            logger.error(f"Erro ao baixar executável do servidor: {e}")
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except Exception:
                    pass
            raise


class LocalServerManager:
    """Gerencia o ciclo de vida do processo local do servidor OpenAI-compatible (llama-server)."""

    def __init__(self, port: int = 8080) -> None:
        self.port: int = port
        self.process: Optional[subprocess.Popen] = None
        self.current_model: Optional[str] = None
        self._lock: threading.Lock = threading.Lock()

    def is_port_in_use(self) -> bool:
        """Verifica se a porta local 8080 já está ouvindo conexões."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            return s.connect_ex(("127.0.0.1", self.port)) == 0

    def is_server_ready(self, timeout_seconds: float = 1.5) -> bool:
        """Testa se o servidor local HTTP responde no endpoint de saúde ou modelo."""
        import requests
        try:
            resp = requests.get(f"http://127.0.0.1:{self.port}/health", timeout=timeout_seconds)
            if resp.status_code == 200:
                return True
        except Exception:
            pass

        try:
            resp = requests.get(f"http://127.0.0.1:{self.port}/v1/models", timeout=timeout_seconds)
            if resp.status_code == 200:
                return True
        except Exception:
            pass

        return self.is_port_in_use()

    def find_server_binary(self) -> Optional[str]:
        """Procura o executável do llama-server na pasta bin/ ou no PATH do sistema."""
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        possible_paths = [
            os.path.join(project_root, "bin", "llama-server.exe"),
            os.path.join(project_root, "bin", "llama-server"),
            os.path.join(project_root, "llama-server.exe"),
            os.path.join(project_root, "llama-server"),
        ]
        for p in possible_paths:
            if os.path.exists(p):
                return p

        # Verifica PATH
        for path_dir in os.environ.get("PATH", "").split(os.pathsep):
            for name in ["llama-server.exe", "llama-server"]:
                full_p = os.path.join(path_dir, name)
                if os.path.exists(full_p):
                    return full_p
        return None

    def start_server(self, model_key: str = "Llama-3.2-3B") -> bool:
        """Inicia o servidor local com o modelo selecionado em segundo plano."""
        with self._lock:
            # Se o servidor já está rodando mas com um modelo DIFERENTE, reinicia com o novo modelo
            if self.is_server_ready():
                if self.current_model == model_key:
                    logger.info(f"Servidor local já está em execução com o modelo {model_key}.")
                    return True
                logger.info(f"Trocando modelo ativo de {self.current_model} para {model_key}. Reiniciando servidor...")
                self.stop_server()
                time.sleep(1.0)

            model_path = LocalModelDownloader.get_model_path(model_key)
            if not os.path.exists(model_path):
                # Tenta modelos alternativos se o selecionado não existir
                for alt_key in ["Llama-3.2-3B", "Qwen-2.5-3B", "DeepSeek-R1-1.5B", "Ternary-Bonsai-8B"]:
                    alt_path = LocalModelDownloader.get_model_path(alt_key)
                    if os.path.exists(alt_path):
                        model_path = alt_path
                        model_key = alt_key
                        break
                else:
                    raise FileNotFoundError(
                        f"Nenhum modelo local baixado foi encontrado na pasta 'models/'.\n\n"
                        "Por favor, utilize o botão '📥 Baixar Recursos de IA' na aba 'Configuração Geral' para baixar o modelo com 1 clique."
                    )

            server_bin = self.find_server_binary()
            threads_cnt = str(min(8, os.cpu_count() or 4))
            cmd = []
            if server_bin:
                cmd = [
                    server_bin,
                    "-m", model_path,
                    "--port", str(self.port),
                    "-ngl", "99",
                    "-c", "8192",
                    "-t", threads_cnt,
                    "-b", "512",
                    "-ub", "512",
                    "--host", "127.0.0.1"
                ]
            else:
                # Verifica se o módulo Python llama_cpp está instalado antes de tentar executar
                try:
                    import llama_cpp  # noqa: F401
                    cmd = [
                        sys.executable,
                        "-m", "llama_cpp.server",
                        "--model", model_path,
                        "--port", str(self.port),
                        "-n_gpu_layers", "99",
                        "-c", "8192",
                        "-n_threads", threads_cnt,
                        "--host", "127.0.0.1"
                    ]
                except ImportError:
                    raise FileNotFoundError(
                        "O executável do servidor local ('llama-server.exe') ainda não foi baixado na pasta 'bin/'.\n\n"
                        "Por favor, utilize o botão '📥 Baixar Recursos de IA' na interface do RSAC para baixá-lo automaticamente."
                    )
            try:
                creationflags = 0
                if sys.platform == "win32":
                    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

                self.process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=creationflags
                )
                self.current_model = model_key
                logger.info(f"Processo do servidor local iniciado para '{model_key}' (PID: {self.process.pid}).")
            except Exception as e:
                logger.error(f"Não foi possível iniciar o processo do servidor local: {e}")
                raise RuntimeError(
                    f"Falha ao iniciar o servidor local: {e}\n\n"
                    "Dica: Baixe o executável 'llama-server.exe' para a pasta 'bin/'."
                )

            # Aguarda até 45 segundos pelo sinal de pronto (modelos grandes com offload como 27B demoram alguns segundos para carregar na VRAM+RAM)
            for _ in range(90):
                time.sleep(0.5)
                if self.is_server_ready():
                    return True
                if self.process and self.process.poll() is not None:
                    _, stderr = self.process.communicate()
                    err_msg = stderr.decode('utf-8', errors='ignore') if stderr else "Processo encerrou inesperadamente."
                    if "invalid type (42)" in err_msg or "failed to read tensor info" in err_msg:
                        raise RuntimeError(
                            f"O modelo '{model_key}' utiliza o formato ternário 1.58-bit (tensor tipo 42), "
                            "que requer a compilação do fork exclusivo PrismML da llama.cpp.\n\n"
                            "💡 RECOMENDAÇÃO DE 1 CLIQUE:\n"
                            "Para rodar 100% imediato no servidor padrão sem compilar nada, selecione e baixe "
                            "o modelo 'Llama-3.2-3B' (~2.0 GB - Meta) ou 'Qwen-3.5-9B' no botão '📥 Baixar Recursos de IA'."
                        )
                    raise RuntimeError(f"O servidor local encerrou com erro: {err_msg}")

            return self.is_port_in_use()

    def stop_server(self) -> None:
        """Encerra o processo do servidor local limpo."""
        with self._lock:
            if self.process:
                try:
                    self.process.terminate()
                    self.process.wait(timeout=3)
                except Exception:
                    try:
                        self.process.kill()
                    except Exception:
                        pass
                self.process = None
                logger.info("Servidor local encerrado com sucesso.")
