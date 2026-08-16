"""
Módulo de infraestrutura de Inteligência Artificial.

Contém apenas os utilitários efetivamente usados por config_app/main.py:
o parser de respostas JSON da IA e o gerenciador de servidores locais
(download/execução de modelos GGUF via llama.cpp).
"""

from src.infrastructure.ai.response_parser import JSONResponseParser
from src.infrastructure.ai.local_server_manager import (
    LocalServerManager,
    LocalModelDownloader,
    LocalServerDownloader,
    MODELS_INFO,
)

__all__ = [
    "JSONResponseParser",
    "LocalServerManager",
    "LocalModelDownloader",
    "LocalServerDownloader",
    "MODELS_INFO",
]
