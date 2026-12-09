#ifndef BLUR_H
#define BLUR_H

#define MAX_PATH_LENGTH 512

// validated in the TUI; kept here so every backend sees the same limits
#define MAX_STRENGTH 20
#define MAX_WORKERS 64

// total window samples per image above this are rejected in main
#define MAX_TOTAL_SAMPLES 10000000000ULL

typedef struct {
    char input_path[MAX_PATH_LENGTH];
    char output_path[MAX_PATH_LENGTH];
    int strength;      // user input
    int diameter;      // kernel side length: 2 * half_width + 1
    int sample_count;  // diameter * diameter
    int implementation;
    int workers; // configure openMP and mpi thread/processors count
    int block_size; // configure CUDA count
} BlurConfig;

int calculateBlurParams(BlurConfig *blur);

#endif
