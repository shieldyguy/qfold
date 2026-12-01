// raster: the inner loop of qfold/render.py, in C.
//
// render.py draws every triangle into a depth buffer; in Python that is one
// interpreter pass per triangle, minutes for an assembly with real part
// models in it. This is the same arithmetic in the same order, so a picture
// comes out the same to the pixel. render.py loads it when it has been built
// (kernel/build.sh) and falls back to its own loop when it has not.
#include <math.h>
#include <stdint.h>

void qfold_raster(long n, const double* X, const double* Y, const double* Z, const double* nrm,
                  const double* shade, const uint8_t* keep, const double* base, int32_t mid,
                  long W, long H, double* depth, double* color, double* nbuf, int32_t* idbuf) {
  for (long i = 0; i < n; ++i) {
    if (!keep[i]) continue;
    const double* x = X + 3 * i;
    const double* y = Y + 3 * i;
    const double* z = Z + 3 * i;
    double xmin = fmin(x[0], fmin(x[1], x[2])), xmax = fmax(x[0], fmax(x[1], x[2]));
    double ymin = fmin(y[0], fmin(y[1], y[2])), ymax = fmax(y[0], fmax(y[1], y[2]));
    if (!(xmax >= -1 && xmin <= W + 1 && ymax >= -1 && ymin <= H + 1)) continue;  // off the picture, or NaN
    long x0 = (long)floor(xmin), x1 = (long)ceil(xmax), y0 = (long)floor(ymin), y1 = (long)ceil(ymax);
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > W - 1) x1 = W - 1;
    if (y1 > H - 1) y1 = H - 1;
    if (x0 > x1 || y0 > y1) continue;
    const double d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2]);
    if (fabs(d) < 1e-12) continue;
    double c[3];
    for (int k = 0; k < 3; ++k) {
      c[k] = base[k] * shade[i];
      c[k] = c[k] < 0 ? 0 : c[k] > 1 ? 1 : c[k];
    }
    for (long py = y0; py <= y1; ++py) {
      const double fy = py + 0.5;
      for (long px = x0; px <= x1; ++px) {
        const double fx = px + 0.5;
        const double w0 = ((y[1] - y[2]) * (fx - x[2]) + (x[2] - x[1]) * (fy - y[2])) / d;
        const double w1 = ((y[2] - y[0]) * (fx - x[2]) + (x[0] - x[2]) * (fy - y[2])) / d;
        const double w2 = 1 - w0 - w1;
        if (!(w0 >= -1e-9 && w1 >= -1e-9 && w2 >= -1e-9)) continue;
        const double zz = w0 * z[0] + w1 * z[1] + w2 * z[2];
        const long at = py * W + px;
        if (!(zz > depth[at])) continue;
        depth[at] = zz;
        for (int k = 0; k < 3; ++k) {
          color[3 * at + k] = c[k];
          nbuf[3 * at + k] = nrm[3 * i + k];
        }
        idbuf[at] = mid;
      }
    }
  }
}
