from typing import Dict, Any, Optional, List
from app.modules.critic.config import settings
import logging
import json

logger = logging.getLogger(__name__)


class LLMSERVICE:
    def __init__(self):
        self.model_name = settings.LLM_MODEL_NAME
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        self.client = None
        self._initialize()
    
    def _initialize(self):
        logger.info(f"LLM Service initialized with model: {self.model_name}")
    
    def invoke_with_prompt(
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
        
        logger.debug(f"Вызов LLM с промптом: {prompt[:200]}...")
        
        #тут пока ничего нет, так как не определена модель, потом нормальную реализацию зафигачим
        return self._mock_llm_response(prompt)
    
    def _mock_llm_response(self, prompt: str) -> Dict[str, Any]: 
        #чисто заглушка, так как мы пока не определились с моделью, так то тут должно быть обращение к API модели 
        return {
            "has_issues": False,
            "issue_type": "none",
            "issue_description": "",
            "suggestion": ""
        }
    
    async def check_entailment(
        self, 
        premises: List[str], 
        conclusion: str,
        context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Проверка логического следования (entailment check).
        
        Args:
            premises: Список предпосылок (гипотезы, предыдущие шаги)
            conclusion: Заключение для проверки
            context: Дополнительный контекст (тема, доступные теоремы, ограничения)
            
        Returns:
            True если заключение следует из предпосылок
        """
        context_info = ""
        if context:
            if context.get("topic"):
                context_info += f"\nОбласть математики: {context['topic']}"
            if context.get("available_theorems"):
                context_info += f"\nДоступные теоремы: {', '.join(context['available_theorems'])}"
            if context.get("constraints"):
                context_info += f"\nОграничения: {context['constraints']}"
        
        prompt_template = """
        Ты — формальный верификатор математических доказательств.
        
        Проверь, следует ли заключение из предпосылок с учётом контекста.
        
        Область математики: {topic}
        
        Предпосылки:
        {premises}
        
        Заключение:
        {conclusion}
        
        {context_info}
        
        Критерии проверки:
        1. Все ли необходимые условия выполнены?
        2. Нет ли логических пробелов?
        3. Соответствует ли вывод правилам логики?
        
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
                "topic": context.get("topic", "общая математика") if context else "общая математика",
                "premises": chr(10).join(premises),
                "conclusion": conclusion,
                "context_info": context_info
            },
            system_prompt="Ты — строгий математический критик. Не допускай логических пробелов."
        )
        
        # Парсим JSON-ответ
        try:
            return response.get("entailment", False)
        except (AttributeError, TypeError):
            logger.warning(f"Некорректный ответ от LLM: {response}")
            return False
    
    def batch_invoke(self, prompts: List[str]) -> List[Dict[str, Any]]:
        return [self.invoke_with_prompt(p, {}) for p in prompts]