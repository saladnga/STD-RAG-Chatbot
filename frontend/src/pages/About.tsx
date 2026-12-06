// Same three points as "Why this project" in the README.
const PARAGRAPHS = [
  "Troy University is in Alabama, one of the US states with the highest rates of sexually transmitted infections, and students rarely want to ask these questions out loud.",
  "It started as a rough hackathon prototype. I rebuilt it from the ground up as a personal project to learn how real AI applications are designed, tested, evaluated and shipped.",
  "It is for educational purposes only, not health guidance. There is no real patient data behind it: the symptom model is built from symptom rates reported in published clinical studies.",
];

export default function About() {
  return (
    <div className="min-h-[calc(100vh-4rem)] px-6 sm:px-12 lg:px-16 py-16">
      <h1 className="font-display font-light text-6xl sm:text-7xl leading-[0.95] tracking-[-0.03em] text-troy-ink">
        About this <span className="text-troy-red">project.</span>
      </h1>
      <div className="mt-12 pt-8 border-t border-troy-line space-y-6 text-xl sm:text-2xl font-light leading-relaxed text-troy-ink/80">
        {PARAGRAPHS.map((p) => (
          <p key={p}>{p}</p>
        ))}
      </div>
      <a
        href="https://github.com/saladnga/STD-RAG-Chatbot"
        target="_blank"
        rel="noreferrer"
        className="inline-block mt-10 text-sm text-troy-red underline underline-offset-4 hover:text-troy-dark"
      >
        How it's built, with sources and evaluation results ↗
      </a>
    </div>
  );
}
