// POST /api/note  — saves one note from the contact form into the private Blob store.
import { put } from "@vercel/blob";
import { randomBytes } from "node:crypto";

const clip = (v, n) => String(v ?? "").trim().slice(0, n);

export default async function handler(req, res) {
  if (req.method !== "POST") { res.setHeader("Allow", "POST"); return res.status(405).json({ ok: false }); }
  let b = req.body;
  if (typeof b === "string") { try { b = JSON.parse(b); } catch { b = {}; } }
  b = b || {};

  // spam traps: a hidden field people never fill, and forms sent too fast to be human
  const elapsed = Date.now() - Number(b.t || 0);
  if (clip(b.website, 200) || !(elapsed > 2500)) return res.status(200).json({ ok: true });

  const note = {
    name: clip(b.name, 120),
    email: clip(b.email, 200),
    message: clip(b.message, 5000),
    at: new Date().toISOString(),
    country: clip(req.headers["x-vercel-ip-country"], 4) || null
  };
  if (!note.name || !/^\S+@\S+\.\S+$/.test(note.email) || !note.message)
    return res.status(400).json({ ok: false, error: "Fill in all three lines first." });
  const links = (note.message.match(/https?:\/\//gi) || []).length;
  if (links > 4) return res.status(200).json({ ok: true }); // link-stuffed spam, dropped quietly

  const id = `${Date.now()}-${randomBytes(4).toString("hex")}`;
  try {
    await put(`notes/${id}.json`, JSON.stringify(note), {
      access: "private", contentType: "application/json", addRandomSuffix: false
    });
  } catch (e) {
    console.error("note save failed", e?.message);
    return res.status(500).json({ ok: false, error: "Couldn't save the note." });
  }
  return res.status(200).json({ ok: true });
}
