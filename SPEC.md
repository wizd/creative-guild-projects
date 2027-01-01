# Creative Guild Projects Monorepo — Specification (`SPEC.md`)

## 1. Scope & Deliverables
This repository (`https://github.com/wizd/creative-guild-projects`) is the canonical MIT-licensed open-source monorepo hosting all **114 Creative Guild maker projects** (`#01`–`#114`: Batch 1 `#01–#32` + Batch 2 `#33–#64` + Batch 3 `#65–#114`) across all 7 platform categories (`3d-print: 22`, `plush: 11`, `papercraft: 10`, `electronics: 24`, `mechanical: 11`, `hybrid: 22`, `online-service: 14`), plus the reusable, idempotent MCP ingestion CLI (`scripts/mcp-ingest.mjs`) that publishes all 114 projects and their binary assets dynamically to `https://guild.vcorp.ai`.

### Deliverables
1. **114 Complete Open-Source Projects (`projects/<slug>/`)**:
   - **Batch 1 (`#01–#32`)** & **Batch 2 (`#33–#64`)**: All 64 existing projects preserved verbatim with zero breaking changes.
   - **Batch 3 (`#65–#114`)**: 50 new independent MIT open-source projects inspired by Walmart & Amazon best-selling consumer electronics and accessories across all 7 categories:
     - `electronics` (16): `#65` FindTag BLE, `#66` WattMeter PD, `#67` CellCheck Pro, `#68` AutoScan OBD2, `#69` KVM-Switch 2C, `#70` SoundCalm Mini, `#71` HiFiDesk DAC, `#72` PocketMeter DMM, `#73` AirTally, `#74` UniRemote IR, `#75` SpinDrive Mini, `#76` FM-Link Car, `#77` SolarAlert Radio, `#78` LaserTape Mini, `#79` CleanTimer Pro, `#80` StudyFocus Cube
     - `hybrid` (8, dual-stage mechanical + electronics/firmware merged): `#81` StreamKey LCD, `#82` AmbiSync RGBIC, `#83` TrackCam AI, `#84` RetroByte Pocket, `#85` GrillSense Pro, `#86` PrintMate Mini, `#87` QuadMic USB, `#88` AirPump Digital
     - `online-service` (6, dual-stage mechanical + hardware/self-hosted web merged): `#89` SmartPlug Meter, `#90` AquaGuard Hub, `#91` HaloThermostat, `#92` CloudFrame Touch, `#93` LocalCam Monitor, `#94` DockPower 140
     - `3d-print` (10): `#95` AeroCool Stand, `#96` SnapDrive Mount, `#97` GameTower Dock, `#98` TagArmor Kit, `#99` CableVault Tray, `#100` FoldCharge Trio, `#101` StudioTilt Pair, `#102` Headphone Arch, `#103` DeskTower Dock, `#104` CamRing Rig
     - `mechanical` (5): `#105` StealthArm LP, `#106` SwitchLab 9, `#107` CineFocus Gear, `#108` CounterArm Desk, `#109` VinylBath Spin
     - `plush` (3): `#110` PillowTab, `#111` CozyCase Switch, `#112` TechRoll Plush
     - `papercraft` (2): `#113` BoomHorn Retro, `#114` LumiFold Shade
   - Every Batch 3 project includes bilingual `README.md` (unified complete-product titles, zero Phase 1/2 split), MIT `LICENSE`, compressed RGB JPEG thumbnail `docs/images/thumb.jpg` (≤ 350 KB), valid binary glTF 2.0 `.glb` (strictly ≤ 15 MB, zero Draco/meshopt, compatible with WebGL2 & Canvas 2D software renderer), standardized `hardware/bom.csv`, `docs/assembly-guide.md` (+ `docs/firmware-pcb-guide.md` for merged dual-stage projects), and complete engineering source files (all files strictly < 50 MB, zero empty files).
2. **Updated Root Catalog (`README.md`)**:
   - Complete 114-project catalog table and exact 7-category breakdown (`22 / 11 / 10 / 24 / 11 / 22 / 14`).
3. **Idempotent MCP Ingestion Tool (`scripts/mcp-ingest.mjs`)**:
   - Reads `GUILD_API_URL` and `GUILD_API_TOKEN` exclusively from environment variables (zero hardcoded secrets).
   - Supports `--batch 1|2|3`, `--only <slugs>`, `--dry-run`, `--verify` (paginated across `>100` items asserting 114/114 integrity), and `--report <path>`.
   - Publishes thumbnails (`upload_asset`, `kind=thumb`), 3D models (`POST /api/assets`, `kind=model`, `.glb`/`.stl` ≤ 15 MB), engineering deliverables (`POST /api/assets`, `kind=file`), and full bilingual project metadata (`upsert_project`).

## 2. Directory Layout
```text
creative-guild-projects/
├── LICENSE
├── README.md                    # 114-project catalog & 7-category stats
├── SPEC.md                      # This architecture & contract spec
├── .gitleaks.toml               # Secret-scanning allowlist for non-secret CAD/pattern identifiers
├── scripts/
│   └── mcp-ingest.mjs           # Reusable, idempotent MCP & /api/assets publisher CLI (114 projects)
└── projects/
    └── <slug>/                  # 114 directories (#01-#114)
        ├── README.md            # Bilingual overview, BOM, cost, difficulty, file links
        ├── LICENSE              # MIT License
        ├── hardware/
        │   ├── 3d-models/       # GLB (<=15MB), STL, STEP, 3MF, DXF, PLT, A4 PDF, CAD/Blender source
        │   ├── pcb/             # KiCad project/sch/pcb, Gerbers, CPL, schematic PDF/SVG
        │   └── bom.csv          # Standardized BOM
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
  - `upload_asset` (`kind=thumb`) & `POST /api/assets` (`multipart/form-data`, `kind=model|file`, ≤ 50 MB) → returns `{ url: "/assets/..." }`.
  - `upsert_project`: idempotent publish keyed by `slug`, with 4 phases (`design`, `prototype`, `manufacturing`, `product`), real `bom`, `cost_estimate`, `difficulty` (1–5), `license: "MIT"`, `thumbnail`, `github_url`.
  - `list_projects` (`limit: 100`, paginated via `offset: 0, 100, ...`): verify `total === 114`.
- `GET /healthz`: returns `{"ok":true,"projects":114}`.
- `GET /api/projects?limit=100&offset=0` & `offset=100`: dynamic no-store verification (`total === 114`, category counts `22/11/10/24/11/22/14`).

## 4. Verification Matrix
| Check | Scope | Target |
|---|---|---|
| Repo completeness | 114/114 slugs, README, LICENSE, thumb.jpg (≤350KB), BOM, all files <50MB, all Batch 3 GLBs ≤15MB | 100% pass |
| Secret & hygiene scan | `gitleaks` via `dev-check.mjs` on entire repo | 0 leaks |
| GitHub push | `main` branch of `wizd/creative-guild-projects` (fast-forward, no force-push) | Synced |
| MCP ingestion | Batch 3 (#65–#114) uploaded via `/api/assets` + `/mcp` `upsert_project`, Batch 1+2 (#01–#64) untouched | `total === 114`, 0 duplicates, 0 samples |
| Online E2E (Playwright) | `/zh` & `/en` 5-page pagination (24→48→72→96→114), 7-category filter & search, 114/114 thumbs `HTTP 200` + `naturalWidth > 0`, all 50 Batch 3 3D models WebGL2 + ≥7 cross-category models `--disable-webgl --disable-webgl2` software 3D | 100% pass, 0 console errors |
| Real Chrome spot-check | 5 Batch 3 detail pages on user Chrome (`dev_VEQhvQF8Z1csubZo`), homepage count 114, 3D preview & GitHub HTTP 200 | 100% pass |
| Restart persistence | `docker compose up -d --force-recreate --wait` on `192.168.7.32` + post-restart `/healthz` (`114`) & `/assets/...` HTTP 200 check | `total === 114`, assets intact |
