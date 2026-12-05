# Remember: frontend

React + Vite + Tailwind. No component library; the shared pieces live in
`src/components/ui.jsx`.

```bash
npm install
npm run dev      # http://localhost:3000, proxies /api to http://localhost:8001
npm run build    # production files in build/
```

No backend handy? `python ../backend/demo.py` runs one in memory.

## Layout

```
src/
  App.jsx              Routes
  index.css            Design tokens (light + dark) and base styles
  lib/                 API client, sign-in state, formatting, score maths
  components/
    ui.jsx             Button, Card, Input, Tabs, CodeBlock, …
    Score.jsx          The score bar used wherever a memory's score appears
    MemoryCard.jsx     One memory with its score and actions
    Trace.jsx          Step-by-step view of one pipeline run
    AppShell.jsx       Sidebar and page frame
  pages/               One file per screen
```

## Conventions

- **Colours come from tokens.** Use the Tailwind names defined in
  `tailwind.config.js` (`bg-surface`, `text-muted`, `border-line`, `bg-accent`…),
  never raw hex or Tailwind's built-in palette, so both themes keep working.
- **The four score signals have fixed colours** (`sig-relevance`, `sig-recency`,
  `sig-frequency`, `sig-feedback`). Show scores with `ScoreBar`, not a new chart.
- **No text smaller than `text-xs`.**
- Every icon-only button needs an `aria-label`.
- No third-party scripts, fonts or analytics.
