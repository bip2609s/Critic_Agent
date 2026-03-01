from typing import Dict, Any, Optional
from app.modules.critic.services.rag_service import RAGService
from app.modules.critic.services.llm_service import LLMSERVICE
from app.modules.critic.schemas.output import CriticRemark, RemarkType
import logging

logger = logging.getLogger(__name__)


class ProofVerifier:
    def __init__(self, rag_service: RAGService, llm_service: LLMSERVICE):
        self.rag = rag_service
        self.llm = llm_service
    
    def verify_step(
        self, 
        step: Dict[str, Any], 
        context: Dict[str, Any]
    ) -> Optional[CriticRemark]:
        """
        Верификация одного шага доказательства.
        
        Args:
            step: Данные шага доказательства
            context: Контекст доказательства
            
        Returns:
            CriticRemark если найдена проблема, None если шаг корректен
        """
        step_content = step.get("content", "")
        step_type = step.get("step_type", "assertion")
        step_id = step.get("id", 0)
        justification = step.get("justification")
        
        logger.debug(f"Верификация шага {step_id}: {step_content[:50]}...")
        
        if step_type == "assertion" and not justification:
            return self._create_remark(
                step_id=step_id,
                remark_type=RemarkType.MISSING_JUSTIFICATION,
                severity="error",
                message="Утверждение без обоснования. Требуется ссылка на теорему или вывод из предыдущих шагов.",
                suggestion="Добавьте обоснование: ссылку на теорему или логический вывод"
            )
        
        if justification:
            rag_result = self.rag.verify_claim_against_db(justification, context)
            
            if not rag_result["is_verified"]:
                return self._create_remark(
                    step_id=step_id,
                    remark_type=RemarkType.THEOREM_MISMATCH,
                    severity="error",
                    message=f"Обоснование не найдено в базе знаний: {justification[:100]}",
                    suggestion="Проверьте корректность ссылки на теорему или используйте другую теорему",
                    rag_reference=None
                )
        
        previous_steps = context.get("previous_steps", [])
        if previous_steps:
            entailment_check = self.llm.check_entailment(
                premises=[s.get("content", "") for s in previous_steps[-3:]],
                conclusion=step_content
            )
            
            if not entailment_check:
                return self._create_remark(
                    step_id=step_id,
                    remark_type=RemarkType.LOGIC_GAP,
                    severity="warning",
                    message="Логический переход неочевиден. Требуется дополнительное обоснование.",
                    suggestion="Добавьте промежуточные шаги или уточните логическую связь"
                )
        
        return None
    
    def _create_remark(
        self,
        step_id: int,
        remark_type: RemarkType,
        severity: str,
        message: str,
        suggestion: Optional[str] = None,
        rag_reference: Optional[str] = None
    ) -> CriticRemark:
        """Создание типизированного замечания."""
        return CriticRemark(
            step_id=step_id,
            type=remark_type,
            severity=severity,  # type: ignore
            message=message,
            suggestion=suggestion,
            rag_reference=rag_reference
        )
    
    def verify_full_proof(
        self, 
        proof_steps: list, 
        context: Dict[str, Any]
    ) -> list:
        """
        Полная верификация всего доказательства.
        
        Returns:
            Список всех замечаний
        """
        remarks = []
        
        for step in proof_steps:
            remark = self.verify_step(step, context)
            if remark:
                remarks.append(remark)
        
        return remarks