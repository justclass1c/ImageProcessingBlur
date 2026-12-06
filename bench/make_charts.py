import json
import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\Users\user\Desktop\ass\C\bench"
with open(os.path.join(ROOT, "results.json")) as f:
    R = json.load(f)

W, H = 1150, 720
LEFT, RIGHT, TOP, BOTTOM = 115, 45, 90, 120


def font(size, bold=False):
    path = r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"
    return ImageFont.truetype(path, size)


def ylabel(img, draw, text):
    f = font(20)
    box = draw.textbbox((0, 0), text, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    tmp = Image.new("RGBA", (tw + 4, th + 4), (255, 255, 255, 0))
    ImageDraw.Draw(tmp).text((2, 2), text, font=f, fill=(20, 20, 20))
    tmp = tmp.rotate(90, expand=True)
    img.paste(tmp, (12, (TOP + H - BOTTOM) // 2 - tmp.height // 2), tmp)


def axis_frame(draw, img, title, xlabel, ylabel_text, xmin, xmax, xlog,
               ymin, ymax, ylog, xticks, yticks, xfmt, yfmt):
    draw.rectangle([LEFT, TOP, W - RIGHT, H - BOTTOM], outline=(40, 40, 40), width=2)
    draw.text(((LEFT + W - RIGHT) / 2, 34), title, anchor="mm", font=font(25, True), fill=(20, 20, 20))
    draw.text(((LEFT + W - RIGHT) / 2, H - 26), xlabel, anchor="mm", font=font(20), fill=(20, 20, 20))
    ylabel(img, draw, ylabel_text)

    pw = W - RIGHT - LEFT
    ph = H - BOTTOM - TOP

    if xlog:
        xlo, xhi = math.log10(xmin), math.log10(xmax)

        def X(v):
            return LEFT + (math.log10(v) - xlo) / (xhi - xlo) * pw
    else:
        def X(v):
            return LEFT + (v - xmin) / (xmax - xmin) * pw

    if ylog:
        ylo, yhi = math.log10(ymin), math.log10(ymax)

        def Y(v):
            return TOP + ph - (math.log10(v) - ylo) / (yhi - ylo) * ph
    else:
        def Y(v):
            return TOP + ph - (v - ymin) / (ymax - ymin) * ph

    for t in yticks:
        y = Y(t)
        draw.line([LEFT, y, W - RIGHT, y], fill=(228, 228, 228), width=1)
        draw.text((LEFT - 12, y), yfmt(t), anchor="rm", font=font(17), fill=(40, 40, 40))
    for t in xticks:
        x = X(t)
        draw.line([x, TOP, x, H - BOTTOM], fill=(238, 238, 238), width=1)
        draw.text((x, H - BOTTOM + 12), xfmt(t), anchor="ma", font=font(15), fill=(40, 40, 40))
    return pw, ph, X, Y


def series(draw, xs, ys, X, Y, colour, marker, label, legend_xy):
    pts = [(X(x), Y(y)) for x, y in zip(xs, ys)]
    draw.line(pts, fill=colour, width=3)
    r = 6
    for x, y in pts:
        if marker == "circle":
            draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=colour, width=3)
        elif marker == "square":
            draw.rectangle([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=colour, width=3)
        elif marker == "diamond":
            draw.polygon([(x, y - r - 1), (x + r + 1, y), (x, y + r + 1), (x - r - 1, y)],
                         fill=(255, 255, 255), outline=colour)
        else:
            draw.polygon([(x, y - r - 1), (x + r + 1, y + r), (x - r - 1, y + r)],
                         fill=(255, 255, 255), outline=colour)
    lx, ly = legend_xy
    draw.line([lx, ly, lx + 34, ly], fill=colour, width=3)
    draw.text((lx + 42, ly), label, anchor="lm", font=font(18), fill=(30, 30, 30))


def short(pixels):
    if pixels >= 1_000_000:
        return f"{pixels / 1_000_000:.2f}M"
    return f"{pixels / 1000:.1f}k"


def time_fmt(t):
    if t >= 10:
        return f"{t:.0f}"
    if t >= 1:
        return f"{t:g}"
    return f"{t:g}"


def chart_pixels():
    rows = R["openmp_pixels"]
    mpi = {r["pixels"]: r for r in R["mpi_pixels"]}
    cuda = {r["pixels"]: r for r in R["cuda_pixels"]}
    xs = [r["pixels"] for r in rows]
    ts = [r["Ts"] for r in rows]
    to = [r["Tp"] for r in rows]
    tm = [mpi[r["pixels"]]["Tp"] for r in rows]
    tc = [cuda[r["pixels"]]["Tp"] for r in rows]
    xmin, xmax = 50000, 2_100_000
    ymin, ymax = 0.002, 100.0
    yticks = [0.01, 0.1, 1, 10, 100]

    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def xfmt(t):
        res = next(r["resolution"] for r in rows if r["pixels"] == t)
        return f"{short(t)}\n{res}"

    pw, ph, X, Y = axis_frame(
        d, img,
        "Blur time vs image size - all implementations  (strength = 2, average of 5 runs)",
        "Number of pixels (log scale; resolution below)", "Time (s, log scale)",
        xmin, xmax, True, ymin, ymax, True, xs, yticks, xfmt, time_fmt,
    )
    series(d, xs, ts, X, Y, (31, 90, 190), "circle", "Ts  sequential (1 thread)",
           (LEFT + 25, TOP + 35))
    series(d, xs, to, X, Y, (200, 60, 45), "square", "Tp  OpenMP, 4 threads",
           (LEFT + 25, TOP + 72))
    series(d, xs, tm, X, Y, (30, 140, 80), "triangle", "Tp  MPI, 8 processes",
           (LEFT + 25, TOP + 109))
    series(d, xs, tc, X, Y, (235, 145, 20), "diamond", "Tp  CUDA, 1 SM (128 cores)",
           (LEFT + 25, TOP + 146))
    img.save(os.path.join(ROOT, "graph_pixels.png"))


def chart_scaling():
    o = R["openmp_scaling"]
    m = R["mpi_scaling"]
    xs = [r["workers"] for r in o]
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    pw, ph, X, Y = axis_frame(
        d, img,
        "Scalability on 480x270 (129,600 px), strength = 2, average of 5 runs",
        "Threads (OpenMP) / processes (MPI)", "Tp (s)",
        0, 18, False, 0, 1.4, False, [0, 4, 8, 12, 16],
        [i / 10 for i in range(0, 15, 2)],
        lambda t: f"{int(t)}", lambda t: f"{t:.1f}",
    )
    series(d, xs, [r["Tp"] for r in o], X, Y, (200, 60, 45), "square",
           "OpenMP threads", (LEFT + 30, H - BOTTOM - 75))
    series(d, xs, [r["Tp"] for r in m], X, Y, (30, 140, 80), "triangle",
           "MPI processes", (LEFT + 30, H - BOTTOM - 38))
    img.save(os.path.join(ROOT, "graph_scaling.png"))


chart_pixels()
chart_scaling()
print("saved graph_pixels.png, graph_scaling.png")
