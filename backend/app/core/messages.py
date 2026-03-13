from __future__ import annotations


def msg(language: str, key: str, **params: object) -> str:
    catalog = RU_MESSAGES if language == "ru" else EN_MESSAGES
    template = catalog.get(key, key)
    return template.format(**params)


EN_MESSAGES = {
    "constraint.destructive": "Do not perform destructive actions without approval",
    "constraint.history": "Do not include full goal history in prompt context",
    "demo.log.leased": "Demo executor leased task",
    "demo.log.context": "Context snapshot: {dependencies} dependencies, {artifacts} artifacts",
    "demo.artifact.blocker.summary": "Executor stopped because block mode was requested",
    "demo.artifact.blocker.content": "Operator intervention required before continuing.",
    "demo.block.reason": "Demo mode requested a blocked task",
    "demo.artifact.failure.summary": "Executor produced a deterministic failure",
    "demo.artifact.failure.content": "This failure is intentional for the demo flow.",
    "demo.fail.reason": "Demo mode requested a failed task",
    "demo.plan.brief.title": "Assess goal brief",
    "demo.plan.brief.description": "Summarize the goal, identify dependencies, and prepare execution notes.",
    "demo.plan.implement.title": "Execute the primary implementation step",
    "demo.plan.implement.description": "Perform the main delivery work with deterministic demo output.",
    "demo.plan.verify.title": "Verify the resulting state",
    "demo.plan.verify.description": "Run validation checks and document operator-facing findings.",
    "demo.plan.signoff.title": "Operator sign-off",
    "demo.plan.signoff.description": "Request approval and close the walkthrough after operator review.",
    "demo.plan.wrapup.title": "Document the demo outcome",
    "demo.plan.wrapup.description": "Capture a short walkthrough note for the next operator pass.",
    "demo.artifact.report.summary": "Executor processed task '{title}'",
    "demo.artifact.report.content": "Demo executor mode={mode}, task_type={task_type}.",
    "demo.approval.reason": "Operator sign-off required for the demo walkthrough",
    "demo.approval.action": "Approve demo sign-off task",
    "demo.approval.wait": "Waiting for operator approval in demo flow",
    "demo.verify.fail": "Demo verification failed on the first pass",
    "demo.complete.summary": "Demo executor completed '{title}'",
    "demo.subtask.review.title": "Review implementation output",
    "demo.subtask.review.description": "Inspect implementation output before final verification.",
}


RU_MESSAGES = {
    "constraint.destructive": "Не выполняй разрушительные действия без согласования",
    "constraint.history": "Не включай полную историю цели в контекст промпта",
    "demo.log.leased": "Demo executor взял задачу в работу",
    "demo.log.context": "Снимок контекста: зависимостей {dependencies}, артефактов {artifacts}",
    "demo.artifact.blocker.summary": "Executor остановился, потому что был выбран режим block",
    "demo.artifact.blocker.content": "Чтобы продолжить, требуется вмешательство оператора.",
    "demo.block.reason": "Режим demo запросил блокировку задачи",
    "demo.artifact.failure.summary": "Executor сгенерировал предсказуемую ошибку",
    "demo.artifact.failure.content": "Эта ошибка намеренно встроена в demo flow.",
    "demo.fail.reason": "Режим demo запросил ошибку задачи",
    "demo.plan.brief.title": "Оценить описание цели",
    "demo.plan.brief.description": "Кратко описать цель, выявить зависимости и подготовить заметки к выполнению.",
    "demo.plan.implement.title": "Выполнить основной шаг реализации",
    "demo.plan.implement.description": "Сделать основной рабочий шаг с детерминированным demo-результатом.",
    "demo.plan.verify.title": "Проверить итоговое состояние",
    "demo.plan.verify.description": "Выполнить проверки и зафиксировать выводы для оператора.",
    "demo.plan.signoff.title": "Согласование оператором",
    "demo.plan.signoff.description": "Запросить согласование и завершить walkthrough после решения оператора.",
    "demo.plan.wrapup.title": "Задокументировать итог demo",
    "demo.plan.wrapup.description": "Сохранить короткую заметку о walkthrough для следующего прохода оператора.",
    "demo.artifact.report.summary": "Executor обработал задачу '{title}'",
    "demo.artifact.report.content": "Режим demo executor={mode}, тип задачи={task_type}.",
    "demo.approval.reason": "Для demo walkthrough требуется согласование оператора",
    "demo.approval.action": "Согласовать demo-задачу sign-off",
    "demo.approval.wait": "Ожидание согласования оператора в demo flow",
    "demo.verify.fail": "Demo-проверка завершилась ошибкой на первой попытке",
    "demo.complete.summary": "Demo executor завершил задачу '{title}'",
    "demo.subtask.review.title": "Проверить результат реализации",
    "demo.subtask.review.description": "Проверить результат реализации перед финальной верификацией.",
}
