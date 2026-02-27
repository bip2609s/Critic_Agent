from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from app.modules.critic.schemas.input import CriticInput
from app.modules.critic.schemas.output import CriticResponse
from app.modules.critic.agents.graph import critic_workflow
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/critic", tags=["critic"])


@router.post("/verify", response_model=CriticResponse)
async def verify_proof(input_data: CriticInput) -> CriticResponse:
    """
    Отправить доказательство на верификацию Агенту Критику.
    
    Этот эндпоинт использует паттерн Request-Response.
    Подходит для доказательств средней длины (время обработки < 30-60 сек).
    
    Args:
        input_data: Входные данные с доказательством и вердиктом формулировщика
        
    Returns:
        CriticResponse: Структурированный ответ с типизированными замечаниями
    """
    try:
        logger.info(f"Начало верификации доказательства: {input_data.proof_id}")
        
        result = await critic_workflow.ainvoke({
            "proof_steps": [step.model_dump() for step in input_data.proof_steps],
            "formulator_verdict": input_data.formulator_verdict.model_dump(),
            "context": input_data.context,
            "remarks": [],
            "is_valid": False,
            "confidence_score": 0.0,
            "iteration_count": 0
        })
        
        logger.info(f"Верификация завершена: valid={result['is_valid']}")
        
        return CriticResponse(
            is_valid=result["is_valid"],
            remarks=result["remarks"],
            confidence_score=result["confidence_score"],
            summary=f"Проверка завершена. Найдено замечаний: {len(result['remarks'])}",
            iteration_recommendation="Исправьте отмеченные ошибки и отправьте повторно" if not result["is_valid"] else None
        )
        
    except Exception as e:
        logger.error(f"Критическая ошибка верификации: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Внутренняя ошибка сервиса критика: {str(e)}"
        )
