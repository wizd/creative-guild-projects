# HaloThermostat · Rev A · connection plan before meshing

All figures in mm. Looking into the display, x right, y up, d from wall toward viewer. Each separable solid stays closed. Min. volumetric overlap across finished parts = 0. Use machined seats and running clearances, never fuse the rotor to the stator. Nominal contact at a dry bearing or glued plane is permitted. Check seat projections and depths with assembly_helpers, then verify mesh edges, signed volume, intersections and export dimensions independently.

|Mate|Contact / clearance|Retention|
|---|---|---|
|Wall → A01 dock|d 0–4.4, Ø77.2, (±30,0) Ø4.6, counterbore Ø9.2 × 2.5|Low head fasteners, head ≤2.3. Optional T01 90×90 or T02 78×120 trim behind dock at d −4…0. Only one fitted.|
|A01 → B01 carrier|d 4.4, four Ø8×2 magnets in Ø8.3 × 2.05 seats opposed by Ø8×1 keepers in Ø8.3 × 1.05 seats at (±19,±17)|Epoxy under inserts. Ø3 × 5 keys at (−26,8),(23,−10), blind seats start d 2.2, Ø3.5 receivers through B01.|
|A01 → A02 terminal → B01 → PCB|Central dock aperture 22×12, terminal flange sits on d 4.4, tray opening 26×16; four Ø1 pins at 2.54 pitch plug into insulated blind socket on PCB rear|Terminal fixed on wall, mating along d. Open rear wiring access.|
|B01 → vent carrier → sleeve|d 4.4–7.6 → 7.6–12.6 → 12.6–24.8; through-slots in vent wall|Bond annular lands. Bottom sensor island stands on tray in U baffle, peripheral inlet clear.|
|B01 → four pedestals → main board → screen support → panel|d 7.6 → 14.5 → 16.1 → 22.9 → 26.5; PCB Ø72, sleeve ID73|Insulating adhesive, slotted support for flex tail.|
|Stator → rotor|Ø76.5 journal in Ø77.4 bore, 0.45 radial. Lower washer d 12.6–13.1 on fixed flange. Rotor d 13.1–28.0. Upper washer d 24.45–24.70 below fixed cap at 24.8|0.10 axial play at top. Captive shoulder at R40.05 behind cap R39.75 (step to R38.7). Install cap last.|
|Rotor → encoder → read head|96 alternating axial poles on underside, R39.1–40.9, d 13.1–14.3. Hall pair on fixed flange, d 12.6 top, nominal air gap 0.5|Bond in annular recess, recessed sensor insert.|
|Cap → glass / IR|R27 clear bore, glass R26.9 sits d 26.5, smoked IR window at (0,−32) through cap, emitter/receiver tower on board|Optical adhesive on panel and masked IR perimeter.|
