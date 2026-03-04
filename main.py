import logging
from typing import Dict, Any, Optional

from agents.formulator import formulator_agent
from agents.critic import critic_agent

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def verify_proof(
    raw_text: str,
    context: Optional[Dict[str, Any]] = None,
    max_iterations: int = 3
) -> Dict[str, Any]:
    """
    Единая функция для проверки доказательства.
    Запускает обоих агентов последовательно.
    
    Args:
        raw_text: Текст доказательства от пользователя
        context: Контекст (тема, уровень пользователя)
        max_iterations: Максимум итераций исправлений
    
    Returns:
        Полный результат верификации
    """
    context = context or {}
    iteration = 0
    current_text = raw_text
    history = []
    
    logger.info(f"Начало верификации доказательства (макс. итераций: {max_iterations})")
    
    while iteration < max_iterations:
        logger.info(f"\n{'='*60}")
        logger.info(f"Итерация {iteration + 1}/{max_iterations}")
        logger.info(f"{'='*60}")
        
        # Шаг 1: Формулировщик
        formulator_result = formulator_agent(current_text, context)
        logger.info(f"Формулировщик: {len(formulator_result['proof_steps'])} шагов")
        
        # Шаг 2: Критик
        critic_result = critic_agent(
            proof_id=formulator_result["proof_id"],
            proof_steps=formulator_result["proof_steps"],
            formulator_verdict=formulator_result["verdict"],
            context=context
        )
        logger.info(f"Критик: is_valid={critic_result['is_valid']}")
        
        # Сохраняем историю
        history.append({
            "iteration": iteration,
            "formulator": formulator_result,
            "critic": critic_result
        })
        
        # Если доказательство принято — завершаем
        if critic_result["is_valid"]:
            logger.info("Доказательство принято!")
            break
        
        # Если есть рекомендации — исправляем и повторяем
        if critic_result.get("iteration_recommendation") and iteration < max_iterations - 1:
            logger.info(f"Подготовка к итерации {iteration + 2}: {critic_result['iteration_recommendation']}")
            # Здесь можно добавить логику авто-исправления через LLM
            # Пока просто продолжаем цикл
            current_text = f"{raw_text}\n\n[Замечания критика: {critic_result['summary']}]"
        
        iteration += 1
    
    # Финальный результат
    final_critic = history[-1]["critic"] if history else {}
    
    return {
        "success": final_critic.get("is_valid", False),
        "iterations": iteration + 1,
        "formulator": history[-1]["formulator"] if history else {},
        "critic": final_critic,
        "history": history,
        "final_verdict": "Принято" if final_critic.get("is_valid", False) else "Требует доработки"
    }


# Пример использования
if __name__ == "__main__":
    proof_text = """
    Докажем, что квадрат чётного числа чётный.
    
    Пусть n — чётное число.
    Тогда n = 2k для некоторого целого k.
    Следовательно, n² = 4k² = 2(2k²).
    Значит, n² — чётное число.
    """
    
    result = verify_proof(
        proof_text,
        context={"topic": "теория чисел", "user_level": "student"}
    )
    
    print("\n" + "="*60)
    print("ИТОГОВЫЙ РЕЗУЛЬТАТ")
    print("="*60)
    print(f"Статус: {result['final_verdict']}")
    print(f"Итераций: {result['iterations']}")
    print(f"Замечаний: {len(result['critic'].get('remarks', []))}")
    print(f"Уверенность: {result['critic'].get('confidence_score', 0):.2f}")
    print(f"Резюме: {result['critic'].get('summary', '')}")