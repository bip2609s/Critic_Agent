from typing import Dict, Any, List
from app.modules.critic.agents.prompts import (
    ANALYSIS_PROMPT,
    RAG_VERIFICATION_PROMPT,
    VERDICT_PROMPT
)
from app.modules.critic.services.llm_service import LLMSERVICE
from app.modules.critic.services.rag_service import RAGService
from app.modules.critic.services.verifier import ProofVerifier
from app.modules.critic.schemas.output import CriticRemark, RemarkType
import logging

logger = logging.getLogger(__name__)

llm_service = LLMSERVICE()
rag_service = RAGService()
verifier = ProofVerifier(rag_service, llm_service)


def _prepare_context_for_prompt(context: Dict[str, Any]) -> str:
    context_parts = []
    
    if context.get("topic"):
        context_parts.append(f"• Область математики: {context['topic']}")
    
    if context.get("available_theorems"):
        theorems = ", ".join(context["available_theorems"][:10])  # Ограничиваем длину
        context_parts.append(f"• Доступные теоремы: {theorems}")
    
    if context.get("constraints"):
        context_parts.append(f"• Ограничения: {context['constraints']}")
    
    if context.get("proof_strategy"):
        context_parts.append(f"• Стратегия доказательства: {context['proof_strategy']}")
    
    if context.get("user_level"):
        context_parts.append(f"• Уровень пользователя: {context['user_level']}")
    
    return "\n".join(context_parts) if context_parts else "Контекст не предоставлен"


def analyze_proof_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Узел 1: Анализ структуры доказательства с учётом контекста.
    Разбивает доказательство на логические шаги и выявляет потенциальные проблемы.
    """
    proof_steps = state["proof_steps"]
    context = state.get("context", {})
    formulator_verdict = state.get("formulator_verdict", {})
    remarks = []
    
    context_str = _prepare_context_for_prompt(context)
    
    logger.info(f"Начало анализа {len(proof_steps)} шагов доказательства")
    logger.debug(f"Контекст: {context_str[:200]}...")
    
    for idx, step in enumerate(proof_steps):
        # Формируем информацию о предыдущих шагах
        previous_steps_summary = []
        for prev_idx, prev_step in enumerate(proof_steps[:idx]):
            prev_content = prev_step.get("content", "")[:150]
            previous_steps_summary.append(f"Шаг {prev_idx}: {prev_content}")
        
        previous_steps_text = "\n".join(previous_steps_summary) if previous_steps_summary else "Нет предыдущих шагов"
        
        # Вызов LLM с полным контекстом
        analysis_result = llm_service.invoke_with_prompt(
            prompt_template=ANALYSIS_PROMPT,
            variables={
                "step_number": idx,
                "step_content": step.get("content", ""),
                "step_type": step.get("step_type", "assertion"),
                "justification": step.get("justification", ""),
                "previous_steps": previous_steps_text,
                "context_info": context_str,
                "formulator_verdict": formulator_verdict.get("reasoning", "Не предоставлено")
            },
            system_prompt="Ты — строгий математический критик. Анализируй доказательство с учётом предоставленного контекста."
        )
        
        if analysis_result.get("has_issues", False):
            remark = CriticRemark(
                step_id=idx,
                type=RemarkType(analysis_result.get("issue_type", "logic_gap")),
                severity="error" if analysis_result.get("is_critical", False) else "warning",
                message=analysis_result.get("issue_description", "Неясный логический переход"),
                suggestion=analysis_result.get("suggestion"),
                rag_reference=None,
                related_steps=analysis_result.get("related_steps", [])
            )
            remarks.append(remark)
            logger.debug(f"Шаг {idx}: найдена проблема - {remark.type}")
    
    logger.info(f"Анализ завершен, найдено проблем: {len(remarks)}")
    
    return {
        **state,
        "remarks": remarks,
        "iteration_count": state.get("iteration_count", 0) + 1
    }


def verify_rag_consistency_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Узел 2: Проверка согласованности с векторной БД (RAG).
    Сравнивает утверждения с теоремами из базы знаний с использованием RAG_VERIFICATION_PROMPT.
    """
    proof_steps = state["proof_steps"]
    existing_remarks = state["remarks"]
    context = state.get("context", {})
    new_remarks = list(existing_remarks)
    
    logger.info("Начало проверки согласованности с RAG")
    
    for idx, step in enumerate(proof_steps):
        if any(r.step_id == idx and r.severity == "error" for r in new_remarks):
            logger.debug(f"Шаг {idx}: пропущен (уже есть критическая ошибка)")
            continue
        
        # 1. Поиск релевантных теорем в векторной БД
        step_content = step.get("content", "")
        justification = step.get("justification", "")
        search_query = justification if justification else step_content
        
        retrieved_theorems = rag_service.search_theorems(
            query=search_query,
            top_k=3,
            filter_by_topic=context.get("topic")
        )
        
        logger.debug(f"Шаг {idx}: найдено {len(retrieved_theorems)} теорем в RAG")
        
        # 2. Верификация через LLM с использованием RAG_VERIFICATION_PROMPT
        if retrieved_theorems:
            verification_result = llm_service.invoke_with_prompt(
                prompt_template=RAG_VERIFICATION_PROMPT,
                variables={
                    "claim": step_content,
                    "retrieved_theorems": "\n\n".join([
                        f"Теорема {i+1} (ID: {t.get('id', 'unknown')}):\n{t.get('content', '')}"
                        for i, t in enumerate(retrieved_theorems)
                    ]),
                    "context": _prepare_context_for_prompt(context),
                    "step_justification": justification
                },
                system_prompt="Ты — верификатор математических доказательств. Проверь соответствие утверждения теоремам из базы знаний."
            )
            
            # 3. Создание замечания если верификация не пройдена
            if not verification_result.get("is_verified", False):
                missing_conditions = verification_result.get("missing_conditions", [])
                
                remark = CriticRemark(
                    step_id=idx,
                    type=RemarkType.THEOREM_MISMATCH if verification_result.get("reason") == "theorem_mismatch" else RemarkType.MISSING_JUSTIFICATION,
                    severity="error",
                    message=f"Утверждение не подтверждено базой знаний. {verification_result.get('reason', '')}",
                    suggestion=f"Проверьте корректность применения теоремы. {', '.join(missing_conditions) if missing_conditions else ''}",
                    rag_reference=retrieved_theorems[0].get("id") if retrieved_theorems else None,
                    related_steps=[]
                )
                new_remarks.append(remark)
                logger.info(f"Шаг {idx}: RAG верификация не пройдена - {remark.type}")
        else:
            remark = CriticRemark(
                step_id=idx,
                type=RemarkType.MISSING_JUSTIFICATION,
                severity="error",
                message="Обоснование не найдено в базе знаний. Возможно, используется несуществующая теорема.",
                suggestion="Укажите корректную ссылку на теорему или добавьте промежуточное обоснование",
                rag_reference=None,
                related_steps=[]
            )
            new_remarks.append(remark)
            logger.info(f"Шаг {idx}: теоремы не найдены в RAG")
    
    return {
        **state,
        "remarks": new_remarks
    }


def generate_verdict_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Узел 3: Генерация итогового вердикта.
    Определяет, принято доказательство или требует доработки.
    """
    remarks = state["remarks"]
    proof_steps = state["proof_steps"]
    context = state.get("context", {})
    formulator_verdict = state.get("formulator_verdict", {})
    
    # Подсчёт ошибок по типам
    error_count = sum(1 for r in remarks if r.severity == "error")
    warning_count = sum(1 for r in remarks if r.severity == "warning")
    
    # Расчёт уверенности
    if error_count > 0:
        is_valid = False
        confidence_score = max(0.0, 1.0 - (error_count * 0.3) - (warning_count * 0.1))
    elif warning_count > 0:
        is_valid = True  # Предупреждения не блокируют принятие
        confidence_score = max(0.5, 1.0 - (warning_count * 0.15))
    else:
        is_valid = True
        confidence_score = 0.95
    
    # Финальная проверка через LLM для сложных случаев
    if error_count == 0 and warning_count <= 2:
        final_check = llm_service.invoke_with_prompt(
            prompt_template=VERDICT_PROMPT,
            variables={
                "proof_steps": "\n".join([f"Шаг {i}: {s.get('content', '')}" for i, s in enumerate(proof_steps)]),
                "remarks": "\n".join([f"Замечание {i}: {r.model_dump_json()}" for i, r in enumerate(remarks)]),
                "formulator_verdict": formulator_verdict.get("reasoning", "Не предоставлено"),
                "context_info": _prepare_context_for_prompt(context)
            },
            system_prompt="Ты — главный арбитр системы верификации. Вынеси окончательный вердикт."
        )
        
        if final_check.get("override_verdict") == "invalid":
            is_valid = False
            confidence_score = min(confidence_score, 0.7)
            logger.info("Вердикт изменён на 'invalid' после финальной проверки LLM")
    
    # Формирование резюме
    summary_parts = []
    if error_count > 0:
        summary_parts.append(f"{error_count} критическ{'ая' if error_count == 1 else 'их'} ошиб{'ка' if error_count == 1 else 'ок'}")
    if warning_count > 0:
        summary_parts.append(f"{warning_count} предупрежден{'ие' if warning_count == 1 else 'ий'}")
    
    summary = f"Доказательство {'принято' if is_valid else 'требует доработки'}: {', '.join(summary_parts)}" if summary_parts else "Доказательство принято без замечаний"
    
    iteration_recommendation = None
    if not is_valid:
        error_steps = [r.step_id for r in remarks if r.severity == "error"]
        iteration_recommendation = f"Исправьте шаги {error_steps} и отправьте на повторную проверку"
    
    logger.info(f"Вердикт: valid={is_valid}, confidence={confidence_score:.2f}")
    
    return {
        **state,
        "is_valid": is_valid,
        "confidence_score": round(confidence_score, 2),
        "summary": summary,
        "iteration_recommendation": iteration_recommendation
    }