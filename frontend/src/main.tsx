import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/oswald";
import "@fontsource-variable/mona-sans";
import "@fontsource-variable/jetbrains-mono";
import "./index.css";
import App from "./App.tsx";
import ErrorBoundary from "./components/ErrorBoundary.tsx";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>
);
