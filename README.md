# Claude-3D
Skill for creating 3d modeling

## Modeling engines

| Engine | Language | Best for | How it's wired |
|---|---|---|---|
| **CadQuery** (default, `SKILL.md`) | Python / OpenCASCADE | Parametric B-Rep parts for 3D printing, STL | Backend executor + `preview.py` (engine `cadquery`) |
| **Forma** ([wrong-nebula/forma](https://github.com/wrong-nebula/forma)) | `Forma-Pipe` DSL (Rust/WASM) | Fast iterative mesh modeling, booleans, GLB/STEP/3MF export, 4-view PNG preview, SVG blueprints | MCP server via `.mcp.json`, and web-app engine `forma` |

### Using Forma (MCP)

`.mcp.json` registers the `forma` MCP server (zero-install, runs via `npx`, needs Node >= 18).
Claude Code will ask you to approve it on first use. It exposes 4 tools:
`eval`, `inspect`, `tx`, `export`.

Quick CLI check (no MCP needed):

```bash
npx -y forma-3d eval --strict --out flange.glb --render flange.png <<'EOF'
flange = box(4, 2, 0.4) | cut(cyl(0.5, 1))
EOF
npx -y forma-3d spec   # language reference (~485 tokens)
```

### Using Forma in the web app

Pick **Forma** in the header engine switch. The backend then prompts the LLM with the
live `forma spec` language reference, validates the returned ```` ```forma ```` block
(no `load()`, no paths), runs `forma eval --strict` and serves the resulting STL, STEP and
PNG preview through the same job/viewer pipeline as CadQuery.

Requirements: Node >= 18. Configure with `FORMA_COMMAND` (default `npx -y forma-3d`;
the Docker image installs it globally and sets `FORMA_COMMAND=forma-3d`).

Trade-offs vs CadQuery: Forma is a mesh engine (millisecond evals, tiny footprint), its
STEP export is an analytic approximation rather than true B-Rep, so prefer CadQuery for
precisely-toleranced printable parts.

Note: Forma is GPL-3.0-or-later. It is used here as an external tool (not vendored).
