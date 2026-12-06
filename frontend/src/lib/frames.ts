// The chat WebSocket's messages. Mirrors backend/app/api/frames.py by hand;
// backend/tests/test_frames.py fails if the two drift apart.

export type ClientFrame =
  | { type: "auth"; token: string }
  | { type: "message"; text: string }
  | { type: "stop" }
  | { type: "retry"; text?: string };

export type ServerFrame =
  | { type: "session"; id: string }
  | { type: "delta"; text: string }
  | { type: "assessment"; condition: string; confidence: number }
  | { type: "done"; stopped: boolean }
  | { type: "notice"; text: string }
  | { type: "error"; code: "busy" | "bad_frame"; message: string };
