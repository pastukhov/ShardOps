import { createContext, PropsWithChildren, useContext, useMemo, useState } from "react";

export type Language = "en" | "ru";

interface TranslationBranch {
  [key: string]: string | TranslationBranch;
}

type TranslationValue = string | TranslationBranch;

const translations = {
  en: {
    shell: {
      eyebrow: "Operator Console",
      title: "ShardOps Control Room",
      language: "Language",
    },
    nav: {
      goals: "Goals",
      approvals: "Approvals",
    },
    languages: {
      en: "English",
      ru: "Русский",
    },
    status: {
      new: "new",
      planning: "planning",
      active: "active",
      paused: "paused",
      done: "done",
      failed: "failed",
      canceled: "canceled",
      planned: "planned",
      todo: "to do",
      in_progress: "in progress",
      blocked: "blocked",
      pending: "pending",
      approved: "approved",
      rejected: "rejected",
    },
    taskType: {
      research: "Research",
      implementation: "Implementation",
      verification: "Verification",
      manual: "Manual",
      other: "Other",
    },
    risk: {
      safe: "Safe",
      guarded: "Guarded",
      dangerous: "Dangerous",
    },
    demoMode: {
      mixed: "Mixed",
      success: "Success",
      block: "Block",
      fail: "Fail",
    },
    common: {
      all: "All",
      noSignal: "No signal",
      none: "None",
      unknown: "unknown",
      retry: "Retry",
      dismiss: "Dismiss",
      backToGoals: "Back to goals",
      pending: "Pending",
      yes: "Yes",
      no: "No",
      true: "true",
      false: "false",
    },
    goals: {
      eyebrow: "Phase 2 / Goals",
      title: "Monitor execution and open new goals from the same surface.",
      description:
        "This view combines intake and operations telemetry so the operator can create a goal, assess load, and jump into any active workstream without context switching.",
      goalTitle: "Goal title",
      createdBy: "Created by",
      descriptionLabel: "Description",
      create: "Create goal",
      creating: "Creating...",
      visible: "Goals visible",
      tracked: "Tasks tracked",
      active: "Active goals",
      filter: "Filter",
      filterPlaceholder: "Search by title, status, or brief",
      loadingTitle: "Loading control room",
      loadingDescription: "Fetching goals and task telemetry from the backend.",
      errorTitle: "Backend refused the request",
      retryFetch: "Retry fetch",
      emptyTitle: "No goals match the current view",
      emptyDescription: "Adjust the filter or create a new goal from the intake panel.",
      emptyBody: "No matching goals yet.",
      placeholderTitle: "Ship MCP adapter skeleton",
      placeholderDescription: "Short operator-facing brief.",
      openGoal: "Open goal",
      taskSummary: "Task summary",
      openTasks: "Open tasks",
      blocked: "Blocked",
      pendingApprovals: "Pending approvals",
      updatedAt: "Updated at",
    },
    goalDetails: {
      missingTitle: "Missing goal id",
      missingDescription: "Open this page from a goal link.",
      loadingTitle: "Loading goal",
      loadingDescription: "Fetching goal state and task tree.",
      errorTitle: "Goal view failed",
      errorFallback: "Goal not found",
      actionFailed: "Last operator action failed",
      eyebrow: "Goal Details",
      pause: "Pause goal",
      activate: "Activate goal",
      resume: "Resume goal",
      cancel: "Cancel goal",
      totalTasks: "Total tasks",
      completion: "Completion",
      awaitingApproval: "Awaiting approval",
      lastActivity: "Last activity",
      telemetry: "Telemetry",
      summary: "Goal summary",
      pausedFlag: "Paused flag",
      statusLabel: "Status label",
      demoControls: "Demo controls",
      readyForPlanning: "Ready for planning",
      readyForExecution: "Ready for execution",
      operatorAction: "Operator action",
      addTask: "Add a top-level task",
      taskTitle: "Title",
      taskDescription: "Description",
      priority: "Priority",
      adding: "Adding...",
      createTask: "Create task",
      phase4: "Phase 4",
      demoFlowControls: "Demo flow controls",
      demoMode: "Demo mode",
      batchSteps: "Batch steps",
      demoHint:
        "Use mixed for the full walkthrough, or force block and fail to verify recovery paths from the UI.",
      planning: "Planning...",
      runPlanner: "Run planner stub",
      executing: "Executing...",
      runExecutorStep: "Run executor step",
      running: "Running...",
      runBatch: "Run {count}-step demo batch",
      latestDemoUpdate: "Latest demo update",
      executionSummary: "Execution summary",
      demoPlaceholder: "Run the planner stub first, then execute single steps or a short batch.",
      board: "Board",
      taskLanes: "Task lanes",
      hierarchy: "Hierarchy",
      taskTree: "Task tree",
      noTasks: "No tasks for this goal yet.",
      plannerSummary: "Planner created {count} task(s) and moved goal to {status}.",
      batchSummary: "Batch executed {count} step(s) in {mode} mode. Goal is {status}{idleSuffix}.",
      idleSuffix: " and queue is idle.",
      taskCardPriority: "Priority {priority}",
      stepIdle: "Executor reached idle state. No runnable tasks remain right now.",
      stepSummary:
        "Executor outcome: {outcome}. Queue remaining: {queueRemaining}.{taskTitle}{subtasks}{approval}",
      stepTaskTitle: " Task: {title}.",
      stepSubtasks: " Created {count} subtask(s).",
      stepApproval: " Approval requested.",
    },
    taskDetails: {
      missingTitle: "Missing task id",
      missingDescription: "Open a task from goal or approval views.",
      loadingTitle: "Loading task details",
      loadingDescription: "Fetching task and execution context.",
      errorTitle: "Task details unavailable",
      errorFallback: "Task not found",
      eyebrow: "Task Details",
      retryTask: "Retry task",
      cancelTask: "Cancel task",
      openGoal: "Open goal",
      taskType: "Task type",
      priority: "Priority",
      risk: "Risk",
      retries: "Retries",
      actionFailed: "Last operator action failed",
      state: "State",
      executionSnapshot: "Execution snapshot",
      approval: "Approval",
      leaseUntil: "Lease until",
      started: "Started",
      finished: "Finished",
      blockedReason: "Blocked reason",
      noBlockRecorded: "No block recorded",
      resultSummary: "Result summary",
      noResultSummary: "No result summary yet",
      context: "Context",
      goalLinkage: "Goal linkage",
      goal: "Goal",
      goalSummary: "Goal summary",
      needsApproval: "Needs approval",
      approvalStatus: "Approval status",
      dependencies: "Dependencies",
      prerequisites: "Prerequisites",
      noDependencies: "No task dependencies.",
      artifacts: "Artifacts",
      outputs: "Outputs",
      noArtifacts: "No artifacts attached yet.",
      logs: "Logs",
      recentExecutionNotes: "Recent execution notes",
      noLogs: "No log lines recorded.",
      constraints: "Constraints",
      executionGuidance: "Execution guidance",
      noConstraints: "No additional constraints on record.",
    },
    approvals: {
      eyebrow: "Approvals",
      title: "Resolve manual gates without leaving the operator cockpit.",
      description:
        "Pending approvals stay visible with task linkage and one-step decisions. The queue refreshes through TanStack Query invalidation after each action.",
      resolvedBy: "Resolved by",
      actionFailed: "Last operator action failed",
      loadingTitle: "Loading approvals",
      loadingDescription: "Pulling current approval queue.",
      errorTitle: "Approval queue failed",
      errorFallback: "Unknown error",
      taskUnavailable: "Task unavailable",
      requestedAction: "Requested action",
      task: "Task",
      approve: "Approve",
      reject: "Reject",
      resolvedAt: "Resolved at {value}",
      clearTitle: "Approval queue is clear",
      clearDescription: "No approval requests match the selected filter.",
    },
    artifactType: {
      text: "Text",
      file: "File",
      link: "Link",
      json: "JSON",
      report: "Report",
      patch: "Patch",
      other: "Other",
    },
  },
  ru: {
    shell: {
      eyebrow: "Пульт оператора",
      title: "Центр управления задачами агента",
      language: "Язык",
    },
    nav: {
      goals: "Цели",
      approvals: "Согласования",
    },
    languages: {
      en: "English",
      ru: "Русский",
    },
    status: {
      new: "новая",
      planning: "планирование",
      active: "активна",
      paused: "на паузе",
      done: "завершена",
      failed: "ошибка",
      canceled: "отменена",
      planned: "запланирована",
      todo: "к выполнению",
      in_progress: "в работе",
      blocked: "заблокирована",
      pending: "ожидает",
      approved: "согласовано",
      rejected: "отклонено",
    },
    taskType: {
      research: "Исследование",
      implementation: "Реализация",
      verification: "Проверка",
      manual: "Ручная",
      other: "Другое",
    },
    risk: {
      safe: "Безопасный",
      guarded: "Контролируемый",
      dangerous: "Опасный",
    },
    demoMode: {
      mixed: "Смешанный",
      success: "Успех",
      block: "Блокировка",
      fail: "Ошибка",
    },
    common: {
      all: "Все",
      noSignal: "Нет данных",
      none: "Нет",
      unknown: "неизвестно",
      retry: "Повторить",
      dismiss: "Закрыть",
      backToGoals: "К целям",
      pending: "Ожидает",
      yes: "Да",
      no: "Нет",
      true: "да",
      false: "нет",
    },
    goals: {
      eyebrow: "Этап 2 / Цели",
      title: "Следите за выполнением и создавайте новые цели из одного интерфейса.",
      description:
        "Этот экран объединяет постановку задач и операционную телеметрию, чтобы оператор мог создать цель, оценить нагрузку и перейти в любой активный поток работы без переключения контекста.",
      goalTitle: "Название цели",
      createdBy: "Создал",
      descriptionLabel: "Описание",
      create: "Создать цель",
      creating: "Создание...",
      visible: "Целей видно",
      tracked: "Задач отслеживается",
      active: "Активных целей",
      filter: "Фильтр",
      filterPlaceholder: "Поиск по названию, статусу или описанию",
      loadingTitle: "Загрузка пульта",
      loadingDescription: "Получаем цели и телеметрию задач из backend.",
      errorTitle: "Backend отклонил запрос",
      retryFetch: "Повторить загрузку",
      emptyTitle: "Нет целей для текущего фильтра",
      emptyDescription: "Измените фильтр или создайте новую цель в панели создания.",
      emptyBody: "Совпадающих целей пока нет.",
      placeholderTitle: "Собрать каркас MCP-адаптера",
      placeholderDescription: "Короткое описание для оператора.",
      openGoal: "Открыть цель",
      taskSummary: "Сводка по задачам",
      openTasks: "Открытые задачи",
      blocked: "Заблокировано",
      pendingApprovals: "Ожидают согласования",
      updatedAt: "Обновлено",
    },
    goalDetails: {
      missingTitle: "Нет идентификатора цели",
      missingDescription: "Откройте эту страницу по ссылке из цели.",
      loadingTitle: "Загрузка цели",
      loadingDescription: "Получаем состояние цели и дерево задач.",
      errorTitle: "Не удалось открыть цель",
      errorFallback: "Цель не найдена",
      actionFailed: "Последнее действие оператора завершилось ошибкой",
      eyebrow: "Детали цели",
      pause: "Поставить на паузу",
      activate: "Активировать цель",
      resume: "Возобновить цель",
      cancel: "Отменить цель",
      totalTasks: "Всего задач",
      completion: "Выполнение",
      awaitingApproval: "Ждут согласования",
      lastActivity: "Последняя активность",
      telemetry: "Телеметрия",
      summary: "Сводка по цели",
      pausedFlag: "Флаг паузы",
      statusLabel: "Метка статуса",
      demoControls: "Демо-управление",
      readyForPlanning: "Готово к планированию",
      readyForExecution: "Готово к исполнению",
      operatorAction: "Действие оператора",
      addTask: "Добавить верхнеуровневую задачу",
      taskTitle: "Заголовок",
      taskDescription: "Описание",
      priority: "Приоритет",
      adding: "Добавление...",
      createTask: "Создать задачу",
      phase4: "Этап 4",
      demoFlowControls: "Управление демо-сценарием",
      demoMode: "Режим демо",
      batchSteps: "Шагов в пачке",
      demoHint:
        "Используйте mixed для полного сценария, а block и fail для проверки путей восстановления прямо из UI.",
      planning: "Планирование...",
      runPlanner: "Запустить planner stub",
      executing: "Выполнение...",
      runExecutorStep: "Запустить шаг executor",
      running: "Запуск...",
      runBatch: "Запустить демо-пачку на {count} шагов",
      latestDemoUpdate: "Последнее обновление демо",
      executionSummary: "Сводка выполнения",
      demoPlaceholder: "Сначала запустите planner stub, затем выполняйте отдельные шаги или короткую пачку.",
      board: "Доска",
      taskLanes: "Колонки задач",
      hierarchy: "Иерархия",
      taskTree: "Дерево задач",
      noTasks: "Для этой цели пока нет задач.",
      plannerSummary: "Planner создал {count} задач и перевел цель в статус {status}.",
      batchSummary: "Пачка выполнила {count} шагов в режиме {mode}. Статус цели: {status}{idleSuffix}.",
      idleSuffix: " очередь пуста",
      taskCardPriority: "Приоритет {priority}",
      stepIdle: "Executor дошел до состояния idle. Выполнимых задач сейчас не осталось.",
      stepSummary:
        "Результат executor: {outcome}. В очереди осталось: {queueRemaining}.{taskTitle}{subtasks}{approval}",
      stepTaskTitle: " Задача: {title}.",
      stepSubtasks: " Создано подзадач: {count}.",
      stepApproval: " Запрошено согласование.",
    },
    taskDetails: {
      missingTitle: "Нет идентификатора задачи",
      missingDescription: "Откройте задачу из списка целей или согласований.",
      loadingTitle: "Загрузка деталей задачи",
      loadingDescription: "Получаем задачу и контекст выполнения.",
      errorTitle: "Не удалось открыть детали задачи",
      errorFallback: "Задача не найдена",
      eyebrow: "Детали задачи",
      retryTask: "Повторить задачу",
      cancelTask: "Отменить задачу",
      openGoal: "Открыть цель",
      taskType: "Тип задачи",
      priority: "Приоритет",
      risk: "Риск",
      retries: "Повторы",
      actionFailed: "Последнее действие оператора завершилось ошибкой",
      state: "Состояние",
      executionSnapshot: "Снимок выполнения",
      approval: "Согласование",
      leaseUntil: "Лиз до",
      started: "Начата",
      finished: "Завершена",
      blockedReason: "Причина блокировки",
      noBlockRecorded: "Блокировка не зафиксирована",
      resultSummary: "Итог",
      noResultSummary: "Итог пока не записан",
      context: "Контекст",
      goalLinkage: "Связь с целью",
      goal: "Цель",
      goalSummary: "Краткое описание цели",
      needsApproval: "Нужно согласование",
      approvalStatus: "Статус согласования",
      dependencies: "Зависимости",
      prerequisites: "Предпосылки",
      noDependencies: "У задачи нет зависимостей.",
      artifacts: "Артефакты",
      outputs: "Результаты",
      noArtifacts: "Артефакты пока не прикреплены.",
      logs: "Логи",
      recentExecutionNotes: "Последние записи выполнения",
      noLogs: "Логов пока нет.",
      constraints: "Ограничения",
      executionGuidance: "Подсказки для выполнения",
      noConstraints: "Дополнительных ограничений нет.",
    },
    approvals: {
      eyebrow: "Согласования",
      title: "Закрывайте ручные гейты, не выходя из операторского интерфейса.",
      description:
        "Ожидающие согласования остаются на виду вместе со связанной задачей и решаются в одно действие. После каждого решения очередь обновляется через invalidation в TanStack Query.",
      resolvedBy: "Кем решено",
      actionFailed: "Последнее действие оператора завершилось ошибкой",
      loadingTitle: "Загрузка согласований",
      loadingDescription: "Получаем текущую очередь согласований.",
      errorTitle: "Не удалось загрузить очередь согласований",
      errorFallback: "Неизвестная ошибка",
      taskUnavailable: "Задача недоступна",
      requestedAction: "Запрошенное действие",
      task: "Задача",
      approve: "Согласовать",
      reject: "Отклонить",
      resolvedAt: "Решено: {value}",
      clearTitle: "Очередь согласований пуста",
      clearDescription: "Для выбранного фильтра нет запросов на согласование.",
    },
    artifactType: {
      text: "Текст",
      file: "Файл",
      link: "Ссылка",
      json: "JSON",
      report: "Отчет",
      patch: "Патч",
      other: "Другое",
    },
  },
} as const satisfies Record<Language, Record<string, TranslationValue>>;

interface I18nContextValue {
  language: Language;
  setLanguage: (language: Language) => void;
  t: (key: string, params?: Record<string, string | number>) => string;
}

const I18nContext = createContext<I18nContextValue | null>(null);

function detectInitialLanguage(): Language {
  if (typeof window === "undefined") {
    return "en";
  }

  const stored =
    window.localStorage.getItem("shardops-language") ??
    window.localStorage.getItem("task-agent-language");
  if (stored === "ru" || stored === "en") {
    return stored;
  }

  return window.navigator.language.toLowerCase().startsWith("ru") ? "ru" : "en";
}

function getTranslation(language: Language, key: string): string {
  const parts = key.split(".");
  let current: TranslationValue | undefined = translations[language];

  for (const part of parts) {
    if (!current || typeof current === "string" || !(part in current)) {
      return key;
    }
    current = current[part];
  }

  return typeof current === "string" ? current : key;
}

export function I18nProvider({ children }: PropsWithChildren) {
  const [language, setLanguageState] = useState<Language>(detectInitialLanguage);

  const value = useMemo<I18nContextValue>(() => {
    return {
      language,
      setLanguage: (nextLanguage) => {
        setLanguageState(nextLanguage);
        if (typeof window !== "undefined") {
          window.localStorage.setItem("shardops-language", nextLanguage);
        }
      },
      t: (key, params) => {
        let template = getTranslation(language, key);
        for (const [param, value] of Object.entries(params ?? {})) {
          template = template.split(`{${param}}`).join(String(value));
        }
        return template;
      },
    };
  }, [language]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const context = useContext(I18nContext);
  if (!context) {
    throw new Error("useI18n must be used within I18nProvider");
  }
  return context;
}
