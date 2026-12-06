import { useState, useEffect, useRef } from "react";
import { API_URL, apiFetch } from "../lib/api";
import { clearAuth, getToken, getUser } from "../lib/storage";
import type { ClientFrame, ServerFrame } from "../lib/frames";

export interface Assessment {
  condition: string;
  confidence: number; // percent
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  assessment?: Assessment; // the risk card, on symptom-assessment replies
  rating?: "up" | "down"; // the user's thumbs, this visit only
}

// Owns the WebSocket connection, reconnect, and streaming-message assembly for one chat session, so ChatWindow only has to render.
export function useChatSocket({
  sessionId,
  onSessionCreated,
  onResponseComplete,
}: {
  sessionId: string | null;
  onSessionCreated: (sessionId: string) => void;
  onResponseComplete: () => void;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [reconnectAttempt, setReconnectAttempt] = useState(0);
  const wsRef = useRef<WebSocket | null>(null);
  const currentMessageRef = useRef("");
  const isStreamingRef = useRef(false);
  const [isReplying, setIsReplying] = useState(false); // from sending a message until its done/notice
  // Separate from reconnectAttempt (a state var that only exists to trigger a reopen) - resetting a ref on connect doesn't itself force a reopen.
  const backoffCountRef = useRef(0);
  const assessmentRef = useRef<Assessment | null>(null); // arrives before the reply it belongs to

  const loadChatHistory = async (id: string) => {
    try {
      const user = getUser();
      const response = await apiFetch(
        `/ws/chat-history?session_id=${id}&user_id=${user?.id}`,
      );
      if (response.ok) {
        const history = await response.json();
        setMessages(
          history.map(
            (msg: { role: string; content: string; created_at: string; assessment?: Assessment }) => ({
              role: msg.role as "user" | "assistant",
              content: msg.content,
              timestamp: new Date(msg.created_at),
              assessment: msg.assessment,
            }),
          ),
        );
      }
    } catch (error) {
      console.error("Failed to load chat history:", error);
    } finally {
      setIsLoadingHistory(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    let ws: WebSocket | null = null;

    // Fetching the token is async - Firebase refreshes it if it's near its 1-hour expiry.
    getToken().then((token) => {
      if (cancelled) return;
      if (!token) {
        clearAuth();
        window.location.href = "/login";
        return;
      }

      if (sessionId) {
        setIsLoadingHistory(true);
        loadChatHistory(sessionId);
      }

      // The token goes in the first message, not the URL, so it never ends up in proxy logs.
      const wsBase = API_URL.replace(/^http/, "ws");
      const socket = new WebSocket(
        `${wsBase}/ws/chat${sessionId ? `?session_id=${sessionId}` : ""}`,
      );
      ws = socket;

      socket.onopen = () => {
        const auth: ClientFrame = { type: "auth", token };
        socket.send(JSON.stringify(auth));
        setIsConnected(true);
        backoffCountRef.current = 0; // connected - next drop starts backoff over
      };

      const endReply = () => {
        setIsTyping(false);
        setIsReplying(false);
        isStreamingRef.current = false;
        onResponseComplete(); // sidebar title/order may have changed server-side
      };

      const addAssistantMessage = (content: string) =>
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content, timestamp: new Date() },
        ]);

      socket.onmessage = (event) => {
        const frame = JSON.parse(event.data) as ServerFrame;
        switch (frame.type) {
          // Capture the session id so a refresh resumes this chat instead of starting a new one.
          case "session":
            onSessionCreated(frame.id);
            return;
          case "notice":
            addAssistantMessage(frame.text);
            endReply();
            return;
          case "error":
            console.warn(`Chat socket: ${frame.code} - ${frame.message}`);
            // busy: a reply is still running and will end on its own. Anything else means the server
            // refused what we just sent (e.g. an older backend that doesn't know "retry"), so no reply is coming.
            if (frame.code !== "busy") endReply();
            return;
          case "assessment":
            assessmentRef.current = { condition: frame.condition, confidence: frame.confidence };
            return;
          case "done": {
            const assessment = assessmentRef.current;
            assessmentRef.current = null;
            if (assessment)
              setMessages((prev) =>
                prev.map((m, i) => (i === prev.length - 1 && m.role === "assistant" ? { ...m, assessment } : m)),
              );
            endReply();
            return;
          }
          case "delta":
            if (!isStreamingRef.current) {
              isStreamingRef.current = true;
              currentMessageRef.current = frame.text;
              setIsTyping(false); // real content is here now, drop the placeholder
              addAssistantMessage(frame.text);
              return;
            }
            currentMessageRef.current += frame.text;
            setMessages((prev) => {
              const next = [...prev];
              const last = next.length - 1;
              if (last >= 0 && next[last].role === "assistant") {
                next[last] = {
                  ...next[last],
                  content: currentMessageRef.current,
                  timestamp: new Date(),
                };
              }
              return next;
            });
        }
      };

      socket.onerror = () => setIsConnected(false);

      socket.onclose = (event) => {
        setIsConnected(false);
        setIsTyping(false);
        setIsReplying(false); // a reply can't finish on a closed socket
        isStreamingRef.current = false;
        if (event.code === 4001) {
          // Login expired or invalid: retrying with the same token can never work.
          clearAuth();
          window.location.href = "/login";
          return;
        }
        // Email not verified: ChatLayout shows the verify panel; retrying can't help.
        if (event.code === 4003) return;
        if (!cancelled) {
          // Exponential backoff, capped at 30s: 1s, 2s, 4s, 8s, 16s, 30s, 30s...
          // Resets to 1s once a connection actually succeeds (see onopen).
          const delay = Math.min(30000, 1000 * 2 ** backoffCountRef.current);
          backoffCountRef.current += 1;
          setTimeout(() => {
            if (!cancelled) setReconnectAttempt((n) => n + 1);
          }, delay);
        }
      };

      wsRef.current = socket;
    });

    return () => {
      cancelled = true;
      ws?.close();
    };
  }, [sessionId, onSessionCreated, onResponseComplete, reconnectAttempt]);

  const send = (frame: ClientFrame) => wsRef.current?.send(JSON.stringify(frame));

  const sendText = (text: string) => {
    if (!text.trim() || !wsRef.current || !isConnected || isReplying) return;
    setMessages((prev) => [
      ...prev,
      { role: "user", content: text, timestamp: new Date() },
    ]);
    send({ type: "message", text });
    currentMessageRef.current = "";
    setIsTyping(true); // shows immediately - the reply can take a few seconds
    setIsReplying(true);
  };

  const stop = () => send({ type: "stop" });

  // Regenerate (no text) or edit (new text) the last question: the server drops that exchange and answers again.
  const retry = (text?: string) => {
    if (!wsRef.current || !isConnected || isReplying) return;
    setMessages((prev) => {
      const last = prev.map((m) => m.role).lastIndexOf("user");
      if (last < 0) return prev;
      return [...prev.slice(0, last), { role: "user", content: text ?? prev[last].content, timestamp: new Date() }];
    });
    send(text ? { type: "retry", text } : { type: "retry" });
    currentMessageRef.current = "";
    setIsTyping(true);
    setIsReplying(true);
  };

  // Thumbs on reply `index`: saved with the question it answered, for evals/feedback_to_cases.py.
  const rate = (index: number, rating: "up" | "down") => {
    const answer = messages[index];
    const question = messages.slice(0, index).reverse().find((m) => m.role === "user");
    if (!sessionId || !answer || answer.rating) return;
    setMessages((prev) => prev.map((m, i) => (i === index ? { ...m, rating } : m)));
    apiFetch("/ws/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, rating, question: question?.content ?? "", answer: answer.content }),
    }).catch((error) => console.error("Feedback not saved:", error));
  };

  return { messages, isConnected, isTyping, isReplying, isLoadingHistory, sendText, stop, retry, rate };
}
