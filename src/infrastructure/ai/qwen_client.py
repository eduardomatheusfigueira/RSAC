#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Cliente de Conexão com a API Alibaba Qwen (Qwen 3.8 / DashScope Model Studio / OpenAI-Compatible).
Implementa a porta AIClient com suporte a rotação de múltiplas chaves de API,
resiliência com fallback de modelos (qwen3.8-max, qwen-plus, qwen-turbo) e endpoints regionais.
"""

import json
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.core.domain.entities import Paper, Protocol as ProtocolEntity, Decision
from src.core.domain.exceptions import QuotaExhaustedException, ModelUnavailableException
from src.infrastructure.ai.response_parser import JSONResponseParser

logger: logging.Logger = logging.getLogger(__name__)

QWEN_REGIONS = {
    "intl": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    "us": "https://dashscope-us.aliyuncs.com/compatible-mode/v1",
    "cn": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "openrouter": "https://openrouter.ai/api/v1",
}

DEFAULT_QWEN_BASE_URL = QWEN_REGIONS["intl"]
DEFAULT_QWEN_MODEL = "qwen3.8-max"


@dataclass
class QwenKeyState:
    """Estado individual de uma chave de API do Qwen/DashScope para controle de rotação."""
    key: str
    is_exhausted: bool = False
    failures: int = 0


class QwenClient:
    """
    Cliente robusto para interação com a API do Alibaba Qwen (DashScope / OpenAI-Compatible).
    Gerencia rotação de múltiplas chaves, retentativas e compatibilidade com Qwen3.8-Max.
    """

    FALLBACK_MODELS = ("qwen3.8-max", "qwen-plus", "qwen-turbo", "qwen-max", "qwen-2.5-72b-instruct")

    def __init__(
        self,
        api_keys: List[str],
        base_url: str = DEFAULT_QWEN_BASE_URL,
        primary_model: str = DEFAULT_QWEN_MODEL,
        timeout_seconds: int = 300,
    ) -> None:
        if not api_keys:
            raise ValueError("Ao menos uma chave de API do Qwen/DashScope deve ser fornecida.")
        self._key_states: List[QwenKeyState] = [QwenKeyState(key=k.strip()) for k in api_keys if k.strip()]
        if not self._key_states:
            raise ValueError("Nenhuma chave de API válida encontrada para o Qwen.")
        self._current_idx: int = 0
        self.base_url: str = base_url.rstrip("/")
        self.primary_model: str = primary_model
        self.timeout_seconds: int = timeout_seconds

    def _get_available_keys(self) -> List[QwenKeyState]:
        """Retorna lista de chaves que ainda não atingiram a cota nesta sessão."""
        return [k for k in self._key_states if not k.is_exhausted]

    def _rotate_key(self) -> QwenKeyState:
        """Rotaciona circularmente para a próxima chave de API disponível."""
        available = self._get_available_keys()
        if not available:
            # Reseta estado de esgotamento caso todas tenham sido marcadas como esgotadas
            for k in self._key_states:
                k.is_exhausted = False
            available = self._key_states

        self._current_idx = (self._current_idx + 1) % len(self._key_states)
        return self._key_states[self._current_idx]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=20),
        retry=retry_if_exception_type(ModelUnavailableException),
        reraise=True,
    )
    def generate_json(self, prompt: str, system_instruction: str = "") -> Dict[str, Any]:
        """
        Gera uma resposta estruturada em JSON enviando o prompt para a API do Qwen.
        Executa rotação de chaves e fallback de modelos se necessário.
        """
        key_state = self._rotate_key()
        models = [self.primary_model] + [m for m in self.FALLBACK_MODELS if m != self.primary_model]

        last_error: Optional[Exception] = None

        for model in models:
            try:
                raw_response = self._call_api(key_state.key, model, prompt, system_instruction)
                return JSONResponseParser.parse(raw_response)
            except QuotaExhaustedException:
                key_state.is_exhausted = True
                available = self._get_available_keys()
                if not available:
                    raise QuotaExhaustedException("Todas as chaves de API do Qwen atingiram o limite de cota.")
                key_state = self._rotate_key()
            except ModelUnavailableException as e:
                logger.warning(f"Modelo Qwen '{model}' indisponível, tentando próximo fallback...")
                last_error = e
                continue
            except Exception as e:
                logger.error(f"Erro ao chamar a API do Qwen com o modelo '{model}': {e}")
                last_error = e
                continue

        if last_error:
            raise last_error
        raise RuntimeError("Falha em todas as tentativas de chamada à API do Qwen.")

    def _call_api(self, api_key: str, model: str, prompt: str, system_instruction: str = "") -> str:
        """Executa a requisição HTTP POST para o endpoint REST /chat/completions do Qwen/DashScope."""
        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"},
        }

        try:
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=self.timeout_seconds)
        except requests.exceptions.Timeout:
            raise TimeoutError(f"A API do Qwen em '{self.base_url}' excedeu o tempo limite ({self.timeout_seconds}s).")
        except requests.exceptions.ConnectionError as ce:
            raise ConnectionError(f"Não foi possível conectar ao endpoint do Qwen em '{self.base_url}': {ce}")

        if resp.status_code == 429 or "RESOURCE_EXHAUSTED" in resp.text or "quota_exceeded" in resp.text.lower() or "rate_limit" in resp.text.lower():
            logger.warning(f"Cota de requisições excedida (HTTP {resp.status_code}) para o Qwen. Marcando chave como exaurida.")
            raise QuotaExhaustedException(f"Cota atingida no Qwen: {resp.text}")

        if resp.status_code in (503, 502, 504) or "UNAVAILABLE" in resp.text:
            logger.warning(f"Serviço Qwen temporariamente indisponível ({resp.status_code}).")
            raise ModelUnavailableException(model)

        # Fallback sem response_format caso o endpoint específico ou agregador rejeite o parâmetro
        if resp.status_code != 200 and "response_format" in resp.text:
            payload.pop("response_format", None)
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=self.timeout_seconds)

        if resp.status_code != 200:
            raise RuntimeError(f"Erro retornado pela API do Qwen ({resp.status_code}): {resp.text}")

        data = resp.json()
        try:
            content = data["choices"][0]["message"]["content"]
            if not content:
                raise ValueError("A API do Qwen retornou conteúdo vazio.")
            return content
        except (KeyError, IndexError) as e:
            raise ValueError(f"Formato inesperado na resposta da API do Qwen: {data}. Erro: {e}")

    def analyze_screening(
        self,
        paper: Paper,
        protocol: ProtocolEntity,
    ) -> Dict[str, Any]:
        """
        Analisa um artigo para a Triagem 1 contra os critérios e objetivos do protocolo usando o Qwen.
        Aplica raciocínio de Eliminação Ativa e Chain-of-Thought para máxima fidelidade.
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
            "5. Responda ESTRITAMENTE em formato JSON estruturado."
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
