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
        Aplica arquitetura de Eliminação Ativa e Chain-of-Thought para máxima precisão em modelos simples.
        """
        inc_crits_list = protocol.inclusion_criteria or ["Aderência temática direta aos objetivos da pesquisa"]
        exc_crits_list = protocol.exclusion_criteria or ["Fuga ao tema ou metodologia insuficiente"]

        inc_example = {c: False for c in inc_crits_list}
        exc_example = {c: True for c in exc_crits_list}

        system_instruction = (
            "Você é um Revisor Acadêmico Sênior, Cético e Rigoroso em Revisões Sistemáticas da Literatura. "
            "Em revisões sistemáticas metodologicamente rigorosas, mais de 80% a 90% dos artigos são descartados na triagem por não cumprirem com exatidão cumulativa todos os requisitos ou por incorrerem em motivos de exclusão.\n\n"
            "DIRETRIZES DE JULGAMENTO (ELIMINAÇÃO ATIVA):\n"
            "1. Ceticismo Metodológico: Seu papel principal é ELIMINAR ativamente os estudos que não se enquadram com perfeição no escopo delimitado.\n"
            "2. Avaliação de Exclusão Primeiro: Verifique primeiro se o estudo incorre em QUALQUER critério de exclusão (fuga ao tema, não-empírico, tipo inadequado, sem metodologia). Se incorrer em um só, marque true para o critério e defina 'decisao': 'Excluído'.\n"
            "3. Avaliação Cumulativa de Inclusão: Para 'Incluído', o estudo DEVE atender expressamente a TODOS os critérios de inclusão (todos true) E a NENHUM critério de exclusão (todos false).\n"
            "4. Pendência: Se o resumo for omisso, insuficiente ou não permitir julgamento seguro, marque 'decisao': 'Pendente'.\n"
            "5. Responda ESTRITAMENTE em formato JSON."
        )

        prompt = f"""
        PROTOCOLO DE REVISÃO:
        Título: {protocol.title}
        Objetivo: {protocol.objective}

        CRITÉRIOS DE EXCLUSÃO (Marque true se o artigo incorre no motivo de descarte, false se limpo):
        {json.dumps(exc_crits_list, ensure_ascii=False, indent=2)}

        CRITÉRIOS DE INCLUSÃO (Marque true se o artigo atende comprovadamente, false se NÃO atende):
        {json.dumps(inc_crits_list, ensure_ascii=False, indent=2)}

        DADOS DO ARTIGO:
        Título: {paper.title}
        Resumo: {paper.abstract or 'Não informado'}
        Autores: {paper.authors}
        Ano: {paper.year}
        Fonte: {paper.source}

        ESTRUTURA JSON OBRIGATÓRIA (Siga rigorosamente a ordem para raciocinar antes de decidir):
        {{
          "analise_metodologica": "1 frase descrevendo o que o estudo realmente faz (objeto, método e população)",
          "criterios_exclusao": {json.dumps(exc_example, ensure_ascii=False)},
          "criterios_inclusao": {json.dumps(inc_example, ensure_ascii=False)},
          "decisao": "Excluído",
          "justificativa": "Justificativa técnica detalhando os motivos de inclusão, exclusão ou pendência."
        }}
        """

        return self.generate_json(prompt, system_instruction)
