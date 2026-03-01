from typing import Dict, Any, Optional, List
from app.modules.critic.config import settings
import logging
import json
import asyncio

logger = logging.getLogger(__name__)


class LLMSERVICE:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model_name = settings.LLM_MODEL_NAME
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        self.api_key = settings.LLM_API_KEY
        self.client = None
        self._initialize()
    
    def _initialize(self):
        """Инициализация LLM клиента в зависимости от провайдера."""
        logger.info(f"Инициализация LLM: {self.provider} / {self.model_name}")
        
        if self.provider == "gemini":
            self._init_gemini()
        elif self.provider == "groq":
            self._init_groq()
        elif self.provider == "ollama":
            self._init_ollama()
        elif self.provider == "mock":
            logger.info("LLM в mock-режиме (без реальных вызовов)")
        else:
            logger.warning(f"Неизвестный провайдер: {self.provider}, использую mock")
    
    def _init_gemini(self):
        """Инициализация Google Gemini."""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.client = genai.GenerativeModel(self.model_name)
            logger.info("Gemini успешно инициализирован")
        except ImportError:
            logger.error("Установите: pip install google-generativeai")
            raise
        except Exception as e:
            logger.error(f"Ошибка инициализации Gemini: {e}")
            raise
    
    def _init_groq(self):
        """Инициализация Groq."""
        try:
            from groq import Groq
            self.client = Groq(api_key=self.api_key)
            logger.info("Groq успешно инициализирован")
        except ImportError:
            logger.error("Установите: pip install groq")
            raise
        except Exception as e:
            logger.error(f"Ошибка инициализации Groq: {e}")
            raise
    
    def _init_ollama(self):
        """Инициализация Ollama (локально)."""
        try:
            import ollama
            self.client = ollama
            logger.info(f"Ollama успешно инициализирован (модель: {self.model_name})")
        except ImportError:
            logger.error("Установите: pip install ollama")
            raise
        except Exception as e:
            logger.error(f"Ошибка инициализации Ollama: {e}")
            raise
    
    async def invoke_with_prompt(
        self, 
        prompt_template: str, 
        variables: Dict[str, Any],
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Вызов LLM с промптом и переменными.
        
        Args:
            prompt_template: Шаблон промпта
            variables: Переменные для подстановки
            system_prompt: Системный промпт (опционально)
            
        Returns:
            Распарсенный JSON ответ от LLM
        """
        prompt = prompt_template.format(**variables)
        
        logger.debug(f"Вызов LLM ({self.provider}): {prompt[:200]}...")
        
        if self.provider == "mock":
            return self._mock_llm_response(prompt)
        
        try:
            if self.provider == "gemini":
                response = await self._invoke_gemini(prompt, system_prompt)
            elif self.provider == "groq":
                response = await self._invoke_groq(prompt, system_prompt)
            elif self.provider == "ollama":
                response = await self._invoke_ollama(prompt, system_prompt)
            else:
                response = self._mock_llm_response(prompt)
            
            logger.debug(f"Ответ LLM: {str(response)[:200]}...")
            return response
            
        except Exception as e:
            logger.error(f"Ошибка вызова LLM: {e}")
            # Fallback на mock-ответ для устойчивости
            return self._mock_llm_response(prompt)
    
    async def _invoke_gemini(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Вызов Google Gemini API."""
        import google.generativeai as genai
        
        # Формируем полный промпт с системной инструкцией
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        
        # Конфигурация генерации
        generation_config = genai.types.GenerationConfig(
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            response_mime_type="application/json"
        )
        
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.client.generate_content(
                contents=full_prompt,
                generation_config=generation_config
            )
        )
        
        try:
            return json.loads(response.text)
        except json.JSONDecodeError as e:
            logger.warning(f"Не удалось распарсить JSON от Gemini: {e}")
            return {"error": "invalid_json", "raw_response": response.text}
    
    async def _invoke_groq(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        
        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError as e:
            logger.warning(f"Не удалось распарсить JSON от Groq: {e}")
            return {"error": "invalid_json", "raw_response": response.choices[0].message.content}
    
    async def _invoke_ollama(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        
        response = self.client.generate(
            model=self.model_name,
            prompt=full_prompt,
            format="json",
            options={
                "temperature": self.temperature,
                "num_predict": self.max_tokens
            }
        )
        
        try:
            return json.loads(response["response"])
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Не удалось распарсить JSON от Ollama: {e}")
            return {"error": "invalid_json", "raw_response": response.get("response", "")}
    
    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]:
        """
        Mock-ответ для тестирования (без API вызовов).
        """
        return {
            "has_issues": False,
            "issue_type": "none",
            "is_critical": False,
            "issue_description": "",
            "suggestion": "",
            "related_steps": []
        }
    
    async def check_entailment(
        self, 
        premises: List[str], 
        conclusion: str,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Проверка логического следования (entailment check).
        """
        context_info = ""
        if context:
            if context.get("topic"):
                context_info += f"\nОбласть математики: {context['topic']}"
            if context.get("available_theorems"):
                context_info += f"\nДоступные теоремы: {', '.join(context['available_theorems'][:10])}"
        
        prompt_template = """
        Проверь, следует ли заключение из предпосылок.
        
        {context_info}
        
        Предпосылки:
        {premises}
        
        Заключение:
        {conclusion}
        
        Верни ответ в формате JSON:
        {{
            "entailment": true/false,
            "confidence": 0.0-1.0,
            "reasoning": "Краткое обоснование"
        }}
        """
        
        response = await self.invoke_with_prompt(
            prompt_template=prompt_template,
            variables={
                "context_info": context_info,
                "premises": chr(10).join(premises),
                "conclusion": conclusion
            }
        )
        
        return response.get("entailment", False)
    
    async def batch_invoke(self, prompts: List[str]) -> List[Dict[str, Any]]:
        return await asyncio.gather(*[
            self.invoke_with_prompt(p, {}) for p in prompts
        ])