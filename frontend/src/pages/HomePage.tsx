import { Link } from "react-router-dom";
import hero from "../assets/hero.webp";

const FEATURES = [
  {
    title: "Confidential",
    description:
      "Your conversations stay private. Download or delete them any time.",
  },
  {
    title: "Sourced",
    description:
      "Answers come from CDC and clinical documents, with the page cited.",
  },
  { title: "24/7", description: "No appointment, no waiting room." },
];

const BUTTON =
  "px-5 py-3 text-sm font-medium uppercase tracking-[0.1em] transition-colors";

export default function Homepage() {
  return (
    <div className="min-h-[calc(100vh-4rem)] grid lg:grid-cols-2">
      <section className="px-6 sm:px-12 lg:px-16 py-16 flex flex-col justify-center">
        <h1 className="font-display font-light text-6xl sm:text-8xl leading-[0.95] tracking-[-0.03em] text-troy-ink [text-wrap:balance]">
          Ask what you'd never say{" "}
          <span className="text-troy-red">out loud.</span>
        </h1>
        <p className="text-troy-ink/70 text-lg mt-6 max-w-lg">
          Private, AI-guided answers about STIs, symptoms and testing. No
          waiting room, no judgment.
        </p>

        <div className="flex flex-wrap gap-2 mt-8">
          <Link
            to="/login"
            className={`${BUTTON} bg-troy-red text-white hover:bg-troy-dark hover:text-white`}
          >
            Start a conversation →
          </Link>
          <Link
            to="/signup"
            className={`${BUTTON} bg-troy-surface text-troy-ink hover:bg-troy-line hover:text-troy-ink`}
          >
            Create account
          </Link>
        </div>
        <Link
          to="/about"
          className="self-start mt-4 text-sm text-troy-ink/60 underline underline-offset-4 hover:text-troy-red"
        >
          About this project
        </Link>

        <div className="grid sm:grid-cols-3 gap-6 mt-14 pt-6 border-t border-troy-line max-w-2xl">
          {FEATURES.map((f, i) => (
            <div key={f.title}>
              <p className="font-mono text-[11px] uppercase tracking-[0.1em] text-troy-red">
                {String(i + 1).padStart(2, "0")} — {f.title}
              </p>
              <p className="text-sm text-troy-ink/70 mt-2">{f.description}</p>
            </div>
          ))}
        </div>

        <p className="text-xs text-troy-ink/50 mt-10 max-w-lg border-l-2 border-troy-red pl-3">
          General guidance only, not a diagnosis. Always consult a healthcare
          professional for medical advice.
        </p>
      </section>

      {/* Photo as a red duotone, framed like a print */}
      <div className="hidden lg:block p-4 pl-0">
        <div className="h-full overflow-hidden bg-troy-red">
          <img
            src={hero}
            alt="Troy students on game day"
            className="w-full h-full object-cover grayscale contrast-125 mix-blend-screen"
          />
        </div>
      </div>
    </div>
  );
}
