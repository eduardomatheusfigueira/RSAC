"""
Utilitários de infraestrutura usados por config_app/main.py.

Contém apenas o cache LRU (usado para memoizar chamadas de IA repetidas).
"""

from src.infrastructure.utils.lru_cache import LRUCache

__all__ = [
    "LRUCache",
]
