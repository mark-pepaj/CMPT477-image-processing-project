import io
import os
import traceback

import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

# PySimpleGUI 5 needs a license key; FreeSimpleGUI is the free fork of 4.x with the same API
try:
    import FreeSimpleGUI as sg
except ImportError:
    import PySimpleGUI as sg

from Img import Img


W, H = 2048, 1024      # canvas size
BAR = 32               # title bar height
PAD = 8                # frame padding around the picture
MAX_TILE = 512         # longest side of a thumbnail on the canvas
CASCADE = 30           # offset for each new tile
BG = "#FFFFFF"


# ---------------------------------------------------------------- tiles

class Tile:
    """One image 'window' drawn on the canvas."""

    def __init__(self, img: Img, name: str, x: int, y: int):
        self.img = img
        self.name = name
        self.x, self.y = x, y
        self.png, (tw, th) = make_thumbnail(img)   # cached so redraws/drags are cheap
        self.w = tw + 2 * PAD
        self.h = BAR + th + PAD
        self.figures = []                            # graph figure ids, for moving

    def contains(self, px, py):
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h

    def on_bar(self, px, py):
        return self.contains(px, py) and py <= self.y + BAR

    def on_close(self, px, py):
        return self.on_bar(px, py) and px >= self.x + self.w - BAR


tiles: list[Tile] = []    # draw order; tiles[-1] is on top and is the selected image


def to_display(img: Img) -> np.ndarray:
    """Convert any Img mode to a uint8 array PIL can show/save."""
    match img.mode:
        case "HSI":
            a = img.hsi2rgb().img
        case "YUV":
            a = img.yuv2rgb().img
        case "H" | "S" | "I":
            a = img.img * 255
        case "U" | "V":
            a = img.img + 128
        case _:                      # RGB, Y, R, G, B
            a = img.img
    return np.round(np.clip(a, 0, 255)).astype(np.uint8).squeeze()


def make_thumbnail(img: Img):
    pil = Image.fromarray(to_display(img))
    pil.thumbnail((MAX_TILE, MAX_TILE))
    buf = io.BytesIO()
    pil.save(buf, format="PNG", compress_level=1)
    return buf.getvalue(), pil.size


def add_tile(img: Img, name: str, parent: Tile | None = None):
    if parent is not None:
        x, y = parent.x + CASCADE, parent.y + CASCADE
    else:
        n = len(tiles) % 10
        x, y = 20 + n * CASCADE, 20 + n * CASCADE
    tiles.append(Tile(img, name, x, y))
    redraw()


def draw_tile(t: Tile, selected: bool):
    x, y = t.x, t.y
    bar_color = "#5A7FB5" if selected else "#969696"
    title = t.name if len(t.name) <= 40 else t.name[:37] + "..."
    m = 3
    bx1, by1 = x + t.w - BAR + m, y + m
    bx2, by2 = x + t.w - m, y + BAR - m

    t.figures = [
        graph.draw_rectangle((x, y), (x + t.w, y + t.h), fill_color="#AAAAAA", line_color="#757575"),
        graph.draw_rectangle((x, y), (x + t.w, y + BAR), fill_color=bar_color, line_color="#757575"),
        graph.draw_text(title, (x + 8, y + BAR / 2), color="#FFFFFF", font=("Helvetica", 11),
                        text_location=sg.TEXT_LOCATION_LEFT),
        graph.draw_rectangle((bx1, by1), (bx2, by2), fill_color="Red", line_color="Black"),
        graph.draw_text("X", ((bx1 + bx2) / 2, (by1 + by2) / 2), color="White",
                        font=("Helvetica", 12, "bold")),
        graph.draw_image(data=t.png, location=(x + PAD, y + BAR)),
    ]


def redraw():
    graph.erase()
    for t in tiles:
        draw_tile(t, selected=(t is tiles[-1]))


def tile_at(px, py):
    for t in reversed(tiles):     # topmost first
        if t.contains(px, py):
            return t
    return None


# ---------------------------------------------------------------- dialogs

def ask_params(title, fields):
    """fields: list of (label, default). Bool defaults become checkboxes.
    Returns a list of values with the defaults' types, or None if cancelled."""
    rows = []
    for i, (label, default) in enumerate(fields):
        if isinstance(default, bool):
            rows.append([sg.Checkbox(label, default=default, key=i)])
        else:
            rows.append([sg.Text(label, size=(22, 1)), sg.Input(str(default), key=i, size=(24, 1))])
    rows.append([sg.OK(), sg.Cancel()])

    win = sg.Window(title, rows, modal=True, keep_on_top=True, finalize=True)
    try:
        while True:
            ev, vals = win.read()
            if ev in (sg.WIN_CLOSED, "Cancel"):
                return None
            try:
                return [vals[i] if isinstance(d, bool) else type(d)(vals[i]) for i, (_, d) in enumerate(fields)]
            except ValueError as e:
                sg.popup_error(f"Invalid value: {e}", keep_on_top=True)
    finally:
        win.close()


def ask_two_images():
    names = [f"{i + 1}: {t.name}" for i, t in enumerate(tiles)]
    layout = [
        [sg.Text("Image A", size=(8, 1)), sg.Combo(names, default_value=names[-1], key="a", readonly=True)],
        [sg.Text("Image B", size=(8, 1)), sg.Combo(names, default_value=names[-2], key="b", readonly=True)],
        [sg.OK(), sg.Cancel()],
    ]
    win = sg.Window("Compare Two Images", layout, modal=True, keep_on_top=True)
    ev, vals = win.read()
    win.close()
    if ev != "OK":
        return None
    return tiles[names.index(vals["a"])], tiles[names.index(vals["b"])]


def parse_kernel(text):
    rows = [[float(v) for v in row.replace(",", " ").split()] for row in text.split(";") if row.strip()]
    k = np.array(rows)
    if k.ndim != 2 or k.shape[0] != k.shape[1] or k.shape[0] % 2 == 0:
        raise ValueError("kernel must be square with an odd size, e.g. 0 -1 0; -1 4 -1; 0 -1 0")
    return k


def odd(n):
    if n < 1 or n % 2 == 0:
        raise ValueError(f"window size must be a positive odd number, got {n}")
    return n


# ---------------------------------------------------------------- operations

def channel_names(img: Img):
    if img.mode and len(img.mode) == img.channels:
        return list(img.mode)
    return [str(k) for k in range(img.channels)]


def stats_text(img: Img, name: str):
    mn, mx = img.min(), img.max()
    mean = img.mean()
    var = img.variance(mean=mean)
    std = img.std(var=var)
    with np.errstate(divide="ignore", invalid="ignore"):
        snr = img.SNR(mean=mean, std=std)

    lines = [name, f"{img.width} x {img.height}, mode {img.mode}", ""]
    header = f"{'':10}" + "".join(f"{c:>12}" for c in channel_names(img))
    lines.append(header)
    for label, v in [("min", mn), ("max", mx), ("mean", mean), ("variance", var), ("std", std), ("SNR", snr)]:
        lines.append(f"{label:10}" + "".join(f"{x:12.4f}" for x in v))
    return "\n".join(lines)


def compare_text(a: Tile, b: Tile):
    with np.errstate(divide="ignore"):
        mse, rmse, psnr = a.img.compare(b.img, stats=[])
    lines = [f"A: {a.name}", f"B: {b.name}", ""]
    lines.append(f"{'':6}" + "".join(f"{c:>12}" for c in channel_names(a.img)))
    for label, v in [("MSE", mse), ("RMSE", rmse), ("PSNR", psnr)]:
        lines.append(f"{label:6}" + "".join(f"{x:12.4f}" for x in v))
    return "\n".join(lines)


def histogram_counts(img: Img):
    """Bring every mode onto the 0-255 scale Img.histogram() expects."""
    a = img.img.copy()
    match img.mode:
        case "H" | "S" | "I" | "HSI":
            a = a * 255
        case "U" | "V":
            a = a + 128
        case "YUV":
            a[:, :, 1:] += 128
    return Img(img=a, mode=img.mode).histogram(show=False)


def histogram_image(counts, names, title):
    """Render histograms as small multiples (one panel per channel) into an RGB Img."""
    colors = {"R": "#C0392B", "G": "#2E8B57", "B": "#2F6DB5"}
    n = len(names)
    fig = Figure(figsize=(6, 1.0 + 1.6 * n), dpi=100)
    axes = fig.subplots(n, 1, sharex=True, squeeze=False)[:, 0]
    for ax, c, name in zip(axes, counts, names):
        ax.bar(np.arange(256), c, width=1.0, color=colors.get(name, "#4A4A4A"), linewidth=0)
        ax.set_ylabel(name, rotation=0, labelpad=14, color="#333333")
        ax.set_xlim(-0.5, 255.5)
        ax.grid(axis="y", color="#E5E5E5", linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.spines["left"].set_color("#BBBBBB")
        ax.spines["bottom"].set_color("#BBBBBB")
        ax.tick_params(colors="#555555", labelsize=8)
    axes[0].set_title(title, fontsize=10, color="#222222", loc="left")
    axes[-1].set_xlabel("Intensity", color="#555555")
    fig.tight_layout()

    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    return Img(img=np.asarray(canvas.buffer_rgba())[:, :, :3], mode="RGB")


# menu key -> (dialog title, [(label, default)], function(img, *params) -> Img, label for the new tile)
OPS = {
    "conv": ("Linear Convolution", [("kernel (rows split by ;)", "0 -1 0; -1 4 -1; 0 -1 0")],
             lambda im, k: im.linear_convolution_with_window(parse_kernel(k), mode="spatial"),
             "conv"),
    "mean": ("Mean Filter", [("window size", 3)],
             lambda im, n: im.mean_filter(odd(n)),
             "mean {0}x{0}"),
    "smart_mean": ("Smart Mean (Gaussian)", [("window size", 5), ("std", 1.0)],
                   lambda im, n, s: im.gaussian_mean(window_size=odd(n), std=s),
                   "gaussian {0}x{0} σ={1}"),
    "drid": ("DRID", [("r", 2), ("s", 10), ("window size", 3), ("iterations", 1)],
             lambda im, r, s, n, it: im.drid(r=r, s=s, window_size=odd(n), iterations=it),
             "DRID r={0} s={1}"),
    "rank_ev": ("Rank Order (EV)", [("window size", 3), ("EV (if not adaptive)", 25.0),
                                    ("EV scaler", 1.0), ("adaptive EV", True)],
                lambda im, n, ev, sc, ad: im.rank_order_EV(window_size=odd(n), EV=ev, EV_scaler=sc, adaptive_EV=ad),
                "rank EV {0}x{0}"),
    "noise_gaussian": ("Gaussian Noise", [("std factor", 0.2)],
                       lambda im, f: im.apply_noise(noise="gaussian", std_factor=f),
                       "gaussian noise ×{0}"),
    "noise_sp": ("Salt and Pepper", [("p", 0.05)],
                 lambda im, p: im.apply_noise(noise="salt and pepper", p=p),
                 "salt&pepper p={0}"),
    "noise_bipolar": ("Bipolar Impulse", [("p", 0.05), ("n1", 0), ("n2", 255)],
                      lambda im, p, a, b: im.apply_noise(noise="bipolar", p=p, n1=a, n2=b),
                      "bipolar p={0}"),
    "noise_random": ("Random Impulse", [("p", 0.05), ("min", 0), ("max", 255)],
                     lambda im, p, a, b: im.apply_noise(noise="random", p=p, n_min=a, n_max=b),
                     "random impulse p={0}"),
    "blur_gaussian": ("Gaussian Blur", [("window size", 5), ("std", 1.0)],
                      lambda im, n, s: im.gaussian_blur(window_size=odd(n), std=s),
                      "blur {0}x{0} σ={1}"),
}

NOT_IMPLEMENTED = {"rank_er", "wiener", "noise_mult", "noise_periodic", "blur_motion", "blur_defocus"}


def run_in_background(func, *args):
    """Run slow Img work off the GUI thread; the result arrives as a -DONE- event."""
    global busy
    busy = True
    window.set_title("Image Processor — working…")

    def job():
        try:
            return func(*args)
        except Exception as e:
            return ("error", f"{type(e).__name__}: {e}\n\n{traceback.format_exc()}")

    window.perform_long_operation(job, "-DONE-")


def load_image(path):
    pil = Image.open(path)
    if pil.mode in ("1", "L", "LA", "I", "I;16", "F"):
        return Img(img=np.array(pil.convert("L")), mode="Y")
    return Img(img=np.array(pil.convert("RGB")), mode="RGB")


# ---------------------------------------------------------------- layout

sg.theme("LightGrey1")

menu_def = [
    ['File', ['Import::import', 'Save::save', '---', 'Exit::exit']],
    ['Statistics', ['Show Stats::stats', 'Show Histogram::histogram', 'Compare Two Images::compare']],
    ['Filters', ['Linear Convolution w/ Window::conv', 'Mean Filter::mean', 'Smart Mean (Gaussian Filter)::smart_mean',
                 'Differential Rank Impulse Detector (DRID)::drid', 'Rank Order (EV)::rank_ev',
                 'Rank Order (ER)::rank_er', 'Wiener::wiener']],
    ['Noise', ['Additive', ['Gaussian::noise_gaussian'],
               'Impulse', ['Salt and Pepper::noise_sp', 'Bipolar::noise_bipolar', 'Random::noise_random'],
               'Multiplicative::noise_mult', 'Periodic::noise_periodic']],
    ['Blur', ['Gaussian::blur_gaussian', 'Motion::blur_motion', 'Defocus::blur_defocus']],
    ['Help', ['Documentation::docs']],
]

sg.set_options(auto_size_buttons=True, margins=(0, 0), button_color=sg.COLOR_SYSTEM_DEFAULT)

layout = [
    [sg.Menu(menu_def)],
    [sg.Graph(
        canvas_size=(W, H),
        graph_bottom_left=(0, H),
        graph_top_right=(W, 0),
        background_color=BG,
        key="-GRAPH-",
        enable_events=True,
        drag_submits=True,
        expand_x=True,
        expand_y=True,
        pad=(0, 0),
    )],
]

window = sg.Window("Image Processor", layout, location=(0, 0), resizable=True, margins=(0, 0), finalize=True)
graph = window["-GRAPH-"]

busy = False
drag = None          # (tile, grab_dx, grab_dy, last_x, last_y) while dragging a title bar
pressed = False      # mouse button is down on the canvas


# ---------------------------------------------------------------- event loop

while True:
    event, values = window.read()
    key = event.split("::")[-1] if isinstance(event, str) else event

    if key in (sg.WIN_CLOSED, "exit"):
        break

    # ---- mouse on the canvas
    if key == "-GRAPH-":
        px, py = values["-GRAPH-"]
        if not pressed:                       # mouse down
            pressed = True
            t = tile_at(px, py)
            if t is not None:
                tiles.remove(t)
                if t.on_close(px, py):        # X button: drop the tile
                    redraw()
                    continue
                tiles.append(t)               # bring to front / select
                redraw()
                if t.on_bar(px, py):
                    drag = (t, px, py)
        elif drag is not None:                # dragging
            t, lx, ly = drag
            for fig in t.figures:
                graph.move_figure(fig, px - lx, py - ly)
            t.x += px - lx
            t.y += py - ly
            drag = (t, px, py)
        continue

    if key == "-GRAPH-+UP":
        pressed = False
        drag = None
        continue

    # ---- results of background work
    if key == "-DONE-":
        busy = False
        window.set_title("Image Processor")
        result = values["-DONE-"]
        match result:
            case ("error", msg):
                sg.popup_scrolled(msg, title="Error", size=(90, 20), keep_on_top=True)
            case ("img", img, name, parent):
                add_tile(img, name, parent if parent in tiles else None)
            case ("text", text, title):
                sg.popup(text, title=title, font=("Courier", 11), keep_on_top=True)
            case ("hist", counts, names, name, parent):
                add_tile(histogram_image(counts, names, f"Histogram — {name}"), f"histogram · {name}",
                         parent if parent in tiles else None)
        continue

    if busy and key not in ("docs",):
        sg.popup_quick_message("Still working on the last operation…", keep_on_top=True)
        continue

    selected = tiles[-1] if tiles else None

    match key:
        case "import":
            files = sg.popup_get_file("Choose image(s)", multiple_files=True, keep_on_top=True,
                                      file_types=(("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"),))
            if files:
                for path in files.split(";"):
                    try:
                        add_tile(load_image(path), os.path.basename(path))
                    except Exception as e:
                        sg.popup_error(f"Couldn't open {path}:\n{e}", keep_on_top=True)

        case "save":
            if selected is None:
                sg.popup("Import an image first.", keep_on_top=True)
                continue
            save_path = sg.popup_get_file("Save Image As", save_as=True, no_window=True,
                                          default_extension=".png",
                                          file_types=(("PNG Files", "*.png"), ("JPEG Files", "*.jpg"),
                                                      ("TIFF Files", "*.tif")))
            if save_path:
                Image.fromarray(to_display(selected.img)).save(save_path)
                sg.popup("Saved!", f"Image saved to {save_path}", keep_on_top=True)

        case "docs":
            sg.popup("Click a tile to select it (blue title bar); drag the title bar to move it; "
                     "the red X closes it.\n\nEvery Statistics / Filters / Noise / Blur action runs on the "
                     "selected tile and opens the result as a new tile.", title="Documentation", keep_on_top=True)

        case _ if key in NOT_IMPLEMENTED:
            sg.popup("Not implemented in Img yet.", keep_on_top=True)

        case _ if selected is None and (key in OPS or key in ("stats", "histogram", "compare")):
            sg.popup("Import an image first.", keep_on_top=True)

        case "stats":
            t = selected
            run_in_background(lambda t=t: ("text", stats_text(t.img, t.name), "Statistics"))

        case "histogram":
            t = selected
            run_in_background(lambda t=t: ("hist", histogram_counts(t.img), channel_names(t.img), t.name, t))

        case "compare":
            if len(tiles) < 2:
                sg.popup("Open at least two images to compare.", keep_on_top=True)
                continue
            pair = ask_two_images()
            if pair:
                run_in_background(lambda pair=pair: ("text", compare_text(*pair), "Comparison"))

        case _ if key in OPS:
            title, fields, func, label = OPS[key]
            params = ask_params(title, fields)
            if params is not None:
                t = selected
                run_in_background(lambda t=t, func=func, params=params, label=label:
                                  ("img", func(t.img, *params), f"{t.name} · {label.format(*params)}", t))

window.close()
