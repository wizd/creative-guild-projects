#include "knob.h"

int knob_steps(int delta, int cpd, int *residual)
{
    *residual += delta;
    int steps = *residual / cpd;
    *residual -= steps * cpd;
    return steps;
}
