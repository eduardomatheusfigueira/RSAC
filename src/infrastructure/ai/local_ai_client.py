#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Cliente de Conexão com Servidor de IA Local (OpenAI-Compatible / llama-server).
Permite executar modelos quantizados locais como Ternary Bonsai 1-bit (4B e 8B da PrismML),
Ollama, LM Studio ou qualquer servidor HTTP local que implemente a rota /v1/chat/completions.
"""

import json
import logging
from typing import Dict, Any, Optional
import requests

from src.core.domain.entities import Paper, Protocol as ProtocolEntity, Decision
from src.infrastructure.ai.response_parser import JSONResponseParser

logger: logging.Logger = logging.getLogger(__name__)


class LocalAIClient:
    """
    Cliente para inferência de modelos de IA locais compatíveis com o padrão OpenAI.
    Ideal para modelos leves de 1-bit / ternários como Ternary-Bonsai-8B e 4B da PrismML.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8080/v1",
        model_name: str = "Ternary-Bonsai-8B",
        timeout_seconds: int = 300,
    ) -> None:
        self.base_url: str = base_url.rstrip("/")
        self.model_name: str = model_name
        self.timeout_seconds: int = timeout_seconds

    def generate_json(self, prompt: str, system_instruction: str = "") -> Dict[str, Any]:
        """
        Envia uma requisição ao servidor local no endpoint /chat/completions
        e faz o parse seguro da resposta estruturada em JSON.
        """
        raw_response = self._call_chat_completions(prompt, system_instruction)
        return JSONResponseParser.parse(raw_response)

    def _call_chat_completions(self, prompt: str, system_instruction: str = "") -> str:
        """
        Executa a requisição HTTP POST para o endpoint /v1/chat/completions.
        """
        endpoint = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"},
        }

        try:
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=self.timeout_seconds)
        except requests.exceptions.ConnectionError as ce:
            raise ConnectionError(
                f"Não foi possível conectar ao servidor de IA local em '{self.base_url}'. "
                f"Certifique-se de que o servidor (llama-server, Bonsai ou Ollama) está iniciado e acessível.\n"
                f"Detalhes: {ce}"
            )
        except requests.exceptions.Timeout:
            raise TimeoutError(
                f"O servidor de IA local em '{self.base_url}' excedeu o tempo limite de {self.timeout_seconds} segundos."
            )

        if resp.status_code != 200:
            # Tentar requisição sem response_format caso o servidor local não suporte esse parâmetro específico
            if "response_format" in resp.text:
                payload.pop("response_format", None)
                resp = requests.post(endpoint, json=payload, headers=headers, timeout=self.timeout_seconds)

        if resp.status_code != 200:
            raise RuntimeError(
                f"Erro retornado pelo servidor local ({resp.status_code}): {resp.text}"
            )

        data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
            if not content:
                raise ValueError("Resposta do modelo local retornou conteúdo vazio.")
            return content
        except (KeyError, IndexError) as e:
            raise ValueError(f"Formato inesperado na resposta do servidor local: {data}. Erro: {e}")

    def analyze_screening(
        self,
        paper: Paper,
        protocol: ProtocolEntity,
    ) -> Dict[str, Any]:
        """
        Analisa um artigo para a Triagem 1 contra os critérios e objetivos do protocolo.
        Garante que modelos menores avaliem múltiplos critérios de inclusão e exclusão individualmente.
        """
        inc_crits_list = protocol.inclusion_criteria or ["Aderência temática direta aos objetivos da pesquisa"]
        exc_crits_list = protocol.exclusion_criteria or ["Fuga ao tema ou metodologia insuficiente"]

        inc_example = {c: True for c in inc_crits_list}
        exc_example = {c: False for c in exc_crits_list}

        system_instruction = (
            "Você é um assistente acadêmico sênior e metodologista rigoroso especializado em Revisões Sistemáticas da Literatura. "
            "Sua tarefa é analisar o artigo fornecido contra CADA UM dos critérios de inclusão e exclusão informados. "
            "Responda EXCLUSIVAMENTE em formato JSON com as chaves: 'decisao' ('Incluído', 'Excluído' ou 'Pendente'), "
            "'criterios_inclusao' (dicionário onde CADA critério de inclusão recebe true se atendido ou false se não atendido), "
            "'criterios_exclusao' (dicionário onde CADA critério de exclusão recebe true se incorrido ou false se não incorrido) e 'justificativa'.\n\n"
            "REGRAS LÓGICAS ESTRITAS:\n"
            "1. Avalie CADA critério de inclusão e exclusão individualmente. NUNCA resuma ou omita critérios.\n"
            "2. 'Incluído': Se e somente se TODOS os critérios de inclusão forem true E TODOS os critérios de exclusão forem false.\n"
            "3. 'Excluído': Se QUALQUER critério de inclusão for false OU se QUALQUER critério de exclusão for true.\n"
            "4. 'Pendente': Se o resumo for ausente, omisso ou insuficiente para avaliar com certeza."
        )

        prompt = f"""
        PROTOCOLO DE REVISÃO:
        Título: {protocol.title}
        Objetivo: {protocol.objective}

        CRITÉRIOS DE INCLUSÃO (Avalie cada um individualmente como true ou false):
        {json.dumps(inc_crits_list, ensure_ascii=False, indent=2)}

        CRITÉRIOS DE EXCLUSÃO (Avalie cada um individualmente como true ou false):
        {json.dumps(exc_crits_list, ensure_ascii=False, indent=2)}

        DADOS DO ARTIGO:
        Título: {paper.title}
        Resumo: {paper.abstract or 'Não informado'}
        Autores: {paper.authors}
        Ano: {paper.year}
        Fonte: {paper.source}

        ESTRUTURA JSON OBRIGATÓRIA (Preencha todos os critérios individualmente no dicionário):
        {{
          "decisao": "Incluído",
          "criterios_inclusao": {json.dumps(inc_example, ensure_ascii=False)},
          "criterios_exclusao": {json.dumps(exc_example, ensure_ascii=False)},
          "justificativa": "Justificativa técnica baseada nas evidências do título e resumo..."
        }}
        """

        return self.generate_json(prompt, system_instruction)
