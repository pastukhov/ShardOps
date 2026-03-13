from __future__ import annotations

import re
from collections.abc import Callable


MessageBuilder = Callable[[re.Match[str], str], str]


def preferred_language(header_value: str | None) -> str:
    value = (header_value or "").lower()
    return "ru" if "ru" in value else "en"


def translate_error_message(message: str, language: str) -> str:
    if language != "ru":
        return message

    translators: list[tuple[re.Pattern[str], MessageBuilder]] = [
        (re.compile(r"^Goal ([0-9a-f-]+) not found$"), lambda m, _: f"Цель {m.group(1)} не найдена"),
        (re.compile(r"^Task ([0-9a-f-]+) not found$"), lambda m, _: f"Задача {m.group(1)} не найдена"),
        (
            re.compile(r"^Approval request ([0-9a-f-]+) not found$"),
            lambda m, _: f"Запрос на согласование {m.group(1)} не найден",
        ),
        (
            re.compile(r"^Unsupported task transition: ([a-z_]+) -> ([a-z_]+)$"),
            lambda m, _: f"Неподдерживаемый переход задачи: {m.group(1)} -> {m.group(2)}",
        ),
        (
            re.compile(r"^Task in status ([a-z_]+) cannot be canceled$"),
            lambda m, _: f"Задачу в статусе {m.group(1)} нельзя отменить",
        ),
        (
            re.compile(r"^Only active goals can be paused$"),
            lambda _m, _lang: "На паузу можно поставить только активные цели",
        ),
        (
            re.compile(r"^Only paused or planning goals can be resumed$"),
            lambda _m, _lang: "Возобновить можно только цели на паузе или в планировании",
        ),
        (
            re.compile(r"^Goal is already terminal$"),
            lambda _m, _lang: "Цель уже находится в финальном статусе",
        ),
        (
            re.compile(r"^Only failed, blocked, or review tasks can be retried$"),
            lambda _m, _lang: "Повторно запустить можно только упавшие, заблокированные или отправленные на review задачи",
        ),
        (
            re.compile(r"^Only running tasks can be completed$"),
            lambda _m, _lang: "Завершить можно только задачу в статусе running",
        ),
        (
            re.compile(r"^Only ready or running tasks can be paused$"),
            lambda _m, _lang: "На паузу можно поставить только задачи в статусе ready или running",
        ),
        (
            re.compile(r"^Only blocked, review, or failed tasks can be resumed$"),
            lambda _m, _lang: "Возобновить можно только задачи в статусе blocked, review или failed",
        ),
        (
            re.compile(r"^Only active tasks can be replanned$"),
            lambda _m, _lang: "Перепланировать можно только активные задачи",
        ),
        (
            re.compile(r"^Retry limit reached; human review required$"),
            lambda _m, _lang: "Достигнут лимит повторов, требуется человеческий review",
        ),
        (
            re.compile(r"^Execution timeout reached; human review required$"),
            lambda _m, _lang: "Достигнут таймаут выполнения, требуется человеческий review",
        ),
        (
            re.compile(r"^Max replans reached for task$"),
            lambda _m, _lang: "Для задачи достигнут лимит перепланирований",
        ),
        (
            re.compile(r"^Max step count reached for task run$"),
            lambda _m, _lang: "Для запуска задачи достигнут лимит шагов",
        ),
        (
            re.compile(r"^Approval request already resolved$"),
            lambda _m, _lang: "Запрос на согласование уже обработан",
        ),
        (
            re.compile(r"^Demo planner cannot run on a terminal goal$"),
            lambda _m, _lang: "Demo planner нельзя запускать для цели в финальном статусе",
        ),
        (
            re.compile(r"^Demo planner already created tasks for this goal$"),
            lambda _m, _lang: "Demo planner уже создал задачи для этой цели",
        ),
        (
            re.compile(r"^Run the demo planner before the executor$"),
            lambda _m, _lang: "Сначала запустите demo planner, затем executor",
        ),
        (
            re.compile(r"^Demo executor cannot run on a terminal goal$"),
            lambda _m, _lang: "Demo executor нельзя запускать для цели в финальном статусе",
        ),
    ]

    for pattern, builder in translators:
        match = pattern.match(message)
        if match:
            return builder(match, language)

    return message
