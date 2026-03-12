import { createBrowserRouter } from "react-router-dom";

import { AppShell } from "./shell/AppShell";
import { ApprovalsPage } from "../pages/ApprovalsPage";
import { GoalDetailsPage } from "../pages/GoalDetailsPage";
import { GoalsPage } from "../pages/GoalsPage";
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
        path: "approvals",
        element: <ApprovalsPage />,
      },
    ],
  },
]);
