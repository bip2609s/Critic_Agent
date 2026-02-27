#тут тоже что то маскимально примерное иишка набросала

ANALYSIS_PROMPT = """
Ты — Агент Критик в системе верификации математических доказательств.

Контекст доказательства:
{context_info}

Вердикт формулировщика:
{formulator_verdict}

Анализируемый шаг:
- Номер шага: {step_number}
- Тип шага: {step_type}
- Содержание: {step_content}
- Обоснование: {justification}

Предыдущие шаги:
{previous_steps}

Критерии анализа:
1. Логическая связность с предыдущими шагами
2. Наличие обоснования (теорема, аксиома, вывод)
3. Соответствие контексту (область математики, ограничения)

Верни ответ в формате JSON:
{{
    "has_issues": true/false,
    "issue_type": "logic_gap|theorem_mismatch|missing_justification|formal_error|none",
    "is_critical": true/false,
    "issue_description": "Описание проблемы",
    "suggestion": "Рекомендация по исправлению",
    "related_steps": [1, 2]
}}
"""


RAG_VERIFICATION_PROMPT = """
Ты — верификатор математических доказательств с доступом к базе знаний.

Контекст:
{context}

Утверждение для проверки:
{claim}

Обоснование автора:
{step_justification}

Найденные теоремы из базы знаний:
{retrieved_theorems}

Проверь:
1. Существует ли теорема, подтверждающая это утверждение?
2. Выполнены ли все условия теоремы в текущем контексте?
3. Нет ли противоречий с другими утверждениями доказательства?

Верни ответ в формате JSON:
{{
    "is_verified": true/false,
    "reason": "theorem_found|theorem_mismatch|no_matching_theorem|conditions_not_met",
    "matching_theorem_id": "ID теоремы или null",
    "missing_conditions": ["список невыполненных условий"],
    "confidence": 0.0-1.0
}}
"""


VERDICT_PROMPT = """
Ты — главный арбитр системы верификации доказательств.

Контекст:
{context_info}

Доказательство:
{proof_steps}

Замечания критика:
{remarks}

Вердикт формулировщика:
{formulator_verdict}

Прими решение:
1. Если есть критические ошибки (error) — доказательство НЕ принято.
2. Если есть только предупреждения (warning) — доказательство принято с замечаниями.
3. Если ошибок нет — доказательство принято.

Верни ответ в формате JSON:
{{
    "final_verdict": "valid|invalid",
    "override_verdict": "none|valid|invalid",
    "reasoning": "Обоснование решения",
    "priority_fixes": ["список шагов для приоритетного исправления"]
}}
"""