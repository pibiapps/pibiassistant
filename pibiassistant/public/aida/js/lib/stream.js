import { __ } from "./i18n.js";
import { stripStopMarker } from "./format.js";
import { activityFromBlocks, applyActivityEvent } from "./activity.js";

const TERMINAL = new Set(["stream_complete", "stream_error", "stream_aborted"]);

export function isTerminal(eventName) {
  return TERMINAL.has(eventName);
}

const positive = (v) => (typeof v === "number" && v > 0 ? v : null);

export function applyStreamEvent(msg, payload, now) {
  switch (payload.event) {
    case "stream_start":
      return {
        ...msg,
        messageId: payload.message_id || msg.messageId,
        model: payload.model_id || msg.model,
        streamSeq: 0,
      };
    case "stream_chunk": {
      if (msg.status !== "streaming") return msg;
      // Older servers sent the whole text so far in `accumulated`.
      if (typeof payload.accumulated === "string" && payload.accumulated) {
        return payload.accumulated === msg.content ? msg : { ...msg, content: payload.accumulated };
      }
      const chunk = payload.chunk || "";
      if (typeof payload.seq !== "number") {
        return chunk ? { ...msg, content: msg.content + chunk } : msg;
      }
      const last = msg.streamSeq || 0;
      // A repeat; a gap is appended anyway and stream_complete's full_response repairs it.
      if (payload.seq <= last) return msg;
      return { ...msg, content: msg.content + chunk, streamSeq: payload.seq };
    }
    case "tool_call_start":
    case "tool_call_result":
    case "approval_required":
      return msg.status === "streaming" ? applyActivityEvent(msg, payload) : msg;
    case "stream_complete":
      if (msg.status !== "streaming") return msg;
      return {
        ...msg,
        ...(Array.isArray(payload.blocks) ? activityFromBlocks(payload.blocks) : {}),
        status: payload.interrupted ? "awaiting" : "done",
        content: payload.full_response || msg.content,
        streamSeq: 0,
        model: payload.model_id || msg.model,
        promptTokens: positive(payload.prompt_tokens),
        completionTokens: positive(payload.completion_tokens),
        durationMs: positive(payload.duration_ms),
        truncated: !!payload.truncated,
        ts: now,
        errorText: null,
      };
    case "stream_error":
      if (msg.status !== "streaming") return msg;
      return {
        ...msg,
        status: "error",
        errorText: __("AIDA couldn't finish this answer. Please try again."),
        ts: now,
      };
    case "stream_aborted":
      if (msg.status !== "streaming") return msg;
      return {
        ...msg,
        status: "aborted",
        content: stripStopMarker(msg.content || payload.partial_response || ""),
        ts: now,
      };
    default:
      return msg;
  }
}
