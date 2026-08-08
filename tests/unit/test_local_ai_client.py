#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Testes unitários para o cliente de IA local (LocalAIClient / Bonsai 1-bit / OpenAI-compatible).
"""

import json
import pytest
import requests
from unittest.mock import patch, MagicMock

from src.infrastructure.ai.local_ai_client import LocalAIClient
from src.core.domain.entities import Paper, Protocol as ProtocolEntity, Decision


def test_local_ai_client_init():
    client = LocalAIClient(base_url="http://localhost:8080/v1", model_name="Ternary-Bonsai-8B")
    assert client.base_url == "http://localhost:8080/v1"
    assert client.model_name == "Ternary-Bonsai-8B"


def test_local_ai_client_generate_json_success():
    client = LocalAIClient(base_url="http://localhost:8080/v1", model_name="Ternary-Bonsai-8B")

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps({"status": "ok", "resultado": "teste com sucesso"})
                }
            }
        ]
    }

    with patch("requests.post", return_value=mock_resp) as mock_post:
        result = client.generate_json("Meu prompt")
        assert result == {"status": "ok", "resultado": "teste com sucesso"}
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert args[0] == "http://localhost:8080/v1/chat/completions"
        assert kwargs["json"]["model"] == "Ternary-Bonsai-8B"


def test_local_ai_client_connection_error():
    client = LocalAIClient(base_url="http://localhost:9999/v1")

    with patch("requests.post", side_effect=requests.exceptions.ConnectionError("Connection refused")):
        with pytest.raises(ConnectionError) as exc_info:
            client.generate_json("Prompt")
        assert "Não foi possível conectar ao servidor de IA local" in str(exc_info.value)


def test_local_ai_client_analyze_screening():
    client = LocalAIClient(base_url="http://localhost:8080/v1", model_name="Ternary-Bonsai-4B")

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": json.dumps({
                        "decisao": "Incluído",
                        "criterios_inclusao": {"Critério 1": True},
                        "criterios_exclusao": {"Exclusão 1": False},
                        "justificativa": "Artigo plenamente alinhado ao objetivo."
                    })
                }
            }
        ]
    }

    paper = Paper(
        id="P1",
        title="Estudo Causal Bonsai",
        authors="Prism ML",
        year="2024",
        source="SciELO",
        research_type="Artigo",
        institution="USP",
        abstract="Este estudo avalia o impacto de políticas públicas usando métodos econométricos.",
        download_url="http://link",
    )
    protocol = ProtocolEntity(
        title="Revisão Causal",
        objective="Investigar causalidade",
        inclusion_criteria=["Critério 1"],
        exclusion_criteria=["Exclusão 1"],
    )

    with patch("requests.post", return_value=mock_resp):
        res = client.analyze_screening(paper, protocol)
        assert res["decisao"] == "Incluído"
        assert res["criterios_inclusao"]["Critério 1"] is True
