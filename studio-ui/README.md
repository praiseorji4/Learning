# Robotics Study Studio — UI

React 18 + TypeScript + Vite, built into `dist/`. The Python server (`python -m studio`, in `src/studio/`) serves the build.

## Develop
```bash
# terminal 1, repo root: API server with the fixed token "dev", which also accepts the Vite origin
python -m studio serve --dev --no-browser
# terminal 2
cd studio-ui && npm run dev        # http://localhost:5173 (proxies /api and the WebSocket)
```

## Build and test
```bash
npm run build        # typecheck + bundle to dist/
npm test             # Vitest component tests
npx playwright test  # end-to-end smoke test: starts its own server on :8766 with a fake tutor (STUDIO_FAKE_CLAUDE=1) and a separate DB
```

## Structure
```
src/
  lib/         api.ts (token-aware fetch), ws.ts (live events), store.ts (UI state + tutor context), types.ts
  components/  ui.tsx (design-system kit), Markdown.tsx (GFM + KaTeX + studio:// citations), charts.tsx, CsvTable, Sidebar, TopBar, CommandPalette
  features/
    dashboard/  week/  tests/  reader/  notes/  robot/  eval/  tutor/  settings/
```

## Design notes
- Colours are CSS variables in `src/index.css`, with light and dark themes. Chart colours use the validated dataviz reference palette: blue for a single series, a fixed categorical order for policies, and status colours (always paired with an icon and label) for pass/fail.
- Every page tells the tutor what you're looking at through `useStudio().patchPage(...)`. The tutor drawer shows that context as chips you can remove before sending.
- Heavy routes (reader, robot, notes, eval) are lazy-loaded. three.js, pdf.js, CodeMirror and KaTeX are split into separate chunks.
