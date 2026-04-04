import { createBrowserRouter } from "react-router-dom";

import { AppShell } from "./shell/AppShell";
import { AgentsPage } from "../pages/AgentsPage";
import { ApprovalsPage } from "../pages/ApprovalsPage";
import { GoalDetailsPage } from "../pages/GoalDetailsPage";
import { GoalsPage } from "../pages/GoalsPage";
import { RepositoryDetailsPage } from "../pages/RepositoryDetailsPage";
import { RepositoriesPage } from "../pages/RepositoriesPage";
import { RunDetailsPage } from "../pages/RunDetailsPage";
import { TaskBoardPage } from "../pages/TaskBoardPage";
import { TaskDetailsPage } from "../pages/TaskDetailsPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: [
      {
        index: true,
        element: <GoalsPage />,
      },
      {
        path: "goals/:goalId",
        element: <GoalDetailsPage />,
      },
      {
        path: "tasks/:taskId",
        element: <TaskDetailsPage />,
      },
      {
        path: "repositories",
        element: <RepositoriesPage />,
      },
      {
        path: "repositories/:repositoryId",
        element: <RepositoryDetailsPage />,
      },
      {
        path: "tasks",
        element: <TaskBoardPage />,
      },
      {
        path: "runs/:runId",
        element: <RunDetailsPage />,
      },
      {
        path: "agents",
        element: <AgentsPage />,
      },
      {
        path: "approvals",
        element: <ApprovalsPage />,
      },
    ],
  },
]);
