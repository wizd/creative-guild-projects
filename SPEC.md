# Creative Guild Projects Monorepo — Specification (`SPEC.md`)

## 1. Scope & Deliverables
This repository (`https://github.com/wizd/creative-guild-projects`) is the canonical MIT-licensed open-source monorepo hosting all **104 Creative Guild maker projects** (`#01`–`#104`: Batch 1 `#01–#28` + Batch 2 `#29–#56` + Batch 3 `#57–#104`) across all 6 platform categories (`3d-print: 22`, `plush: 11`, `electronics: 24`, `mechanical: 11`, `hybrid: 22`, `online-service: 14`), plus the reusable, idempotent MCP ingestion CLI (`scripts/mcp-ingest.mjs`) that publishes all 104 projects and their binary assets dynamically to `https://guild.vcorp.ai`.

### Deliverables
1. **104 Complete Open-Source Projects (`projects/<slug>/`)**:
   - **Batch 1 (`#01–#28`)** & **Batch 2 (`#29–#56`)**: 56 open-source projects across all 6 active categories.
   - **Batch 3 (`#57–#104`)**: 48 independent MIT open-source projects inspired by Walmart & Amazon best-selling consumer electronics and accessories across all 6 active categories:
     - `electronics` (16): `#57` FindTag BLE, `#58` WattMeter PD, `#59` CellCheck Pro, `#60` AutoScan OBD2, `#61` KVM-Switch 2C, `#62` SoundCalm Mini, `#63` HiFiDesk DAC, `#64` PocketMeter DMM, `#65` AirTally, `#66` UniRemote IR, `#67` SpinDrive Mini, `#68` FM-Link Car, `#69` SolarAlert Radio, `#70` LaserTape Mini, `#71` CleanTimer Pro, `#72` StudyFocus Cube
     - `hybrid` (8, dual-stage mechanical + electronics/firmware merged): `#73` StreamKey LCD, `#74` AmbiSync RGBIC, `#75` TrackCam AI, `#76` RetroByte Pocket, `#77` GrillSense Pro, `#78` PrintMate Mini, `#79` QuadMic USB, `#80` AirPump Digital
     - `online-service` (6, dual-stage mechanical + hardware/self-hosted web merged): `#81` SmartPlug Meter, `#82` AquaGuard Hub, `#83` HaloThermostat, `#84` CloudFrame Touch, `#85` LocalCam Monitor, `#86` DockPower 140
     - `3d-print` (10): `#87` AeroCool Stand, `#88` SnapDrive Mount, `#89` GameTower Dock, `#90` TagArmor Kit, `#91` CableVault Tray, `#92` FoldCharge Trio, `#93` StudioTilt Pair, `#94` Headphone Arch, `#95` DeskTower Dock, `#96` CamRing Rig
     - `mechanical` (5): `#97` StealthArm LP, `#98` SwitchLab 9, `#99` CineFocus Gear, `#100` CounterArm Desk, `#101` VinylBath Spin
     - `plush` (3): `#102` PillowTab, `#103` CozyCase Switch, `#104` TechRoll Plush
   - Every Batch 3 project includes bilingual `README.md` (unified complete-product titles, zero Phase 1/2 split), MIT `LICENSE`, compressed RGB JPEG thumbnail `docs/images/thumb.jpg` (≤ 350 KB), valid binary glTF 2.0 `.glb` (strictly ≤ 15 MB, zero Draco/meshopt, compatible with WebGL2 & Canvas 2D software renderer), standardized `hardware/bom.csv`, `docs/assembly-guide.md` (+ `docs/firmware-pcb-guide.md` for merged dual-stage projects), and complete engineering source files (all files strictly < 50 MB, zero empty files).
2. **Updated Root Catalog (`README.md`)**:
   - Complete 104-project catalog table and exact 6-category breakdown (`22 / 11 / 24 / 11 / 22 / 14`).
3. **Idempotent MCP Ingestion Tool (`scripts/mcp-ingest.mjs`)**:
   - Reads `GUILD_API_URL` and `GUILD_API_TOKEN` exclusively from environment variables (zero hardcoded secrets).
   - Strictly enforces the 6-category whitelist (`3d-print`, `plush`, `electronics`, `mechanical`, `hybrid`, `online-service`) and rejects unsupported categories.
   - Supports `--batch 1|2|3`, `--only <slugs>`, `--sync-engineering <slug_or_manifest>`, `--dry-run`, `--verify` (paginated across `>100` items asserting 104/104 integrity and strict 6-category `counts`), and `--report <path>`.
   - Publishes thumbnails (`upload_asset`, `kind=thumb`), 3D models (`POST /api/assets`, `kind=model`, `.glb`/`.stl` ≤ 15 MB), high-res engineering drawings (`POST /api/assets`, `kind=image`, ≤ 15 MB), engineering deliverables (`POST /api/assets`, `kind=file`), and full bilingual project metadata (`upsert_project` / `update_project`).

## 2. Directory Layout
```text
creative-guild-projects/
├── LICENSE
├── README.md                    # 104-project catalog & 6-category stats
├── SPEC.md                      # This architecture & contract spec
├── .gitleaks.toml               # Secret-scanning allowlist for non-secret CAD/pattern identifiers
├── scripts/
│   └── mcp-ingest.mjs           # Reusable, idempotent MCP & /api/assets publisher CLI (104 projects)
└── projects/
    └── <slug>/                  # 104 directories (#01-#104)
        ├── README.md            # Bilingual overview, BOM, cost, difficulty, file links
        ├── LICENSE              # MIT License
        ├── hardware/
        │   ├── 3d-models/       # GLB (<=15MB), STL, STEP, 3MF, DXF, PLT, A4 PDF, CAD/Blender source
        │   ├── pcb/             # KiCad project/sch/pcb, Gerbers, CPL, schematic PDF/SVG
        │   └── bom.csv          # Standardized BOM
        ├── eda_lceda_revA/      # Optional verified EasyEDA Pro cloud archive (0-ERC schematic, LCSC BOARD_BOM, VERIFICATION.json, DXF clearance)
        ├── engineering_spec.json # Optional lossless --sync-engineering manifest (scenes, pcb, assembly, pins, qc_gates, phase_files)
        ├── firmware/            # ESP-IDF / nRF / RP2040 / PlatformIO firmware & tests (if applicable)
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
  - `upload_asset` (`kind=thumb`) & `POST /api/assets` (`multipart/form-data`, `kind=model|file|image`, ≤ 50 MB / 15 MB for image) → returns `{ url: "/assets/..." }`.
  - `upsert_project` / `update_project`: idempotent publish keyed by `slug`, strictly limited to the 6 whitelisted categories, with 4 phases (`design`, `prototype`, `manufacturing`, `product`), real `bom`, `cost_estimate`, `difficulty` (1–5), `license: "MIT"`, `thumbnail`, `github_url`, and optional `engineering_spec`.
  - `--sync-engineering <slug>` supports `eda_lceda_revA/BOARD_BOM.csv` (`unit_cny`, `smt_class`, `planned_side`, `item_url`, `role`, `store_status`) and structured object `board_size_mm` in `VERIFICATION.json`, and enforces an honesty gate: `pcb.fab_ready: false` must never be marketed as fab-ready or inflate `featureCounts.lceda_pcb`.
  - `list_projects` (`limit: 100`, paginated via `offset: 0, 100, ...`): verify `total === 104`.
- `GET /healthz`: returns `{"ok":true,"projects":104}`.
- `GET /api/projects?limit=100&offset=0` & `offset=100`: dynamic no-store verification (`total === 104`, 6-category counts `22/11/24/11/22/14`).

## 4. Verification Matrix
| Check | Scope | Target |
|---|---|---|
| Repo completeness | 104/104 slugs, README, LICENSE, thumb.jpg (≤350KB), BOM, all files <50MB, all Batch 3 GLBs ≤15MB | 100% pass |
| Engineering sync contract | `node --test scripts/test-sync-engineering.mjs` | 100% pass (#65 Rev A archive + #66/#81 Wave 1 regression + #84 PocketBit Retro 6-plate/3-scene/H0–H6 HOLD/6-RF-conflict lossless archive, `fab_ready: false`) |
| Secret & hygiene scan | `gitleaks` on entire repo | 0 leaks |
| GitHub push | `main` branch of `wizd/creative-guild-projects` (fast-forward, no force-push) | Synced |
| MCP verification | `node scripts/mcp-ingest.mjs --verify` against `https://guild.vcorp.ai` | `104/104`, 6 categories only, 0 missing, 0 extra |
| Online E2E (Playwright) | `/zh` & `/en` pagination, 6-category filter & search, 3D preview & 375px mobile | 100% pass, 0 console errors |
| Restart persistence | `docker compose up -d --force-recreate --wait` on `192.168.7.32` + post-restart `/healthz` (`104`) & `/assets/...` HTTP 200 check | `total === 104`, assets intact |
