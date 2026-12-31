# Creative Guild Projects Monorepo — Specification (`SPEC.md`)

## 1. Scope & Deliverables
This repository (`https://github.com/wizd/creative-guild-projects`) is the canonical MIT-licensed open-source monorepo hosting all **32 Creative Guild maker projects** (`#01`–`#32`) across all 7 platform categories (`3d-print`, `plush`, `papercraft`, `electronics`, `mechanical`, `hybrid`, `online-service`), plus the reusable, idempotent MCP ingestion script (`scripts/mcp-ingest.mjs`) that publishes all 32 projects and their binary assets dynamically to `https://guild.vcorp.ai`.

### Deliverables
1. **32 Complete Open-Source Projects (`projects/<slug>/`)**:
   - All 22 existing projects preserved with exact canonical `slug`s from `projects_32_manifest.json`.
   - 10 newly added standalone projects: `#06 hand-crank-generator`, `#09 mini-dino-doll-outfit`, `#10 pet-christmas-cape`, `#13 steampunk-airship-papercraft`, `#14 mini-garden-cottage-papercraft`, `#16 esp32-env-monitor`, `#17 led-matrix-badge`, `#18 esp32-bluetooth-speaker`, `#25 family-task-board`, `#30 desktop-cam-automata`.
   - 9 multi-stage projects upgraded by merging Phase 2 firmware, KiCad schematics/PCBs, Gerbers, BOM/CPL, and Web UI: `#20`, `#21`, `#22`, `#23`, `#26`, `#27`, `#28`, `#31`, `#32` (Phase 1 titles/statuses replaced with complete project descriptions).
   - Every project includes bilingual `README.md`, MIT `LICENSE`, real thumbnail `docs/images/thumb.jpg` (≤ 350 KB), `hardware/bom.csv`, `docs/assembly-guide.md`, and core engineering deliverables (all files < 50 MB).
2. **Updated Root Catalog (`README.md`)**:
   - Accurate 32-project catalog table and 7-category breakdown aligned with `projects_32_manifest.json`.
3. **Idempotent MCP Ingestion Tool (`scripts/mcp-ingest.mjs`)**:
   - Reads `GUILD_API_URL` and `GUILD_API_TOKEN` exclusively from environment variables (zero hardcoded secrets).
   - Verifies publisher identity via `POST /mcp` (`whoami`).
   - Uploads thumbnails (`kind=thumb`), 3D models (`kind=model`, `.glb`/`.stl` via `POST /api/assets` or `upload_asset`), and representative engineering files (`kind=file`) to persistent volume `/assets/...`.
   - Extracts real bilingual metadata, 4-phase workflow (`design`/`prototype`/`manufacturing`/`product`), BOM, cost estimate, difficulty, license (`MIT`), and GitHub URLs from each project directory and publishes idempotently via `POST /mcp` (`upsert_project`).
   - Supports optional `--cleanup-samples` mode (with admin token) to remove the 8 legacy placeholder sample projects via `delete_project`.

## 2. Directory Layout
```text
creative-guild-projects/
├── LICENSE
├── README.md                    # 32-project catalog & 7-category stats
├── SPEC.md                      # This architecture & contract spec
├── .gitleaks.toml               # Secret-scanning allowlist for non-secret CAD/pattern identifiers
├── scripts/
│   └── mcp-ingest.mjs           # Reusable, idempotent MCP & /api/assets publisher CLI
└── projects/
    └── <slug>/                  # 32 directories matching projects_32_manifest.json
        ├── README.md            # Bilingual overview, BOM, cost, difficulty, file links
        ├── LICENSE              # MIT License
        ├── hardware/
        │   ├── 3d-models/       # GLB, STL, STEP, 3MF, DXF, PLT, A4 PDF, CAD/Blender source
        │   ├── pcb/             # KiCad project/sch/pcb, Gerbers, CPL, schematic PDF
        │   └── bom.csv          # Standardized BOM
        ├── firmware/            # ESP-IDF / PlatformIO firmware & tests (if applicable)
        ├── software/            # Web UI / simulator / companion scripts (if applicable)
        └── docs/
            ├── assembly-guide.md
            └── images/
                └── thumb.jpg    # Compressed preview thumbnail (<= 350 KB)
```

## 3. API & Ingestion Contract (`https://guild.vcorp.ai`)
- `POST /mcp` (`Authorization: Bearer <token>`):
  - `whoami`: verify `authenticated: true`, `role: "publisher"`, `author_name: "Creative Guild Official"`.
  - `upload_asset`: small assets (≤ 6 MB) or `POST /api/assets` (`multipart/form-data`, ≤ 50 MB) for thumbs, models, and files → returns `{ url: "/assets/..." }`.
  - `upsert_project`: idempotent publish keyed by `slug`, with 4 phases (`design`, `prototype`, `manufacturing`, `product`), real `bom`, `cost_estimate`, `difficulty` (1–5), `license: "MIT"`, `thumbnail`, `github_url`.
  - `list_projects` (`limit: 100`) & `delete_project` (admin cleanup of 8 legacy sample slugs).
- `GET /api/projects?limit=100`: dynamic no-store verification (`total === 32`).

## 4. Verification Matrix
| Check | Scope | Target |
|---|---|---|
| Repo completeness | 32/32 slugs, README, LICENSE, thumb.jpg (≤350KB), BOM, all files <50MB | 100% pass |
| Secret & hygiene scan | `gitleaks` via `dev-check.mjs` on entire repo | 0 leaks |
| GitHub push | `main` branch of `wizd/creative-guild-projects` (fast-forward, no force-push) | Synced |
| MCP ingestion | All 32 projects uploaded via `/api/assets` + `/mcp` `upsert_project`, 8 samples removed | `total === 32`, 0 samples |
| Online E2E (Playwright) | `/zh` & `/en` pagination/filter/search, 32/32 thumbs `HTTP 200` + `naturalWidth > 0`, 7-category detail pages (STL/GLB 3D, BOM, GitHub `HTTP 200`, 0 console errors) | 100% pass |
| Restart persistence | `docker compose up -d --force-recreate --wait` on `192.168.7.32` + post-restart API & `/assets/...` HTTP 200 check | `total === 32`, assets intact |
