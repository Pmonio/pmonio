import { timingSafeEqual, createHash } from "node:crypto";

// True when the request carries the inbox password (NOTES_PASSWORD) as a Bearer token.
export function authorised(req) {
  const want = process.env.NOTES_PASSWORD || "";
  const got = String(req.headers.authorization || "").replace(/^Bearer\s+/i, "");
  if (!want || !got) return false;
  const a = createHash("sha256").update(want).digest(), b = createHash("sha256").update(got).digest();
  return timingSafeEqual(a, b);
}
export const wait = ms => new Promise(r => setTimeout(r, ms));
