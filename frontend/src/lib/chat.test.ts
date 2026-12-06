// npm test  (node's built-in runner; Node 24 runs the TypeScript as is)
import { test } from "node:test";
import assert from "node:assert/strict";
import { dateGroup, splitSources } from "./chat.ts";

test("splitSources reads the footer and numbers inline citations", () => {
  const reply =
    "Chlamydia often has no symptoms [Source: guide.pdf, Chunk: 4]. Test yearly [Source: cdc.pdf, Chunk: 1]." +
    "\n\n**Sources:**\n1. guide.pdf, p. 3, 8\n2. cdc.pdf";
  assert.deepEqual(splitSources(reply), {
    body: "Chlamydia often has no symptoms [1]. Test yearly [2].",
    sources: [
      { name: "guide.pdf", pages: [3, 8] },
      { name: "cdc.pdf", pages: [] },
    ],
  });
});

test("splitSources leaves a plain reply alone and drops citations it can't match", () => {
  assert.deepEqual(splitSources("Hello!"), { body: "Hello!", sources: [] });
  assert.equal(splitSources("Hi [Source: CDC]").body, "Hi");
});

test("dateGroup buckets by calendar day", () => {
  const now = new Date(2026, 11, 6, 9, 0);
  assert.equal(dateGroup(new Date(2026, 11, 6, 0, 5).toISOString(), now), "Today");
  assert.equal(dateGroup(new Date(2026, 11, 5, 23, 59).toISOString(), now), "Yesterday");
  assert.equal(dateGroup(new Date(2026, 11, 1).toISOString(), now), "Last 7 days");
  assert.equal(dateGroup(new Date(2026, 10, 1).toISOString(), now), "Older");
});
