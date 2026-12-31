#ifndef MAILGUARD_INDOOR_BOARD_PINS_H
#define MAILGUARD_INDOOR_BOARD_PINS_H

/* Exact GPIO mapping matching hardware/indoor-dock-pcb/mailguard-dock.kicad_sch */
#define MG_DOCK_PIN_BTN_RESET     3  /* Active-low 6x6x7mm top confirmation tactile SW1 */
#define MG_DOCK_PIN_LED_WW_PWM    4  /* Warm-white/amber front diffuser N-MOSFET Q3 */
#define MG_DOCK_PIN_LED_GRN_PWM   5  /* Green confirmation/status N-MOSFET Q4 */
#define MG_DOCK_PIN_SERVO_PWM     6  /* 50Hz PWM to 3.7g micro servo (SG90 compatible) */
#define MG_DOCK_PIN_SERVO_PWR_EN  7  /* Active-high gate to Q2/Q1 high-side V_SERVO switch */

#endif /* MAILGUARD_INDOOR_BOARD_PINS_H */
