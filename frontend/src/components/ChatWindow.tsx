import { useState, useEffect, useRef } from "react";
import type { ReactNode } from "react";
import Markdown from "react-markdown";
import {
  BorderOutlined,
  DislikeFilled,
  DislikeOutlined,
  EditOutlined,
  LikeFilled,
  LikeOutlined,
  MedicineBoxOutlined,
  ReloadOutlined,
  SendOutlined,
} from "@ant-design/icons";
import PulseTrace from "./PulseTrace";
import { useChatSocket } from "../hooks/useChatSocket";
import type { Assessment } from "../hooks/useChatSocket";
import { API_URL } from "../lib/api";
import { splitSources } from "../lib/chat";

const SUGGESTIONS = [
  "I have a symptom I'm not sure about",
  "What happens to what I tell you?",
  "Can you explain how STI testing works?",
];

interface ChatWindowProps {
  sessionId: string | null;
  onSessionCreated: (sessionId: string) => void;
  onResponseComplete: () => void;
}

function ChatWindow({
  sessionId,
  onSessionCreated,
  onResponseComplete,
}: ChatWindowProps) {
  const { messages, isConnected, isTyping, isReplying, isLoadingHistory, sendText, stop, retry, rate } =
    useChatSocket({ sessionId, onSessionCreated, onResponseComplete });
  const [input, setInput] = useState("");
  const [editing, setEditing] = useState(false);
  const lastUserIdx = messages.map((m) => m.role).lastIndexOf("user");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const submit = (text: string) => {
    if (isReplying) return; // Enter while a reply streams would only get "busy"
    sendText(text);
    setInput("");
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit(input);
    }
  };

  return (
    <div className="flex-1 min-h-0 flex flex-col bg-troy-clinic">
      {/* Loading state: only surfaces while the socket isn't up yet */}
      {!isConnected && (
        <div className="bg-troy-amber/10 border-b border-troy-amber/30 text-troy-amber text-xs font-mono text-center py-1.5">
          Connecting to Troy HealthBot…
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-5">
          {isLoadingHistory ? (
            <div className="space-y-6">
              {[...Array(3)].map((_, i) => (
                <div
                  key={i}
                  className={`flex ${i % 2 === 0 ? "justify-start" : "justify-end"}`}
                >
                  <div
                    className={`animate-pulse rounded-2xl px-4 py-3 max-w-[75%] ${
                      i % 2 === 0 ? "bg-troy-surface" : "bg-troy-line"
                    }`}
                  >
                    <div className="h-3 bg-troy-line rounded w-40" />
                  </div>
                </div>
              ))}
            </div>
          ) : messages.length === 0 ? (
            <div className="text-center py-10">
              <h2 className="font-mono font-bold text-3xl text-troy-ink mb-2">
                What's on your mind?
              </h2>
              <p className="text-troy-ink/60 text-md max-w-sm mx-auto mb-8 font-mono">
                Ask about a symptom, a medication, or how testing works — it
                stays between us.
              </p>
              <div className="flex flex-wrap justify-center gap-2 max-w-lg mx-auto">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => submit(s)}
                    disabled={!isConnected || isReplying}
                    className="text-base px-4 py-2 border border-troy-line text-troy-ink/80 hover:border-troy-red hover:text-troy-red transition-colors disabled:opacity-40 disabled:cursor-not-allowed font-mono"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {messages.map((msg, idx) => {
                const user = msg.role === "user";
                const canAct = isConnected && !isReplying;
                return (
                  <div key={idx} className={`flex ${user ? "justify-end" : "justify-start"}`}>
                    <div className="flex items-start gap-3 max-w-[85%] sm:max-w-[75%]">
                      {!user && (
                        <div className="w-8 h-8 bg-troy-red rounded-full flex items-center justify-center flex-shrink-0 mt-1 text-white text-sm">
                          <MedicineBoxOutlined />
                        </div>
                      )}
                      <div className="min-w-0">
                        <div
                          className={`rounded-2xl px-4 py-3 text-base ${
                            user ? "bg-troy-red text-white" : "bg-troy-surface text-troy-ink border border-troy-line"
                          }`}
                        >
                          {user && editing && idx === lastUserIdx ? (
                            <EditBox
                              initial={msg.content}
                              onSave={(text) => {
                                setEditing(false);
                                retry(text);
                              }}
                              onCancel={() => setEditing(false)}
                            />
                          ) : user ? (
                            <div className="whitespace-pre-wrap break-words leading-relaxed">{msg.content}</div>
                          ) : (
                            <AssistantBody content={msg.content} assessment={msg.assessment} />
                          )}
                          <p className={`font-mono text-xs mt-2 ${user ? "text-white/70" : "text-troy-ink/40"}`}>
                            {msg.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                          </p>
                        </div>

                        {/* Actions: thumbs on replies, regenerate on the last reply, edit on the last question */}
                        <div className={`flex gap-1 mt-1 text-troy-ink/50 ${user ? "justify-end" : ""}`}>
                          {!user && (
                            <>
                              <ActionButton label="Good answer" onClick={() => rate(idx, "up")} disabled={!!msg.rating}>
                                {msg.rating === "up" ? <LikeFilled /> : <LikeOutlined />}
                              </ActionButton>
                              <ActionButton label="Bad answer" onClick={() => rate(idx, "down")} disabled={!!msg.rating}>
                                {msg.rating === "down" ? <DislikeFilled /> : <DislikeOutlined />}
                              </ActionButton>
                              {idx === messages.length - 1 && lastUserIdx >= 0 && (
                                <ActionButton label="Regenerate" onClick={() => retry()} disabled={!canAct}>
                                  <ReloadOutlined />
                                </ActionButton>
                              )}
                            </>
                          )}
                          {user && idx === lastUserIdx && !editing && (
                            <ActionButton label="Edit message" onClick={() => setEditing(true)} disabled={!canAct}>
                              <EditOutlined />
                            </ActionButton>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {isTyping && (
            <div className="flex justify-start mt-6">
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 bg-troy-red rounded-full flex items-center justify-center flex-shrink-0 text-white text-sm">
                  <MedicineBoxOutlined />
                </div>
                <div className="bg-troy-surface border border-troy-line rounded-2xl px-4 py-3">
                  <div className="flex gap-2 items-center">
                    <PulseTrace animated className="w-16 h-5" />
                    <span className="text-troy-ink/60 text-sm">
                      Thinking...
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input */}
      <div className="border-t border-troy-line bg-troy-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3">
          <div className="flex items-end gap-2 bg-troy-clinic border border-troy-line px-2 py-1.5 focus-within:border-troy-red transition-colors">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Describe your symptoms or ask a health question..."
              className="flex-1 bg-transparent resize-none border-0 focus:outline-none focus:ring-0 px-3 py-2 text-lg min-h-[28px] max-h-32 text-troy-ink placeholder:text-troy-ink/40"
              rows={1}
              disabled={!isConnected}
            />
            {isReplying ? (
              <button
                onClick={stop}
                aria-label="Stop the reply"
                className="w-11 h-11 rounded-full bg-troy-ink text-troy-clinic flex items-center justify-center hover:bg-troy-ink/80 transition-colors flex-shrink-0"
              >
                <BorderOutlined />
              </button>
            ) : (
              <button
                onClick={() => submit(input)}
                aria-label="Send"
                disabled={!input.trim() || !isConnected}
                className="w-11 h-11 rounded-full bg-troy-red text-white flex items-center justify-center hover:bg-troy-dark disabled:bg-troy-line disabled:text-troy-ink/30 transition-colors flex-shrink-0"
              >
                <SendOutlined />
              </button>
            )}
          </div>
          <p className="font-mono text-[11px] uppercase tracking-[0.1em] text-troy-ink/50 text-center mt-3">
            General guidance only — always confirm with a healthcare
            professional.
          </p>
        </div>
      </div>
    </div>
  );
}

const LABEL = "font-mono text-[11px] uppercase tracking-[0.1em] text-troy-ink/60";

function AssistantBody({ content, assessment }: { content: string; assessment?: Assessment }) {
  const { body, sources } = splitSources(content);
  return (
    <>
      {assessment && (
        <div className="mb-3 border-l-2 border-troy-red bg-troy-clinic px-3 py-2">
          <p className={LABEL}>Risk assessment</p>
          <p className="text-lg font-medium">
            {assessment.condition}{" "}
            <span className="text-sm font-normal text-troy-ink/60">· {Math.round(assessment.confidence)}% match</span>
          </p>
          <div className="h-1 bg-troy-line mt-2" aria-hidden>
            <div className="h-1 bg-troy-red" style={{ width: `${assessment.confidence}%` }} />
          </div>
          <p className="text-xs text-troy-ink/60 mt-2">From a symptom model, not a diagnosis. Only a test can tell for sure.</p>
        </div>
      )}
      <div className="chat-md break-words leading-relaxed">
        <Markdown>{body}</Markdown>
      </div>
      {sources.length > 0 && (
        <div className="mt-3 pt-2 border-t border-troy-line">
          <p className={LABEL}>Sources</p>
          <div className="flex flex-wrap gap-1.5 mt-1.5">
            {sources.map((s, i) => (
              <a
                key={s.name}
                href={`${API_URL}/rag/pdf/${encodeURIComponent(s.name)}${s.pages[0] ? `#page=${s.pages[0]}` : ""}`}
                target="_blank"
                rel="noreferrer"
                title={s.name}
                className="inline-flex items-center gap-1 max-w-full rounded-sm border border-troy-line bg-troy-clinic px-2 py-1 text-xs text-troy-ink hover:border-troy-red hover:text-troy-red"
              >
                <span className="font-mono text-troy-red">{i + 1}</span>
                <span className="truncate max-w-[14rem]">{s.name.replace(/\.pdf$/i, "")}</span>
                {s.pages.length > 0 && <span className="text-troy-ink/50 whitespace-nowrap">p. {s.pages.join(", ")}</span>}
                <span aria-hidden>↗</span>
              </a>
            ))}
          </div>
        </div>
      )}
    </>
  );
}

function ActionButton({
  label,
  onClick,
  disabled,
  children,
}: {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      aria-label={label}
      title={label}
      className="p-1.5 rounded-sm hover:bg-troy-surface hover:text-troy-ink disabled:hover:bg-transparent disabled:cursor-default transition-colors"
    >
      {children}
    </button>
  );
}

function EditBox({ initial, onSave, onCancel }: { initial: string; onSave: (text: string) => void; onCancel: () => void }) {
  const [text, setText] = useState(initial);
  return (
    <div className="min-w-[16rem]">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        autoFocus
        rows={3}
        className="w-full bg-white/10 text-white rounded-sm p-2 resize-y focus:outline-none"
      />
      <div className="flex justify-end gap-2 mt-2 text-sm">
        <button onClick={onCancel} className="px-3 py-1 text-white/80 hover:text-white">
          Cancel
        </button>
        <button
          onClick={() => text.trim() && onSave(text.trim())}
          className="px-3 py-1 bg-white text-troy-red rounded-sm hover:bg-troy-clinic"
        >
          Send
        </button>
      </div>
    </div>
  );
}

export default ChatWindow;
