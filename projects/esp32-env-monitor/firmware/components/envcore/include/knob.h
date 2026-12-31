#pragma once
/* Convert a free-running quadrature count into detent steps; keeps the remainder in *residual. */
int knob_steps(int delta_count, int counts_per_detent, int *residual);
