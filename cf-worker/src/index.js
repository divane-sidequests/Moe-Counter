import { DurableObject } from "cloudflare:workers";
import { DIGITS } from "./digits.js";

// One Durable Object per counter name keeps each count consistent.
export class Counter extends DurableObject {
  async hit() {
    const n = ((await this.ctx.storage.get("count")) ?? 0) + 1;
    await this.ctx.storage.put("count", n);
    return n;
  }
  async peek() {
    return (await this.ctx.storage.get("count")) ?? 0;
  }
}

function svg(count, padding, scale) {
  const chars = String(count).padStart(padding, "0").split("");
  if (DIGITS._start) chars.unshift("_start");
  if (DIGITS._end) chars.push("_end");
  const height = Math.max(...chars.map((c) => DIGITS[c].h * scale));
  const id = (c) => "d" + c.replace(/_/g, "");
  const defs = [...new Set(chars)]
    .map((c) => `<image id="${id(c)}" width="${DIGITS[c].w * scale}" height="${DIGITS[c].h * scale}" href="${DIGITS[c].data}"/>`)
    .join("");
  let x = 0;
  const uses = chars
    .map((c) => {
      // bottom-align so taller bookends rise above the digits
      const u = `<use x="${x}" y="${height - DIGITS[c].h * scale}" href="#${id(c)}"/>`;
      x += DIGITS[c].w * scale;
      return u;
    })
    .join("");
  return `<?xml version="1.0" encoding="UTF-8"?><svg xmlns="http://www.w3.org/2000/svg" width="${x}" height="${height}" viewBox="0 0 ${x} ${height}"><title>${count}</title><defs>${defs}</defs><g>${uses}</g></svg>`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const m = url.pathname.match(/^\/@([A-Za-z0-9_.-]{1,40})$/);
    if (!m) return new Response("divane counter: use /@name", { status: 404 });

    const name = m[1];
    const allowed = (env.ALLOWED_NAMES || "").split(",").map((s) => s.trim()).filter(Boolean);
    if (allowed.length && !allowed.includes(name)) return new Response("unknown counter", { status: 403 });

    // COUNT_OFFSET is added on display, so the old counter's total carries over at any time.
    const offset = Number(env.COUNT_OFFSET || 0);
    const stub = env.COUNTER.get(env.COUNTER.idFromName(name));
    const count = offset + (url.searchParams.has("peek") ? await stub.peek() : await stub.hit());

    const padding = Math.min(Math.max(parseInt(url.searchParams.get("padding") ?? "0", 10) || 0, 0), 12);
    const scale = Math.min(Math.max(parseFloat(url.searchParams.get("scale") ?? "0.5") || 0.5, 0.1), 2);

    return new Response(svg(count, padding, scale), {
      headers: {
        "content-type": "image/svg+xml; charset=utf-8",
        "cache-control": "max-age=0, no-cache, no-store, must-revalidate",
      },
    });
  },
};
