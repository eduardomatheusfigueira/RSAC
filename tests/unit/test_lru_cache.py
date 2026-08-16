#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Testes unitários para a classe LRUCache.
"""

from src.infrastructure.utils.lru_cache import LRUCache


def test_lru_cache_eviction():
    cache = LRUCache[str, str](max_size=3)

    cache["key1"] = "val1"
    cache["key2"] = "val2"
    cache["key3"] = "val3"

    assert len(cache) == 3
    assert "key1" in cache

    # Acessa key1 para torná-lo o mais recentemente usado
    _ = cache["key1"]

    # Adiciona key4 -> deve despejar key2 (que é o menos recentemente usado)
    cache["key4"] = "val4"

    assert len(cache) == 3
    assert "key1" in cache
    assert "key3" in cache
    assert "key4" in cache
    assert "key2" not in cache


def test_lru_cache_dict_like_api():
    cache = LRUCache[str, int](max_size=5)

    cache.put("a", 100)
    assert cache.get("a") == 100
    assert cache.get("b", -1) == -1

    cache["b"] = 200
    assert cache["b"] == 200

    del cache["a"]
    assert "a" not in cache
    assert len(cache) == 1

    cache.clear()
    assert len(cache) == 0
