# BiasSync TV — KiCad 8/9 Hardware Verification & Production Makefile
# Run `make verify` in any Python 3 environment.
# Run `make kicad-check` on a desktop/EDA environment with KiCad 8/9 (`kicad-cli`) installed.

SCH := biassync_tv.kicad_sch
PCB := biassync_tv.kicad_pcb
PROD := production

.PHONY: generate verify kicad-check kicad-gerbers

generate:
	python3 scripts/generate_kicad_project.py

verify: generate
	python3 scripts/verify_pcb_hardware.py

kicad-check:
	kicad-cli sch erc --exit-code-violations --format json -o $(PROD)/kicad_erc_report.json $(SCH)
	kicad-cli pcb drc --exit-code-violations --format json -o $(PROD)/kicad_drc_report.json $(PCB)

kicad-gerbers:
	kicad-cli pcb export gerbers -o $(PROD)/gerbers_kicad/ --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" $(PCB)
	kicad-cli pcb export drill -o $(PROD)/gerbers_kicad/ --format excellon --excellon-units mm $(PCB)
