.PHONY: generate verify kicad-check

generate:
	python3 scripts/generate_boards.py

verify:
	python3 scripts/verify_boards.py

# Run locally with KiCad 8/9 CLI installed before submitting Gerbers to JLCPCB:
kicad-check:
	kicad-cli sch erc --severity-error --exit-code-violations field-sensor-pcb/mailguard-field.kicad_sch -o field-sensor-pcb/production/erc-field.json
	kicad-cli pcb drc --severity-error --exit-code-violations field-sensor-pcb/mailguard-field.kicad_pcb -o field-sensor-pcb/production/drc-field.json
	kicad-cli sch erc --severity-error --exit-code-violations indoor-dock-pcb/mailguard-dock.kicad_sch -o indoor-dock-pcb/production/erc-dock.json
	kicad-cli pcb drc --severity-error --exit-code-violations indoor-dock-pcb/mailguard-dock.kicad_pcb -o indoor-dock-pcb/production/drc-dock.json
