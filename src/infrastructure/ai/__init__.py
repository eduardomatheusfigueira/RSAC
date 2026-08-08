"""
Módulo de infraestrutura de Inteligência Artificial (Cliente Gemini e Parser de Resposta).
"""

from src.infrastructure.ai.response_parser import JSONResponseParser
from src.infrastructure.ai.gemini_client import GeminiClient
from src.infrastructure.ai.local_ai_client import LocalAIClient
from src.infrastructure.ai.local_server_manager import (
    LocalServerManager,
    LocalModelDownloader,
    LocalServerDownloader,
    MODELS_INFO,
)

__all__ = [
    "JSONResponseParser",
    "GeminiClient",
    "LocalAIClient",
    "LocalServerManager",
    "LocalModelDownloader",
    "LocalServerDownloader",
    "MODELS_INFO",
]
