from typing import Dict, List, Any, Optional
import json
import logging
import google.generativeai as genai

from rag.vector_store import VectorStore
from config import GEMINI_API_KEY, GEMINI_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS

logger = logging.getLogger(__name__)

# Инициализация Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    llm_model = genai.GenerativeModel(GEMINI_MODEL)
else:
    llm_model = None

# Инициализация RAG
vector_store = VectorStore()


def _call_llm(prompt: str, system_instruction: str = None) -> Dict[str, Any]:
    """
    Прямой вызов Gemini API без оберток.
    Возвращает распарсенный JSON.
    """
    if llm_model is None:
        logger.warning("LLM не инициализирован (нет API ключа). Возвращаю mock-ответ.")
        return {
            "has_issues": False,
            "issue_type": "none",
            "severity": "info",
            "message": "Mock-ответ (нет API ключа)",
            "suggestion": ""
        }
    
    full_prompt = f"{system_instruction}\n\n{prompt}" if system_instruction else prompt
    
    try:
        response = llm_model.generate_content(
            contents=full_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=LLM_TEMPERATURE,
                max_output_tokens=LLM_MAX_TOKENS,
                response_mime_type="application/json"
            )
        )
        return json.loads(response.text)
    except Exception as e:
        logger.error(f"Ошибка вызова LLM: {e}")
        return {
            "has_issues": True,
            "issue_type": "llm_error",
            "severity": "error",
            "message": f"Ошибка LLM: {str(e)}",
            "suggestion": "Попробуйте позже"
        }


def _analyze_step(step: Dict[str, Any], previous_steps: List[Dict], context: Dict) -> Dict:
    """
    Анализ одного шага доказательства на логику.
    """
    previous_text = "\n".join([f"Шаг {i}: {s.get('content', '')}" for i, s in enumerate(previous_steps[-3:])])
    
    prompt = f"""
Проанализируй шаг математического доказательства:

**Текущий шаг:**
{step.get('content', '')}

**Тип:** {step.get('step_type', 'assertion')}
**Обоснование:** {step.get('justification', '')}

**Предыдущие шаги:**
{previous_text if previous_text else "Нет предыдущих шагов"}

**Контекст:** {context.get('topic', 'математика')}

Найди:
1. Логические пробелы
2. Пропущенные обоснования
3. Некорректные импликации

Верни JSON:
{{
    "has_issues": true/false,
    "issue_type": "logic_gap|missing_justification|invalid_implication|none",
    "severity": "error|warning|info",
    "message": "краткое описание проблемы",
    "suggestion": "как исправить"
}}
"""
    
    result = _call_llm(prompt, system_instruction="Ты — строгий математический критик. Проверяй доказательства с учётом контекста.")
    return result


def _verify_with_rag(step: Dict[str, Any], context: Dict) -> Dict:
    """
    Проверка шага через векторную базу (RAG).
    """
    query = step.get('justification', '') or step.get('content', '')
    
    # Поиск теорем в базе
    theorems = vector_store.search(query, top_k=3, type_filter=context.get('theorem_type'))
    
    if not theorems:
        return {
            "is_verified": False,
            "reason": "theorem_not_found",
            "severity": "error",
            "message": "Теорема не найдена в базе знаний",
            "suggestion": "Укажите корректную ссылку на теорему или аксиому",
            "rag_references": []
        }
    
    # Проверка через LLM — насколько теоремы соответствуют утверждению
    theorems_text = "\n\n".join([
        f"Теорема {i+1} ({t['type']}): {t['name']}\n{t['statement']}"
        for i, t in enumerate(theorems)
    ])
    
    prompt = f"""
Утверждение из доказательства: {step.get('content', '')}
Обоснование: {step.get('justification', '')}

Найденные теоремы из базы знаний:
{theorems_text}

Вопрос: Подтверждают ли эти теоремы данное утверждение?
Если нет — укажи, чего не хватает (какие условия не выполнены).

Верни JSON:
{{
    "is_verified": true/false,
    "matching_theorem_id": "название теоремы или null",
    "reason": "theorem_matched|conditions_not_met|theorem_not_found",
    "message": "пояснение",
    "missing_conditions": ["список невыполненных условий"]
}}
"""
    
    result = _call_llm(prompt, system_instruction="Ты — верификатор математических доказательств. Сравнивай утверждения с теоремами из базы.")
    result["rag_references"] = [t.get('name', '') for t in theorems]
    return result


def critic_agent(
    proof_id: str,
    proof_steps: List[Dict[str, Any]],
    formulator_verdict: Dict[str, Any],
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Главная функция Агента Критика.
    
    Args:
        proof_id: Уникальный ID доказательства
        proof_steps: Список шагов доказательства от Формулировщика
        formulator_verdict: Вердикт Формулировщика
        context: Контекст (тема, уровень пользователя и т.д.)
    
    Returns:
        Словарь с вердиктом и замечаниями
    """
    context = context or {}
    remarks = []
    
    logger.info(f"🔍 Критик: начало проверки {proof_id} ({len(proof_steps)} шагов)")
    
    # Проверка каждого шага
    for idx, step in enumerate(proof_steps):
        previous_steps = proof_steps[:idx]
        
        # 1. Анализ логики (LLM)
        analysis = _analyze_step(step, previous_steps, context)
        if analysis.get("has_issues", False):
            remarks.append({
                "step_id": idx,
                "source": "logic_analysis",
                **analysis
            })
            logger.debug(f"  Шаг {idx}: логическая проблема — {analysis.get('issue_type')}")
        
        # 2. Проверка через RAG (векторная база)
        rag_result = _verify_with_rag(step, context)
        if not rag_result.get("is_verified", False):
            remarks.append({
                "step_id": idx,
                "source": "rag_verification",
                "type": rag_result.get("reason", "missing_justification"),
                "severity": rag_result.get("severity", "error"),
                "message": rag_result.get("message", ""),
                "suggestion": rag_result.get("suggestion", ""),
                "rag_references": rag_result.get("rag_references", [])
            })
            logger.debug(f"  Шаг {idx}: RAG не подтвердил — {rag_result.get('reason')}")
    
    # Итоговый вердикт
    error_count = sum(1 for r in remarks if r.get("severity") == "error")
    warning_count = sum(1 for r in remarks if r.get("severity") == "warning")
    
    is_valid = error_count == 0
    confidence = 0.95 if is_valid else max(0.0, 1.0 - error_count * 0.3 - warning_count * 0.1)
    
    # Формируем резюме
    if not remarks:
        summary = "Доказательство принято без замечаний"
    elif error_count > 0:
        summary = f"Доказательство требует доработки: {error_count} критическ{'ая' if error_count == 1 else 'их'} ошиб{'ка' if error_count == 1 else 'ок'}"
    else:
        summary = f"Доказательство принято с замечаниями: {warning_count} предупрежден{'ие' if warning_count == 1 else 'ий'}"
    
    # Рекомендация для следующей итерации
    iteration_recommendation = None
    if not is_valid:
        error_steps = list(set(r["step_id"] for r in remarks if r.get("severity") == "error"))
        iteration_recommendation = f"Исправьте шаги {error_steps} и отправьте на повторную проверку"
    
    logger.info(f"Критик: вердикт={is_valid}, замечаний={len(remarks)}, уверенность={confidence:.2f}")
    
    return {
        "proof_id": proof_id,
        "is_valid": is_valid,
        "remarks": remarks,
        "confidence_score": round(confidence, 2),
        "summary": summary,
        "iteration_recommendation": iteration_recommendation,
        "formulator_verdict_reviewed": formulator_verdict
    }
