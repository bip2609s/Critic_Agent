from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional


class ProofStep(BaseModel):
    id: int = Field(..., description="Уникальный ID шага")
    content: str = Field(..., description="Содержание шага (LaTeX + текст)")
    step_type: str = Field(..., description="Тип шага: assertion, theorem_application, calculation, conclusion")
    justification: Optional[str] = Field(None, description="Обоснование шага")
    references: Optional[List[str]] = Field(None, description="Ссылки на теоремы/аксиомы")


class FormulatorVerdict(BaseModel):
    is_valid: bool = Field(..., description="Вердикт формулировщика")
    confidence: float = Field(..., description="Уверенность формулировщика (0.0-1.0)")
    reasoning: str = Field(..., description="Обоснование вердикта")
    identified_theorems: Optional[List[str]] = Field(None, description="Идентифицированные теоремы")


class CriticInput(BaseModel):
    proof_id: str = Field(..., description="Уникальный ID доказательства")
    proof_steps: List[ProofStep] = Field(..., description="Шаги доказательства")
    formulator_verdict: FormulatorVerdict = Field(..., description="Вердикт формулировщика")
    context: Dict[str, Any] = Field(default_factory=dict, description="Дополнительный контекст")
    user_id: Optional[str] = Field(None, description="ID пользователя")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Метаданные запроса")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "proof_id": "proof_001",
                "proof_steps": [
                    {
                        "id": 0,
                        "content": "Пусть $n$ — чётное число",
                        "step_type": "assertion",
                        "justification": "По условию"
                    }
                ],
                "formulator_verdict": {
                    "is_valid": True,
                    "confidence": 0.85,
                    "reasoning": "Все шаги логически связаны"
                }
            }
        }
    )