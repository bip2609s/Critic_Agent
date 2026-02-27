from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal
from enum import Enum


class RemarkType(str, Enum):
    LOGIC_GAP = "logic_gap"
    THEOREM_MISMATCH = "theorem_mismatch"
    MISSING_JUSTIFICATION = "missing_justification"
    FORMAL_ERROR = "formal_error"
    INVALID_IMPLICATION = "invalid_implication"
    UNAPPLIED_THEOREM = "unapplied_theorem"
    SUGGESTION = "suggestion"
    CONTEXT_LOST = "context_lost"
    CIRCULAR_REASONING = "circular_reasoning"


class CriticRemark(BaseModel):
    step_id: int = Field(
        ..., 
        description="ID шага доказательства, к которому относится замечание",
        ge=0
    )
    type: RemarkType = Field(
        ..., 
        description="Типизированный код ошибки для машинной обработки"
    )
    severity: Literal["error", "warning", "info"] = Field(
        ..., 
        description="Критичность замечания"
    )
    message: str = Field(
        ..., 
        description="Человекочитаемое описание проблемы",
        min_length=10,
        max_length=500
    )
    suggestion: Optional[str] = Field(
        None, 
        description="Рекомендация по исправлению",
        max_length=300
    )
    rag_reference: Optional[str] = Field(
        None, 
        description="ID теоремы из векторной БД для справки"
    )
    related_steps: Optional[List[int]] = Field(
        None, 
        description="ID связанных шагов доказательства"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "step_id": 3,
                "type": "missing_justification",
                "severity": "error",
                "message": "Утверждение не следует из предыдущих шагов. Отсутствует обоснование перехода.",
                "suggestion": "Добавьте промежуточное утверждение или ссылку на теорему",
                "rag_reference": "theorem_12345",
                "related_steps": [1, 2]
            }
        }
    )


class CriticResponse(BaseModel):
    is_valid: bool = Field(
        ..., 
        description="Общий вердикт: доказательство принято или на доработку"
    )
    remarks: List[CriticRemark] = Field(
        ..., 
        description="Список типизированных замечаний"
    )
    confidence_score: float = Field(
        ..., 
        description="Оценка уверенности критика (0.0-1.0)",
        ge=0.0,
        le=1.0
    )
    summary: Optional[str] = Field(
        None, 
        description="Краткое резюме верификации",
        max_length=1000
    )
    iteration_recommendation: Optional[str] = Field(
        None, 
        description="Рекомендация для следующей итерации с формулировщиком"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_valid": False,
                "remarks": [
                    {
                        "step_id": 3,
                        "type": "missing_justification",
                        "severity": "error",
                        "message": "Утверждение не следует из предыдущих шагов",
                        "suggestion": "Добавьте обоснование"
                    }
                ],
                "confidence_score": 0.75,
                "summary": "Доказательство требует доработки: 1 критическая ошибка",
                "iteration_recommendation": "Исправьте шаг 3 и отправьте на повторную проверку"
            }
        }
    )