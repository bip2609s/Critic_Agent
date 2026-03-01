"""
Граф состояний LangGraph для Агента Критика.
Реализует цикл: Анализ -> Проверка RAG -> Вердикт
"""

from langgraph.graph import StateGraph, END, START
from typing import TypedDict, List, Annotated
import operator  # ← Используем напрямую
from app.modules.critic.agents.nodes import (
    analyze_proof_node,
    verify_rag_consistency_node,
    generate_verdict_node
)
from app.modules.critic.schemas.output import CriticRemark


class CriticState(TypedDict):
    """
    Состояние графа Агента Критика.
    """
    proof_steps: List[dict]
    formulator_verdict: dict
    context: dict
    remarks: Annotated[List[CriticRemark], operator.add]
    is_valid: bool
    confidence_score: float
    iteration_count: int
    summary: str
    iteration_recommendation: str


# Создание графа
critic_workflow = StateGraph(CriticState)

# Добавление узлов
critic_workflow.add_node("analyze", analyze_proof_node)
critic_workflow.add_node("verify_rag", verify_rag_consistency_node)
critic_workflow.add_node("verdict", generate_verdict_node)

# Определение связей
critic_workflow.add_edge(START, "analyze")
critic_workflow.add_edge("analyze", "verify_rag")
critic_workflow.add_edge("verify_rag", "verdict")
critic_workflow.add_edge("verdict", END)

# Компиляция графа
critic_workflow = critic_workflow.compile()