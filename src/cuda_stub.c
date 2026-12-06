/* Fallback for builds that cannot link the real CUDA kernel.
 *
 * main.c always calls cuda_blur(), the same way it always calls
 * openmp_blur(), so a build without CUDA still needs the symbol.
 * The 32-bit MPI build is the case here: MS-MPI ships x86 only and the
 * CUDA toolkit has no 32-bit Windows support. MinGW make builds on
 * Windows use this file too, because MinGW cannot link nvcc/MSVC objects.
 *
 * Select implementation 4 in such a binary and this stub reports that
 * CUDA is missing, exactly like the old #else branch in main.c did.
 */
#include <stdio.h>
#include "../headers/cuda_blur.h"

int cuda_blur(const Image *src, Image *dst, const BlurConfig *blur) {
    (void)src;
    (void)dst;
    (void)blur;
    fprintf(stderr, "This build has no CUDA support. Use the 64-bit main.exe (build.bat cuda).\n");
    return 1;
}
