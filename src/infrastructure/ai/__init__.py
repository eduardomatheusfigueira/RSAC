"""
Módulo de infraestrutura de Inteligência Artificial (Cliente Gemini e Parser de Resposta).
"""

from src.infrastructure.ai.response_parser import JSONResponseParser
from src.infrastructure.ai.gemini_client import GeminiClient
from src.infrastructure.ai.local_ai_client import LocalAIClient
from src.infrastructure.ai.qwen_client import (
    QwenClient,
    QwenKeyState,
    DEFAULT_QWEN_BASE_URL,
    DEFAULT_QWEN_MODEL,
    QWEN_REGIONS,
)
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
    "QwenClient",
    "QwenKeyState",
    "DEFAULT_QWEN_BASE_URL",
    "DEFAULT_QWEN_MODEL",
    "QWEN_REGIONS",
    "LocalServerManager",
    "LocalModelDownloader",
    "LocalServerDownloader",
    "MODELS_INFO",
]

