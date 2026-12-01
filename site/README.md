# PMONIO website

The notebook-style personal site. It opens like a notebook: one page at a time, with page turns, tabs, arrow keys and swipe. Plain HTML, CSS and JS: no build step.

- All the words live in the `CV` object at the top of the script in `index.html`.
- Colours live in the `:root` block at the top of the `<style>`.
- Link library (content, study, products & builds) is `CV.links`. Empty lists show "nothing pinned here yet".
- The contact form stays hidden until you paste a form endpoint (Formspree, Netlify Forms, etc.) into `formEndpoint`.
- `og.png` is the preview image shown when the link is shared.

On Vercel, set the project's Root Directory to `site` and the framework to "Other".

## Notes inbox

The contact form posts to `/api/note`, which saves each note as a private file in the
Vercel Blob store `pmonio-notes`. Read them at `/inbox` with the password in the
`NOTES_PASSWORD` environment variable (Vercel project settings). Spam is filtered with a
hidden field, a minimum fill time and a link limit.
