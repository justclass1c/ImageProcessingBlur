#include "../headers/openmp_blur.h"
#include "../headers/image.h"
#include <omp.h>

void openmp_blur(const Image *src, Image *dst, const BlurConfig *blur) {

    int width = src->width;
    int height = src->height;
    int radius = blur -> diameter / 2;
    int sample_count = blur -> sample_count;
    int threads = blur -> workers;

    const unsigned char *image = src->pixels;
    unsigned char *output = dst->pixels;

    // MSVC only implements OpenMP 2.0, which does not have collapse()
    // and requires the loop variables to be declared before the loop.
    int x, y;

#if defined(_MSC_VER)
#pragma omp parallel for private(y) num_threads(threads)
#else
#pragma omp parallel for collapse(2) num_threads(threads)
#endif
    for (x = 0; x < width; x++) {
        for (y = 0; y < height; y++) {
            int sum_r = 0, sum_g = 0, sum_b = 0;

            // dx and dy represents offset, affected by radius
            // start from -radius, as we need to read a targeted pixel (image[x*y]) and the neighbouring pixels around it
            for (int dx = -radius; dx <= radius; dx++) {
                for (int dy = -radius; dy <= radius; dy++) {
                    int offset_x = x + dx;
                    int offset_y = y + dy;

                    // ensure pixel traversal stays within the image and not exceed image border
                    if (offset_x < 0) offset_x = 0;
                    if (offset_x >= width) offset_x = width - 1;
                    if (offset_y < 0) offset_y = 0;
                    if (offset_y >= height) offset_y = height - 1;

                    int offset_pixel = offset_y * width + offset_x;

                    // multiply by 3 since there are three values in colours: R G B.
                    int offset_colour = offset_pixel * 3;

                    // sum up rgb values of that pixel
                    sum_r += image[offset_colour];
                    sum_g += image[offset_colour + 1];
                    sum_b += image[offset_colour + 2];
                }
            }

            // calculate average of rgb values
            int average_r = sum_r / sample_count;
            int average_g = sum_g / sample_count;
            int average_b = sum_b / sample_count;

            // store rgb values for one pixel
            int output_pixel = (y * width + x) * 3;
            output[output_pixel] = average_r;
            output[output_pixel + 1] = average_g;
            output[output_pixel + 2] = average_b;
        }
    }
}
