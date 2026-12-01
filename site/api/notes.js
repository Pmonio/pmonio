// GET /api/notes     — list saved notes (newest first). Needs the inbox password.
// DELETE /api/notes?id=<id> — remove one note.
import { list, get, del } from "@vercel/blob";
import { authorised, wait } from "../lib/auth.js";

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("X-Robots-Tag", "noindex");
  if (!authorised(req)) { await wait(800); return res.status(401).json({ ok: false, error: "Wrong password." }); }

  if (req.method === "DELETE") {
    const id = String(req.query.id || "");
    if (!/^\d+-[0-9a-f]{8}$/.test(id)) return res.status(400).json({ ok: false });
    await del(`notes/${id}.json`);
    return res.status(200).json({ ok: true });
  }
  if (req.method !== "GET") { res.setHeader("Allow", "GET, DELETE"); return res.status(405).json({ ok: false }); }

  const blobs = [];
  let cursor;
  do {
    const page = await list({ prefix: "notes/", limit: 1000, cursor });
    blobs.push(...page.blobs); cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  blobs.sort((a, b) => b.pathname.localeCompare(a.pathname, "en", { numeric: true }));

  const notes = (await Promise.all(blobs.slice(0, 300).map(async bl => {
    try {
      const r = await get(bl.pathname, { access: "private", useCache: false });
      if (!r) return null;
      const n = JSON.parse(await new Response(r.stream).text());
      return { id: bl.pathname.replace(/^notes\/|\.json$/g, ""), ...n };
    } catch { return null; }
  }))).filter(Boolean);
  return res.status(200).json({ ok: true, total: blobs.length, notes });
}
