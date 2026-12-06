import { useLocation } from "react-router-dom";

const HIDDEN_PATHS = ["/chat"];

export default function Footer() {
  const location = useLocation();
  if (HIDDEN_PATHS.includes(location.pathname)) return null;

  return (
    <footer className="border-t border-troy-line">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-5 flex justify-center font-mono text-[11px] uppercase tracking-[0.1em] text-troy-ink/60">
        <span>© {new Date().getFullYear()} Troy HealthLink</span>
      </div>
    </footer>
  );
}
