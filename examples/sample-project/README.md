# Sample project

A tiny, multi-language repository used to demo CodeAtlas. It is **not** meant to
run — it exists so an analysis has something interesting to show:

- **Python (FastAPI)** — `api/main.py` with `GET /health`, `GET /users`,
  `POST /users`, plus a **deliberate circular dependency** between
  `api/services.py` and `api/models.py` (each imports the other).
- **JavaScript (Express)** — `server/routes.js` with `GET /ping`, `POST /echo`,
  `DELETE /items/:id`.
- **TypeScript / Next.js** — `web/app/api/health/route.ts` (App Router `GET`/`POST`)
  and `web/components/Button.tsx` (exported component + interface).

## Try it

From the CodeAtlas dashboard, **Add repository → ZIP** and upload a zip of this
folder. To make the zip:

```bash
cd examples
zip -r sample-project.zip sample-project
```

On Windows PowerShell:

```powershell
Compress-Archive -Path examples/sample-project/* -DestinationPath examples/sample-project.zip
```

After analysis you should see: 3 languages, ~6 routes across three frameworks, a
circular-dependency finding for the `services ↔ models` loop, and the dependency
graph with that cycle highlighted.

> Tip: you can also point **Add repository → Git** at CodeAtlas itself
> (`https://github.com/A-Qaadir/codeatlas.git`) to watch it analyze its own code.
