# Creative Guild Projects Monorepo — Specification (`SPEC.md`)

## 1. Scope & Deliverables
This repository (`https://github.com/wizd/creative-guild-projects`) is the canonical MIT-licensed open-source monorepo hosting all **64 Creative Guild maker projects** (`#01`–`#64`, Batch 1 `#01–#32` + Batch 2 `#33–#64`) across all 7 platform categories (`3d-print: 12`, `plush: 8`, `papercraft: 8`, `electronics: 8`, `mechanical: 6`, `hybrid: 14`, `online-service: 8`), plus the reusable, idempotent MCP ingestion script (`scripts/mcp-ingest.mjs`) that publishes all 64 projects and their binary assets dynamically to `https://guild.vcorp.ai`.

### Deliverables
1. **64 Complete Open-Source Projects (`projects/<slug>/`)**:
   - **Batch 1 (`#01–#32`)**: All 32 existing projects preserved verbatim with zero breaking changes.
   - **Batch 2 (`#33–#64`)**: 32 new MIT open-source projects across all 7 categories:
     - `3d-print` (6): `#33` GridDock, `#34` PocketBrew, `#35` CycloneBench, `#36` NeoRamen Nook, `#37` CampMast, `#38` MacroRail
     - `plush` (4): `#39` CalmCapy, `#40` SproutPal, `#41` ShibaFlip, `#42` RainPaws
     - `papercraft` (4): `#43` Alchemist's Library, `#44` OrigamiScope, `#45` MachiyaGlow, `#46` Clockwork Owl
     - `mechanical` (4): `#47` HelioOrrery, `#48` ArcanaBox, `#49` HelixWave, `#50` SplitFlap Counter
     - `electronics` (4): `#51` MacroDeck, `#52` PocketSynth, `#53` ZeroVault USB, `#54` MiniPSU
     - `hybrid` (6, Phase 1 + Phase 2 merged): `#55` MeshDeck, `#56` QuoteClock, `#57` MorseDot, `#58` SleepHalo, `#59` PipoCube, `#60` ZenSand Mini
     - `online-service` (4, Phase 1 + Phase 2 merged): `#61` VoiceCanvas, `#62` AirProbe, `#63` BrewFlow, `#64` MailGuard
   - Every Batch 2 project includes bilingual `README.md` (unified complete-product titles, no Phase 1/2 split), MIT `LICENSE`, compressed thumbnail `docs/images/thumb.jpg` (≤ 350 KB), valid binary `.glb` (strictly ≤ 15 MB, compatible with WebGL2 & Canvas 2D software renderer), `hardware/bom.csv`, `docs/assembly-guide.md`, and complete engineering source files (all files strictly < 50 MB).
2. **Updated Root Catalog (`README.md`)**:
   - Complete 64-project catalog table and exact 7-category breakdown (`12 / 8 / 8 / 8 / 6 / 14 / 8`).
3. **Idempotent MCP Ingestion Tool (`scripts/mcp-ingest.mjs`)**:
   - Reads `GUILD_API_URL` and `GUILD_API_TOKEN` exclusively from environment variables (zero hardcoded secrets).
   - Supports `--batch 1|2`, `--only <slugs>`, `--dry-run`, `--verify` (asserting 64/64 integrity), and `--report <path>`.
   - Publishes thumbnails (`upload_asset`, `kind=thumb`), 3D models (`POST /api/assets`, `kind=model`, `.glb`/`.stl` ≤ 15 MB), engineering deliverables (`POST /api/assets`, `kind=file`), and full bilingual project metadata (`upsert_project`).

## 2. Directory Layout
```text
creative-guild-projects/
├── LICENSE
├── README.md                    # 64-project catalog & 7-category stats
├── SPEC.md                      # This architecture & contract spec
├── .gitleaks.toml               # Secret-scanning allowlist for non-secret CAD/pattern identifiers
├── scripts/
│   └── mcp-ingest.mjs           # Reusable, idempotent MCP & /api/assets publisher CLI (64 projects)
└── projects/
    └── <slug>/                  # 64 directories (#01-#64)
        ├── README.md            # Bilingual overview, BOM, cost, difficulty, file links
        ├── LICENSE              # MIT License
        ├── hardware/
        │   ├── 3d-models/       # GLB (<=15MB), STL, STEP, 3MF, DXF, PLT, A4 PDF, CAD/Blender source
        │   ├── pcb/             # KiCad project/sch/pcb, Gerbers, CPL, schematic PDF
        │   └── bom.csv          # Standardized BOM
        ├── firmware/            # ESP-IDF / RP2040 / PlatformIO firmware & tests (if applicable)
        ├── software/            # Web UI / CLI / simulator / self-hosted server (if applicable)
        └── docs/
            ├── assembly-guide.md
            ├── firmware-pcb-guide.md  # Dual-stage electronics/firmware guide (if applicable)
            └── images/
                └── thumb.jpg    # Compressed preview thumbnail (<= 350 KB)
```

## 3. API & Ingestion Contract (`https://guild.vcorp.ai`)
- `POST /mcp` (`Authorization: Bearer <token>`):
  - `whoami`: verify `authenticated: true`, `role: "publisher"`, `author_name: "Creative Guild Official"`.
  - `upload_asset` (`kind=thumb`) & `POST /api/assets` (`multipart/form-data`, `kind=model|file`, ≤ 50 MB) → returns `{ url: "/assets/..." }`.
  - `upsert_project`: idempotent publish keyed by `slug`, with 4 phases (`design`, `prototype`, `manufacturing`, `product`), real `bom`, `cost_estimate`, `difficulty` (1–5), `license: "MIT"`, `thumbnail`, `github_url`.
  - `list_projects` (`limit: 100`): verify `total === 64`.
- `GET /healthz`: returns `{"ok":true,"projects":64}`.
- `GET /api/projects?limit=100`: dynamic no-store verification (`total === 64`, category counts `12/8/8/8/6/14/8`).

## 4. Verification Matrix
| Check | Scope | Target |
|---|---|---|
| Repo completeness | 64/64 slugs, README, LICENSE, thumb.jpg (≤350KB), BOM, all files <50MB, all Batch 2 GLBs ≤15MB | 100% pass |
| Secret & hygiene scan | `gitleaks` via `dev-check.mjs` on entire repo | 0 leaks |
| GitHub push | `main` branch of `wizd/creative-guild-projects` (fast-forward, no force-push) | Synced |
| MCP ingestion | Batch 2 (#33–#64) uploaded via `/api/assets` + `/mcp` `upsert_project`, Batch 1 (#01–#32) untouched | `total === 64`, 0 duplicates, 0 samples |
| Online E2E (Playwright) | `/zh` & `/en` 3-page pagination (24+24+16=64), 7-category filter & search, 64/64 thumbs `HTTP 200` + `naturalWidth > 0`, all Batch 2 3D models WebGL2 + ≥7 cross-category models `--disable-webgl --disable-webgl2` software 3D | 100% pass, 0 console errors |
| Real Chrome spot-check | 3–5 Batch 2 detail pages on user Chrome (`dev_VEQhvQF8Z1csubZo`), homepage count 64, 3D preview & GitHub HTTP 200 | 100% pass |
| Restart persistence | `docker compose up -d --force-recreate --wait` on `192.168.7.32` + post-restart `/healthz` (`64`) & `/assets/...` HTTP 200 check | `total === 64`, assets intact |
