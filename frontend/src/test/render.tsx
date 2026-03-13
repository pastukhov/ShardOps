import { PropsWithChildren, ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import { I18nProvider } from "../lib/i18n";

export function renderWithProviders(
  ui: ReactElement,
  options?: {
    route?: string;
    path?: string;
  },
) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
      mutations: {
        retry: false,
      },
    },
  });

  function Wrapper({ children }: PropsWithChildren) {
    if (options?.path) {
      return (
        <QueryClientProvider client={queryClient}>
          <I18nProvider>
            <MemoryRouter
              initialEntries={[options.route ?? "/"]}
              future={{
                v7_relativeSplatPath: true,
                v7_startTransition: true,
              }}
            >
              <Routes>
                <Route path={options.path} element={children} />
              </Routes>
            </MemoryRouter>
          </I18nProvider>
        </QueryClientProvider>
      );
    }

    return (
      <QueryClientProvider client={queryClient}>
        <I18nProvider>
          <MemoryRouter
            initialEntries={[options?.route ?? "/"]}
            future={{
              v7_relativeSplatPath: true,
              v7_startTransition: true,
            }}
          >
            {children}
          </MemoryRouter>
        </I18nProvider>
      </QueryClientProvider>
    );
  }

  return render(ui, { wrapper: Wrapper });
}
