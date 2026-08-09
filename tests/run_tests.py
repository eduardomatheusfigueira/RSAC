#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script de verificação e validação da arquitetura e dos clientes de IA.
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# Ensure project root is in sys.path
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from src.infrastructure.ai.local_ai_client import LocalAIClient
from src.infrastructure.ai.gemini_client import GeminiClient
from src.infrastructure.ai.qwen_client import QwenClient, DEFAULT_QWEN_BASE_URL, DEFAULT_QWEN_MODEL
from src.core.domain.entities import Paper, Protocol as ProtocolEntity, Decision
from src.app.container import Container
from src.core.services.screening_service import ScreeningService


class TestLocalAIClient(unittest.TestCase):
    def test_local_ai_client_init(self):
        client = LocalAIClient(base_url="http://localhost:8080/v1", model_name="Ternary-Bonsai-8B")
        self.assertEqual(client.base_url, "http://localhost:8080/v1")
        self.assertEqual(client.model_name, "Ternary-Bonsai-8B")

    def test_local_ai_client_generate_json(self):
        client = LocalAIClient(base_url="http://localhost:8080/v1", model_name="Ternary-Bonsai-8B")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"status": "ok", "resultado": "teste"}'
                    }
                }
            ]
        }
        with patch("requests.post", return_value=mock_resp):
            res = client.generate_json("Prompt")
            self.assertEqual(res, {"status": "ok", "resultado": "teste"})

    def test_json_parser_repair_truncated(self):
        from src.infrastructure.ai.response_parser import JSONResponseParser
        truncated_json = '{"protocolo": {"titulo": "Revisao Sistemática sobre IA em Saude", "objetivo": "Analisar a literatura existente e responder as questoes'
        parsed = JSONResponseParser.parse(truncated_json)
        self.assertIn("protocolo", parsed)
        self.assertIn("titulo", parsed["protocolo"])

    def test_local_ai_client_screening(self):
        client = LocalAIClient(base_url="http://localhost:8080/v1", model_name="Ternary-Bonsai-4B")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"decisao": "Incluído", "criterios_inclusao": {"Crit 1": true}, "criterios_exclusao": {}, "justificativa": "Aprovado"}'
                    }
                }
            ]
        }

        paper = Paper(
            id="P1",
            title="Estudo Causal",
            authors="Autor A",
            year="2024",
            source="PubMed",
            research_type="Artigo",
            institution="USP",
            abstract="Estudo empírico sobre inferência causal em políticas públicas.",
            download_url="http://link",
        )
        protocol = ProtocolEntity(title="P", objective="O", inclusion_criteria=["Crit 1"])

        with patch("requests.post", return_value=mock_resp):
            res = client.analyze_screening(paper, protocol)
            self.assertEqual(res["decisao"], "Incluído")
            self.assertTrue(res["criterios_inclusao"]["Crit 1"])


class TestQwenClient(unittest.TestCase):
    def test_qwen_client_init(self):
        client = QwenClient(
            api_keys=["sk-test1", "sk-test2"],
            base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            primary_model="qwen3.8-max"
        )
        self.assertEqual(client.base_url, "https://dashscope-intl.aliyuncs.com/compatible-mode/v1")
        self.assertEqual(client.primary_model, "qwen3.8-max")
        self.assertEqual(len(client._key_states), 2)

    def test_qwen_client_generate_json(self):
        client = QwenClient(api_keys=["sk-test1"], primary_model="qwen3.8-max")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"status": "sucesso", "modelo": "qwen3.8-max"}'
                    }
                }
            ]
        }
        with patch("requests.post", return_value=mock_resp) as mock_post:
            res = client.generate_json("Teste de prompt", system_instruction="Instrucao")
            self.assertEqual(res, {"status": "sucesso", "modelo": "qwen3.8-max"})
            mock_post.assert_called_once()
            call_kwargs = mock_post.call_args[1]
            self.assertEqual(call_kwargs["headers"]["Authorization"], "Bearer sk-test1")
            self.assertEqual(call_kwargs["json"]["model"], "qwen3.8-max")

    def test_qwen_client_screening(self):
        client = QwenClient(api_keys=["sk-test1"], primary_model="qwen3.8-max")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": '{"analise_metodologica": "Estudo empírico", "criterios_exclusao": {"Fuga": false}, "criterios_inclusao": {"Aderência": true}, "decisao": "Incluído", "justificativa": "Dentro do escopo"}'
                    }
                }
            ]
        }
        paper = Paper(
            id="P1",
            title="Qwen 3.8 em Revisão Sistemática",
            authors="Alibaba",
            year="2026",
            source="arXiv",
            research_type="Artigo",
            institution="Alibaba Cloud",
            abstract="Avaliação empírica do Qwen3.8-Max em triagem sistemática.",
            download_url="http://link",
        )
        protocol = ProtocolEntity(title="P", objective="O", inclusion_criteria=["Aderência"], exclusion_criteria=["Fuga"])

        with patch("requests.post", return_value=mock_resp):
            res = client.analyze_screening(paper, protocol)
            self.assertEqual(res["decisao"], "Incluído")
            self.assertTrue(res["criterios_inclusao"]["Aderência"])
            self.assertFalse(res["criterios_exclusao"]["Fuga"])

    def test_container_with_qwen(self):
        container = Container(
            ai_provider="qwen",
            qwen_keys=["sk-test1234"],
            qwen_model="qwen3.8-max",
            json_db_path="test_session.json"
        )
        self.assertIsNotNone(container.qwen_client)
        self.assertEqual(container.ai_client, container.qwen_client)
        self.assertEqual(container.qwen_client.primary_model, "qwen3.8-max")


class TestScreeningGuardrail(unittest.TestCase):
    def test_guardrail_prevents_false_inclusion(self):
        mock_client = MagicMock()
        mock_client.analyze_screening.return_value = {
            "decisao": "Incluído",  # Hallucinação
            "criterios_inclusao": {"Crit 1": True},
            "criterios_exclusao": {"Fuga de escopo": True},  # Incorreu em exclusão
            "justificativa": "Tema diferente"
        }
        service = ScreeningService(ai_client=mock_client)
        paper = Paper(
            id="P1",
            title="Estudo Fora do Escopo",
            authors="Autor B",
            year="2024",
            source="PubMed",
            research_type="Artigo",
            institution="UFMG",
            abstract="Estudo puramente conceitual e financeiro sobre criptomoedas sem metodologia empírica.",
            download_url="http://link",
        )
        protocol = ProtocolEntity(
            title="P",
            objective="O",
            inclusion_criteria=["Crit 1"],
            exclusion_criteria=["Fuga de escopo"],
        )

        screened = service.screen_paper_sync(paper, protocol)
        # O guardrail algorítmico deve garantir a decisão EXCLUDED
        self.assertEqual(screened.decision, Decision.EXCLUDED)
        self.assertTrue(screened.exclusion_criteria["Fuga de escopo"])


if __name__ == "__main__":
    unittest.main()



