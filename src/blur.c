#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include "../headers/blur.h"

// Compute the shared kernel parameters once, using 64-bit intermediates so
// large inputs fail cleanly instead of overflowing and writing nonsense.
// Returns 0 on success, 1 if the parameters cannot fit in BlurConfig's ints.
int calculateBlurParams(BlurConfig *blur) {
    // defensive: the TUI normally enforces this, but any caller can pass junk
    if (blur -> strength < 1 || blur -> strength > MAX_STRENGTH) {
        fprintf(stderr, "Error: blur strength %d is out of range (1-%d).\n",
                blur -> strength, MAX_STRENGTH);
        return 1;
    }

    int64_t scaled_strength = (int64_t)blur -> strength * 3;
    int64_t half_width = scaled_strength * scaled_strength;
    int64_t diameter = 2 * half_width + 1;
    int64_t sample_count = diameter * diameter;

    if (diameter > INT_MAX || sample_count > INT_MAX) {
        fprintf(stderr, "Error: blur strength %d is too large (kernel does not fit).\n",
                blur -> strength);
        return 1;
    }

    blur -> diameter = (int)diameter;
    blur -> sample_count = (int)sample_count;
    return 0;
}
