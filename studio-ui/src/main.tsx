import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { App } from "./App";
import { TooltipProvider } from "./components/ui";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { socket } from "./lib/ws";
import { installGlobalErrorReporting } from "./lib/errors";
import { installEffectGuard } from "./lib/effectGuard";
import "./index.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 5_000, refetchOnWindowFocus: true, retry: 1 },
  },
});

installGlobalErrorReporting();
installEffectGuard();
socket.connect();

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <TooltipProvider>
          <ErrorBoundary>
            <App />
          </ErrorBoundary>
        </TooltipProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
