import io
import os
from pathlib import Path
import numpy as np
from PIL import Image
import PySimpleGUI as sg
import matplotlib.pyplot as plt

from Img import Img


# this function was generated using Claude
# this function takes an image file and gets the png bytes that PySimpleGUI needs to display the image
def to_png_bytes(img, size=None):
    if size:
        img = img.resize(size)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def kernel_popup(window_size=3):
    layout = [[sg.Input("0", key=(i, j), size=(6, 1)) for j in range(window_size)] for i in range(window_size)]
    layout.append([sg.Button("Ok"), sg.Button("Cancel")])
    win = sg.Window(f"{window_size}x{window_size} Kernel", layout, keep_on_top=True, modal=True)
    event, vals = win.read()
    win.close()
    if event != "Ok":
        return None
    try:
        return np.array([[float(vals[(i, j)]) for j in range(window_size)] for i in range(window_size)])
    except ValueError:
        popup_error("Every box must be a number", keep_on_top=True)
        return None 


def select(selected:"Tile"=None, tiles=[]):
    for t in tiles:
        graph.TKCanvas.itemconfig(t.square, fill="gray", outline="black")
        graph.TKCanvas.itemconfig(t.bar,    fill="gray", outline="black")

    if selected is None:
        selected = tiles[-1]
    graph.TKCanvas.itemconfig(selected.bar,    fill="lightgray", outline="gray")
    graph.TKCanvas.itemconfig(selected.square, fill="lightgray", outline="gray")
    return selected


def load_W_from_file(file_path=None):
    if file_path:
        W = np.loadtxt(
                file_path,
                dtype=float
                )
        return W


def button_row(*labels):
    return [sg.Push(), *[sg.Button(l) for l in labels], sg.Push()]


# error message with a centred Ok button (sg.popup_error has an "Error" button
# and no way to centre it); Enter or Ok closes it
def popup_error(*messages, title="Error", keep_on_top=None):
    layout = [
            [sg.Text("\n".join(str(m) for m in messages))],
            [sg.Push(), sg.Button("Ok", bind_return_key=True, focus=True), sg.Push()],
            ]
    sg.Window(title, layout, keep_on_top=keep_on_top, modal=True).read(close=True)


class Tile:
    def __init__(self, img_path=None, img:"Img"=None, x=30, y=10, name=None):
        if img is None and img_path is not None:
            self.pil = Image.open(img_path)
            self.img = Img(img_path=img_path, mode=self.pil.mode)
        elif img is not None and img_path is None:
            if img.mode in ("FFT", "FR", "FG", "FB"):
                magnitude = np.log1p(np.abs(np.fft.fftshift(img.img, axes=(0, 1))))
                magnitude = (magnitude - magnitude.min()) / (np.ptp(magnitude) + 1e-12) * 255
                magnitude = np.round(magnitude).astype(np.uint8).squeeze()

                self.pil = Image.fromarray(magnitude)
            else:
                self.pil = Image.fromarray(np.clip(np.round(img.img.squeeze()), 0, 255).astype(np.uint8))
            self.img = img

        self.size = (int(self.img.width), int(self.img.height))

        self.pad = 10

        self.bar_x_i = x
        self.bar_y_i = y 

        self.bar_x_f = self.img.width + self.bar_x_i + self.pad
        self.bar_y_f = self.bar_x_i 

        self.square_x_i = self.bar_x_i
        self.square_y_i = self.bar_x_i
        self.square_x_f = self.img.width   + self.bar_x_i + self.pad
        self.square_y_f = self.img.height  + self.bar_x_i + self.pad 

        self.image_x = self.bar_x_i + self.pad / 2 
        self.image_y = self.bar_x_i + self.pad / 2

        self.title_x = self.bar_x_i + self.pad/2
        self.title_y = self.bar_y_i + self.pad 

        self.close_x_i = self.bar_x_f - 20 
        self.close_y_i = self.bar_y_i + 2 
        self.close_x_f = self.bar_x_f - 4
        self.close_y_f = self.bar_y_f - 2        

        self.bar = graph.draw_rectangle((self.bar_x_i, self.bar_y_i), (self.bar_x_f, self.bar_y_f), fill_color="lightgray", line_color="gray")
        if img_path:
            self.filename = os.path.basename(img_path)
        elif name:
            self.filename = name
        self.title = graph.draw_text(self.filename, text_location=sg.TEXT_LOCATION_LEFT, location=(self.title_x, self.title_y), color="black", font=("Arial", 10))
        self.close = graph.draw_rectangle((self.close_x_i, self.close_y_i), (self.close_x_f, self.close_y_f), fill_color="red", line_color="gray")
        self.close_txt = graph.draw_text("X", text_location=sg.TEXT_LOCATION_LEFT, location=(self.close_x_i + self.pad/2 - 2, self.close_y_i + self.pad/2 + 3), color="white", font=("Arial", 12))
        self.square = graph.draw_rectangle((self.square_x_i, self.square_y_i), (self.square_x_f, self.square_y_f), fill_color="lightgray", line_color="gray")
        self.image = graph.draw_image(data=to_png_bytes(self.pil, self.size), location=(self.image_x, self.image_y))

    def figures(self):
        return (self.bar, self.title, self.close, self.close_txt, self.square, self.image)
    
    def to_front(self):
        for f in self.figures():
            graph.bring_figure_to_front(f)
    
    def delete_figures(self):
        for f in (self.image, self.title, self.close, self.close_txt, self.bar, self.square):
            graph.delete_figure(f)

    def move_figures(self, x, y):
        graph.relocate_figure(self.bar,       x,                                 y)
        graph.relocate_figure(self.title,     x + self.pad/2,                    y + self.pad)
        graph.relocate_figure(self.close,     x + self.img.width - 10,           y + 2)
        graph.relocate_figure(self.close_txt, x + self.img.width - self.pad + 3, y + self.pad)
        graph.relocate_figure(self.square,    x,                                 y + self.pad + 10)
        graph.relocate_figure(self.image,     x + self.pad/2,                    y + 2 * self.pad + self.pad/2)


# set the theme of the GUI
sg.theme("LightGrey1")

# the width and height of the GUI viewport
W, H = 2048, 1024

background_color = "#FFFFFF"

# configure the menu
menu = [
        ['File', ['Import', 'Save', 'Exit']],
        ['Statistics', ['Show Stats', 'Show Histogram', 'Compare Two Images', 'Show BSNR', 'Show ISNR', 'Show Magnitude Spectrum (2D)', 'Show Magnitude Spectrum (3D)']],
        ['Filters', ['Linear Convolution w/ Window', 'Mean Filter', 'Smart Mean (Gaussian Filter)',  'Median Filter', 'Differential Rank Impulse Detector (DRID)', 'Rank Order (EV)', 'Rank Order (ER)', 'Wiener', 'Ideal Mask']],
        ['Split/Combine', ['Split', 'Combine']],
        ['Transformations', ['RGB to L', 'L to RGB', 'RGB to YUV', 'YUV to RGB', 'RGB to HSI', 'HSI to RGB', 'Spatial to FFT', 'FFT to Spatial']],
        ['Pad', ['Zero Pad', 'Mirror', 'Apodization']],
        ['Sharpen', ['Unsharp Mask']],
        ['Edge Detection', ['Laplace 1', 'Laplace 2', 'Directional Laplace', 'Sobel', 'Prewitt']],
        ['Apply Noise', ['Additive', ['Gaussian::noise', 'Periodic'], 'Impulse', ['Salt and Pepper', 'Bipolar', 'Random'], 'Multiplicative', ['Speckle']]],
        ['Apply Blur', ['Gaussian::blur', 'Motion', 'Defocus']],
        ['Generation', ['Additive Noise', ['Gaussian::generation', 'Periodic::generation'], 'Impulse Noise', ['Salt and Pepper::generation', 'Bipolar::generation', 'Random::generation'], 'Multiplicative Noise', ['Speckle::generation']]],
        ['Operations', ['Add Two Images', 'Subtract Two Images', 'Multiply Two Images', 'Divide Two Images']],
        ['Orientation', ['Rotate 90° Clockwise', 'Rotate 90° Counterclockwise', 'Horizontal Flip', 'Vertical Flip']], 
        ['Windows', ['Clear All']],
        ]


# this line sets some options
sg.set_options(auto_size_buttons=True,
        margins=(0, 0),
        button_color=sg.COLOR_SYSTEM_DEFAULT)

# this defines the layout of the GUI
# has a menu and a graph
# the graph is like a workspace where images can be shown and dragged around
layout = [[sg.Menu(menu)],
         [sg.Graph(
             canvas_size=(W, H),
             graph_bottom_left=(0, H),
             graph_top_right=(W, 0),
             background_color=background_color,
             key="-GRAPH-",
             enable_events=True,
             drag_submits=True,
             expand_x=True,
             expand_y=True,
             pad=(0, 0),
             )] 
          ]

# declare a window which creates the actual GUI from the layout
# some of these parameters are just options that define how the GUI window should behave
window = sg.Window("Image Processor", layout, location=(0, 0), keep_on_top=True, resizable=True, margins=(0, 0), finalize=True)
# create a reference to the Graph
graph = window["-GRAPH-"]

tiles = []
spawn_x = 30 
spawn_y = 10
x_offset = 10
y_offset = 10
selected = None
dragging = False
mouse_held = False  # True from mouse-down until mouse-up

# the event loop
while True:
    event, values = window.read()
    match event:
        case "-GRAPH-":
            mouse_x, mouse_y = values["-GRAPH-"]
            if dragging:
                # mouse is held on a tile: just move it
                if selected:
                    selected.move_figures(x=mouse_x - x_off, y=mouse_y - y_off)
            elif not mouse_held and len(tiles) > 0:
                # first event of a new press: hit-test once, then ignore the
                # rest of this press until the button is released
                mouse_held = True
                figure = graph.get_figures_at_location(values["-GRAPH-"])
                hit = None
                if figure:
                    for t in tiles:
                        if figure[-1] in t.figures():
                            hit = t
                            break
                if hit is not None:
                    selected = hit
                    if figure[-1] in (selected.close, selected.close_txt):
                        tiles.remove(selected)
                        selected.delete_figures()
                        selected = None
                    else:
                        selected.to_front()
                        for t in tiles:
                            graph.TKCanvas.itemconfig(t.square, fill="gray", outline="black")
                            graph.TKCanvas.itemconfig(t.bar,    fill="gray", outline="black")

                        graph.TKCanvas.itemconfig(selected.bar,    fill="lightgray", outline="gray")
                        graph.TKCanvas.itemconfig(selected.square, fill="lightgray", outline="gray")

                        dragging = True
                        (top_left_x, top_left_y), _ = graph.get_bounding_box(selected.bar)
                        x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y
            else:
                mouse_held = True

        case "-GRAPH-+UP":
            dragging = False
            mouse_held = False

        case "Import":
            file = sg.popup_get_file(
                    "Choose a file", 
                    file_types=(("Image files", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.gif *.webp"), ("All files", "*.*"),),
                    keep_on_top=True,
                    )
            if file:
                x = int(spawn_x + x_offset * len(tiles))
                y = int(spawn_y + y_offset * len(tiles))

                selected = Tile(img_path=file, x=x, y=y)
                tiles.append(selected)
                selected = select(None, tiles)
            for t in tiles:
                graph.TKCanvas.itemconfig(t.square, fill="gray", outline="black")
                graph.TKCanvas.itemconfig(t.bar,    fill="gray", outline="black")
            if selected:
                graph.TKCanvas.itemconfig(selected.bar, fill="lightgray", outline="gray")
                graph.TKCanvas.itemconfig(selected.square, fill="lightgray", outline="gray")

        case "Save":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                save_path = sg.popup_get_file(
                        "Save Image As",
                        save_as=True,
                        no_window=True,
                        default_extension=".png",
                        )
                if save_path:
                    selected.img.save(save_path)

        case sg.WIN_CLOSED | "Exit":
            break

        case "RGB to L":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode != "RGB":
                    popup_error("Image must be RGB", keep_on_top=True)
                else:
                    luma_img = selected.img.rgb2luma()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=luma_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_L"))
                    selected = select(None, tiles)

        case "L to RGB":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode == "L":
                    if selected.img.uv is None:
                        popup_error("U and V channels needed for conversion", keep_on_top=True)
                    else:
                        rgb_img = selected.img.luma2rgb()
                        stem = Path(selected.filename).stem
                        tiles.append(Tile(img=rgb_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_RGB"))
                        selected = select(None, tiles)
                else:
                    popup_error("Image mode must be L", keep_on_top=True)

        case "RGB to YUV":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode != "RGB":
                    popup_error("Image mode must be RGB", keep_on_top=True)
                else:
                    yuv_img = selected.img.rgb2yuv()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=yuv_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_YUV"))
                    selected = select(None, tiles)

        case "YUV to RGB":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode != "YUV":
                    popup_error("Image mode must be YUV", keep_on_top=True)
                else:
                    rgb_img = selected.img.yuv2rgb()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=rgb_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_RGB"))
                    selected = select(None, tiles)
        
        case "RGB to HSI":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode != "RGB":
                    popup_error("Image mode must be RGB", keep_on_top=True)
                else:
                    hsi_img = selected.img.rgb2hsi()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=hsi_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_HSI"))
                    selected = select(None, tiles)

        case "HSI to RGB":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode != "HSI":
                    popup_error("Image mode must be HSI", keep_on_top=True)
                else:
                    rgb_img = selected.img.hsi2rgb()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=rgb_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_RGB"))
                    selected = select(None, tiles)
    
        case "Spatial to FFT":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode not in ("RGB", "R", "G", "B", "L"):
                    popup_error("Image must be in spatial domain", keep_on_top=True)
                else:
                    img_fft = selected.img.spatial2fft()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=img_fft, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_FFT"))
                    selected = select(None, tiles)

        case "FFT to Spatial":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.mode not in ("FFT", "FR", "FG", "FB"):
                    popup_error("Image must be in frequency domain", keep_on_top=True)
                else:
                    spatial_img = selected.img.fft2spatial()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=spatial_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_spatial"))
                    selected = select(None, tiles)

        case "Split":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                if selected.img.channels == 1:
                    popup_error("Cannot split image with one channel", keep_on_top=True)
                else:
                    c1, c2, c3 = selected.img.split_channels()
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=c1, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_{c1.mode}"))
                    tiles.append(Tile(img=c2, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_{c2.mode}"))
                    tiles.append(Tile(img=c3, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_{c3.mode}"))
                    selected = select(None, tiles) 

        case "Combine":
            if len(tiles) < 3:
                popup_error("Three Images Needed to Combine", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    is_rgb = selected.img.mode == "RGB"
                    names = [t.filename for t in tiles]
                    by_name = {t.filename: t for t in tiles}

                    layout = [
                            [sg.Text("First Channel:",  size=(15, 1)), sg.Combo(names, default_value=selected.filename if selected else None, key="-C1-", readonly=True, size=(30, 1))],
                            [sg.Text("Second Channel:", size=(15, 1)), sg.Combo(names, key="-C2-", readonly=True, size=(30, 1))],
                            [sg.Text("Third Channel:",  size=(15, 1)), sg.Combo(names, key="-C3-", readonly=True, size=(30, 1))],
                            button_row("Ok", "Cancel"),
                            ]
                    win = sg.Window("Select Images", layout, keep_on_top=True, modal=True)
                    event, vals = win.read()
                    win.close()
                    
                    if event == "Ok":
                        chosen = [by_name.get(vals[k]) for k in ("-C1-", "-C2-", "-C3-")]
                        if None in chosen:
                            popup_error("Please Select 3 Images", keep_on_top=True)
                        else:
                            c1, c2, c3 = (t.img for t in chosen)
                            combined_img = Img.combine_channels(c1=c1, c2=c2, c3=c3)
                            stem = Path(selected.filename).stem
                            tiles.append(Tile(img=combined_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}{c2.mode}{c3.mode}"))
                            selected = select(None, tiles)

        case "Zero Pad":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                layout = [
                        [sg.Text("Pad Width"), sg.Input(default_text=1, key="-PWIDTH-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Zero Padding", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()
                
                if event == "Ok":
                    try:
                        pad_width = int(vals["-PWIDTH-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number", keep_on_top=True)
                        continue

                    padded_img = selected.img.pad(pad_width=pad_width, mode="zero")
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=padded_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_zeros"))
                    selected = select(None, tiles)

        case "Mirror":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                layout = [
                        [sg.Text("Pad Width"), sg.Input(default_text=1, key="-PWIDTH-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Mirror Padding", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()
                
                if event == "Ok":
                    try:
                        pad_width = int(vals["-PWIDTH-"])
                    except ValueError:
                        popup_error("Please enter a valid number", keep_on_top=True)
                        continue

                    padded_img = selected.img.pad(pad_width=pad_width, mode="mirror")
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=padded_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_mirror"))
                    selected = select(None, tiles)

        case "Apodization":
            pass
#            if not selected:
#                popup_error("Please select an image", keep_on_top=True)
#            else:
#                padded_img = selected.img.pad(pad_width=pad_width, mode="apodize")
#                tiles.append(Tile(img=padded_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", '')}_apodization"))

        case "Show Stats":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                def stat_lines(img):
                            height, width, channels, minimum, maximum, mean, var, std, snr = img.stats()
                            return {
                                "-SIZE-": f"Size: {height} x {width}",
                                "-CH-":   f"Channel(s): {channels}",
                                "-MIN-":  f"Min: {np.round(minimum, 4)}",
                                "-MAX-":  f"Max: {np.round(maximum, 4)}",
                                "-MEAN-": f"Mean: {np.round(mean, 4)}",
                                "-VAR-":  f"Variance: {np.round(var, 4)}",
                                "-STD-":  f"Standard Deviation: {np.round(std, 4)}",
                                "-SNR-":  f"SNR: {np.round(snr, 4)}",
                            }
                is_rgb = selected.img.mode == "RGB"
                match selected.img.mode:
                    case "RGB":
                        lines = stat_lines(selected.img.rgb2luma())
                    case "R" | "G" | "B" | "L":
                        lines = stat_lines(selected.img)
                    case _:
                        popup_error(f"Operation not supported for mode: {selected.img.mode} images", keep_on_top=True)
                        continue

                layout = [
                    [sg.Radio("L",   group_id="CHANNEL_GROUP", default=True, key="-L-",   enable_events=True),
                     sg.Radio("RGB", group_id="CHANNEL_GROUP",               key="-RGB-", enable_events=True, disabled=not is_rgb),
                     sg.Radio("R",   group_id="CHANNEL_GROUP",               key="-R-",   enable_events=True, disabled=not is_rgb),
                     sg.Radio("G",   group_id="CHANNEL_GROUP",               key="-G-",   enable_events=True, disabled=not is_rgb),
                     sg.Radio("B",   group_id="CHANNEL_GROUP",               key="-B-",   enable_events=True, disabled=not is_rgb)],
                *[[sg.Text(text, key=key, size=(60, 1))] for key, text in lines.items()],
                    button_row("Ok"),
                ]

                win = sg.Window("Image Statistics", layout, keep_on_top=True, modal=True)
                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Ok"):
                        break
                    if event in ("-RGB-", "-L-", "-R-", "-G-", "-B-"):
                        if vals["-L-"]:
                            if is_rgb:
                                img = selected.img.rgb2luma()
                            else:
                                img = selected.img
                        elif vals["-RGB-"]:
                            img = selected.img
                        elif vals["-R-"]:
                            img, _, _ = selected.img.split_channels()
                        elif vals["-G-"]:
                            _, img, _ = selected.img.split_channels()
                        elif vals["-B-"]:
                            _, _, img = selected.img.split_channels()
                             
                        for key, text in stat_lines(img).items():
                            win[key].update(text) 
                win.close()

        case "Show Histogram":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"

                layout = [
                        [sg.Text("Mode:")],
                        [sg.Radio("L",   group_id="CHANNEL_GROUP", default="True", key="-L-"),
                         sg.Radio("RGB", group_id="CHANNEL_GROUP",                 key="-RGB-", disabled=not is_rgb),
                         sg.Radio("R",   group_id="CHANNEL_GROUP",                 key="-R-",  disabled=not is_rgb),
                         sg.Radio("G",   group_id="CHANNEL_GROUP",                 key="-G-",  disabled=not is_rgb),
                         sg.Radio("B",   group_id="CHANNEL_GROUP",                 key="-B-",  disabled=not is_rgb)],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Select Mode", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()

                if event == "Ok":
                    if vals["-L-"]:
                        if is_rgb:
                            histogram_img = selected.img.rgb2luma().histogram()
                        else:
                            histogram_img = selected.img.histogram()
                        suffix = "L"
                    elif vals["-RGB-"]:
                        histogram_img = selected.img.histogram()
                        suffix = "RGB"
                    elif vals["-R-"]:
                        img, _, _ = selected.img.split_channels()
                        histogram_img = img.histogram()
                        suffix = "R"
                    elif vals["-G-"]:
                        _, img, _ = selected.img.split_channels()
                        histogram_img = img.histogram()
                        suffix = "G"
                    elif vals["-B-"]:
                        _, _, img = selected.img.split_channels()
                        histogram_img = img.histogram()
                        suffix = "B"
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=histogram_img, x=spawn_x+10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_hist_{suffix}"))
                    selected = select(None, tiles)

        case "Compare Two Images":
            if len(tiles) < 2:
                popup_error("Two images are needed to compare", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    def compare_lines(img1, img2):
                        mse, rmse, psnr = img1.compare(comparison_img=img2, stats=[])
                        return {
                            "-MSE-":   f"MSE:  {np.round(mse, 4)}",
                            "-RMSE-":  f"RMSE: {np.round(rmse, 4)}",
                            "-PSNR-":  f"PSNR: {np.round(psnr, 4)}",
                        }
                    graph.TKCanvas.itemconfig(selected.bar,    fill="lightblue", outline="gray")
                    graph.TKCanvas.itemconfig(selected.square, fill="lightblue", outline="gray")
                     
                    selected2 = None
                    
                    while True:
                        cmp_event, cmp_values = window.read()
                        if cmp_event == sg.WIN_CLOSED:
                            break
                        if cmp_event == "-GRAPH-" and selected2 is None:
                            figure = graph.get_figures_at_location(cmp_values["-GRAPH-"])
                            if not figure:
                                break
                            for t in tiles:
                                if figure[-1] in t.figures():
                                    selected2 = t
                                    break
                            if selected2 is None:
                                break
                            graph.TKCanvas.itemconfig(selected2.bar,    fill="lightblue", outline="gray")
                            graph.TKCanvas.itemconfig(selected2.square, fill="lightblue", outline="gray")
                        elif cmp_event == "-GRAPH-+UP" and selected2 is not None:
                            break
                    if selected2 is not None:
                        is_rgb = selected.img.mode == "RGB" and selected2.img.mode == "RGB"

                        error = None
                        if (selected.img.height, selected.img.width, selected.img.channels) != \
                           (selected2.img.height, selected2.img.width, selected2.img.channels):
                            error = "Images must have the same size and channels"
                        elif selected.img.mode == "RGB" and selected2.img.mode == "RGB":
                            lines = compare_lines(selected.img.rgb2luma(), selected2.img.rgb2luma())
                        elif selected.img.mode in ("R", "G", "B", "L") and selected2.img.mode in ("R", "G", "B", "L"):
                            lines = compare_lines(selected.img, selected2.img)
                        else:
                            error = f"Cannot compare {selected.img.mode} image with {selected2.img.mode} image."
                    
                        if error:
                            popup_error(error)
                        else:
                            layout = [
                                    [sg.Text("Channel(s):")],
                                    [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True, key="-L-", enable_events=True),
                                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",                 key="-RGB-",  disabled=not is_rgb, enable_events=True),
                                     sg.Radio("R",          group_id="CHANNEL_GROUP",                 key="-R-",    disabled=not is_rgb, enable_events=True),
                                     sg.Radio("G",          group_id="CHANNEL_GROUP",                 key="-G-",    disabled=not is_rgb, enable_events=True),
                                     sg.Radio("B",          group_id="CHANNEL_GROUP",                 key="-B-",    disabled=not is_rgb, enable_events=True)],
                                    *[[sg.Text(text, key=key, size=(60, 1))] for key, text in lines.items()],
                                    button_row("Ok"),
                                    ]

                            win = sg.Window("Comparison Statistics", layout, keep_on_top=True, modal=True)
                            while True:
                                event, vals = win.read()
                                if event in (sg.WIN_CLOSED, "Ok"):
                                    break
                                if event in ("-RGB-", "-L-", "-R-", "-G-", "-B-"):
                                    if vals["-L-"]:
                                        if is_rgb:
                                            img1 = selected.img.rgb2luma()
                                            img2 = selected2.img.rgb2luma()
                                        else:
                                            img1 = selected.img
                                            img2 = selected2.img
                                    elif vals["-RGB-"]:
                                        img1 = selected.img
                                        img2 = selected2.img
                                    elif vals["-R-"]:
                                        img1, _, _ = selected.img.split_channels()
                                        img2, _, _ = selected2.img.split_channels()
                                    elif vals["-G-"]:
                                        _, img1, _ = selected.img.split_channels()
                                        _, img2, _ = selected2.img.split_channels()
                                    elif vals["-B-"]:
                                        _, _, img1 = selected.img.split_channels()
                                        _, _, img2 = selected2.img.split_channels()
                                         
                                    for key, text in compare_lines(img1, img2).items():
                                        win[key].update(text) 
                            win.close()

                    for t in (selected, selected2):
                        if t is not None:
                            graph.TKCanvas.itemconfig(t.bar,    fill="lightgray", outline="gray")
                            graph.TKCanvas.itemconfig(t.square, fill="lightgray", outline="gray")
                    dragging = False
                    mouse_held = False
                    selected = select(None, tiles)
                        
        case "Show BSNR":
            if len(tiles) < 2:
                popup_error("Two Images Needed to Compare", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    is_rgb = selected.img.mode == "RGB"
                    names = [t.filename for t in tiles]
                    by_name = {t.filename: t for t in tiles}

                    layout = [
                            [sg.Text("Blurred Image:", size=(15, 1)),
                             sg.Combo(names, default_value=selected.filename if selected else None, key="-BLURRED-", readonly=True, size=(30, 1))],
                            [sg.Text("Deblurred Image:", size=(15, 1)),
                             sg.Combo(names, key="-DEBLURRED-", readonly=True, size=(30, 1))],
                            [sg.Push(), sg.Radio("L", group_id="CHANNEL_GROUP",   default=True, key="-L-"),
                             sg.Radio("RGB",          group_id="CHANNEL_GROUP",                 key="-RGB-", disabled=not is_rgb),
                             sg.Radio("R",            group_id="CHANNEL_GROUP",                 key="-R-",   disabled=not is_rgb),
                             sg.Radio("G",            group_id="CHANNEL_GROUP",                 key="-G-",   disabled=not is_rgb),
                             sg.Radio("B",            group_id="CHANNEL_GROUP",                 key="-B-",   disabled=not is_rgb), sg.Push()],
                            button_row("Ok", "Cancel"),
                            ]
                    win = sg.Window("Select Images", layout, keep_on_top=True, modal=True)
                    event, vals = win.read()
                    win.close()
                    
                    if event == "Ok":
                        chosen = [by_name.get(vals[k]) for k in ("-BLURRED-", "-DEBLURRED-")]
                        if None in chosen:
                            popup_error("Please Select 2 Images", keep_on_top=True)
                        else:
                            blurry, deblurred = (t.img for t in chosen)
                            all_rgb = all(im.mode == "RGB" for im in (blurry, deblurred))
                           
                            if vals["-L-"]:
                                if all_rgb:
                                    bsnr = Img.BSNR(blurry_img=blurry.rgb2luma(), deblurred_img=deblurred.rgb2luma())
                                else:
                                    bsnr = Img.BSNR(blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-RGB-"]:
                                bsnr = Img.BSNR(blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-R-"]:
                                blurry, _, _ = blurry.split_channels()
                                deblurred, _, _ = deblurred.split_channels()
                                bsnr = Img.BSNR(blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-G-"]:
                                _, blurry, _ = blurry.split_channels()
                                _, deblurred, _ = deblurred.split_channels()
                                bsnr = Img.BSNR(blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-B-"]:
                                _, _, blurry = blurry.split_channels()
                                _, _, deblurred = deblurred.split_channels()
                                bsnr = Img.BSNR(blurry_img=blurry, deblurred_img=deblurred)
                            layout = [
                                    [sg.Text(f"BSNR: {np.round(bsnr, 4)}")],
                                    button_row("Ok"),
                                    ]
                            win = sg.Window("BSNR", layout, keep_on_top=True, modal=True)
                            while True:
                                event, vals = win.read()
                                if event in (sg.WIN_CLOSED, "Ok"):
                                    break
                        win.close()

        case "Show ISNR":
            if len(tiles) < 3:
                popup_error("Three Images Needed to Compare", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    is_rgb = selected.img.mode == "RGB"
                    names = [t.filename for t in tiles]
                    by_name = {t.filename: t for t in tiles}

                    layout = [
                            [sg.Text("Ideal Image:", size=(15, 1)),
                             sg.Combo(names, default_value=selected.filename if selected else None, key="-IDEAL-", readonly=True, size=(30, 1))],
                            [sg.Text("Blurred Image:", size=(15, 1)),
                             sg.Combo(names, key="-BLURRED-", readonly=True, size=(30, 1))],
                            [sg.Text("Deblurred Image:", size=(15, 1)),
                             sg.Combo(names, key="-DEBLURRED-", readonly=True, size=(30, 1))],
                            [sg.Push(), sg.Radio("L", group_id="CHANNEL_GROUP",   default=True, key="-L-"),
                             sg.Radio("RGB",          group_id="CHANNEL_GROUP",                 key="-RGB-", disabled=not is_rgb),
                             sg.Radio("R",            group_id="CHANNEL_GROUP",                 key="-R-",   disabled=not is_rgb),
                             sg.Radio("G",            group_id="CHANNEL_GROUP",                 key="-G-",   disabled=not is_rgb),
                             sg.Radio("B",            group_id="CHANNEL_GROUP",                 key="-B-",   disabled=not is_rgb), sg.Push()],
                            button_row("Ok", "Cancel"),
                            ]
                    win = sg.Window("Select Images", layout, keep_on_top=True, modal=True)
                    event, vals = win.read()
                    win.close()
                    
                    if event == "Ok":
                        chosen = [by_name.get(vals[k]) for k in ("-IDEAL-", "-BLURRED-", "-DEBLURRED-")]
                        if None in chosen:
                            popup_error("Please Select 3 Images", keep_on_top=True)
                        else:
                            ideal, blurry, deblurred = (t.img for t in chosen)
                            all_rgb = all(im.mode == "RGB" for im in (ideal, blurry, deblurred))
                            
                            if vals["-L-"]:
                                if all_rgb:
                                    isnr = Img.ISNR(original_img=ideal.rgb2luma(), blurry_img=blurry.rgb2luma(), deblurred_img=deblurred.rgb2luma())
                                else:
                                    isnr = Img.ISNR(original_img=ideal, blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-RGB-"]:
                                isnr = Img.ISNR(original_img=ideal, blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-R-"]:
                                ideal, _, _     = ideal.split_channels()
                                blurry, _, _    = blurry.split_channels()
                                deblurred, _, _ = deblurred.split_channels()
                                isnr = Img.ISNR(original_img=ideal, blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-G-"]:
                                _, ideal, _     = ideal.split_channels()
                                _, blurry, _    = blurry.split_channels()
                                _, deblurred, _ = deblurred.split_channels()
                                isnr = Img.ISNR(original_img=ideal, blurry_img=blurry, deblurred_img=deblurred)
                            elif vals["-B-"]:
                                _, _, ideal     = ideal.split_channels()
                                _, _, blurry    = blurry.split_channels()
                                _, _, deblurred = deblurred.split_channels()
                                isnr = Img.ISNR(original_img=ideal, blurry_img=blurry, deblurred_img=deblurred)

                            layout = [
                                    [sg.Text(f"ISNR: {np.round(isnr, 4)}")],
                                    button_row("Ok"),
                                    ]
                            win = sg.Window("ISNR", layout, keep_on_top=True, modal=True)
                            while True:
                                event, vals = win.read()
                                if event in (sg.WIN_CLOSED, "Ok"):
                                    break
                        win.close()

        case "Show Magnitude Spectrum (2D)":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"

                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",   group_id="MODE_GROUP", default="True", key="-L-"),
                         sg.Radio("RGB", group_id="MODE_GROUP",                 key="-RGB-", disabled=not is_rgb),
                         sg.Radio("R",   group_id="MODE_GROUP",                 key="-R-", disabled=not is_rgb),
                         sg.Radio("G",   group_id="MODE_GROUP",                 key="-G-", disabled=not is_rgb),
                         sg.Radio("B",   group_id="MODE_GROUP",                 key="-B-", disabled=not is_rgb)],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Select Mode", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()

                if event == "Ok":
                    if vals["-L-"]:
                        if is_rgb:
                            magnitude_img = selected.img.rgb2luma().magnitude_spectrum(dimensions=2)
                        else:
                            magnitude_img = selected.img.magnitude_spectrum(dimensions=2)
                    elif vals["-RGB-"]:
                        img = np.zeros((selected.img.height, selected.img.width))
                        for k in range(selected.img.channels):
                            img += selected.img.img[:, :, k]
                        img = Img(img=(img / selected.img.channels), mode="RGB")
                        magnitude_img = img.magnitude_spectrum(dimensions=2)
                    elif vals["-R-"]:
                        img, _, _ = selected.img.split_channels()
                        magnitude_img = img.magnitude_spectrum(dimensions=2)
                        suffix = "R"
                    elif vals["-G-"]:
                        _, img, _ = selected.img.split_channels()
                        suffix = "G"
                        magnitude_img = img.magnitude_spectrum(dimensions=2)
                    elif vals["-B-"]:
                        _, _, img = selected.img.split_channels()
                        magnitude_img = img.magnitude_spectrum(dimensions=2)
                        suffix = "B"

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=magnitude_img, x=spawn_x+10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_2d_mag_spec"))
                    selected = select(None, tiles)

        case "Show Magnitude Spectrum (3D)":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Mode:")],
                        [sg.Radio("L",   group_id="CHANNEL_GROUP", default="True",   key="-L-"),
                         sg.Radio("RGB", group_id="CHANNEL_GROUP",                   key="-RGB-", disabled=not is_rgb),
                         sg.Radio("R",   group_id="CHANNEL_GROUP",                   key="-R-",   disabled=not is_rgb),
                         sg.Radio("G",   group_id="CHANNEL_GROUP",                   key="-G-",   disabled=not is_rgb),
                         sg.Radio("B",   group_id="CHANNEL_GROUP",                   key="-B-",   disabled=not is_rgb)],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Select Mode", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()

                if event == "Ok":
                    if vals["-L-"]:
                        if is_rgb:
                            magnitude_img = selected.img.rgb2luma().magnitude_spectrum(dimensions=3)
                        else:
                            magnitude_img = selected.img.magnitude_spectrum(dimensions=3)
                        suffix = "L"
                    elif vals["-RGB-"]:
                        img = np.zeros((selected.img.height, selected.img.width))
                        for k in range(selected.img.channels):
                            img += selected.img.img[:, :, k]
                        img = Img(img=(img / selected.img.channels), mode=selected.img.mode)
                        magnitude_img = img.magnitude_spectrum(dimensions=3)
                        suffix = "RGB"
                    elif vals["-R-"]:
                        img, _, _ = selected.img.split_channels()
                        magnitude_img = img.magnitude_spectrum(dimensions=3)
                        suffix = "R"
                    elif vals["-G-"]:
                        _, img, _ = selected.img.split_channels()
                        magnitude_img = img.magnitude_spectrum(dimensions=3)
                        suffix = "G"
                    elif vals["-B-"]:
                        _, _, img = selected.img.split_channels()
                        magnitude_img = img.magnitude_spectrum(dimensions=3)
                        suffix = "B"

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=magnitude_img, x=spawn_x+10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_3d_mag_spec_{suffix}"))
                    selected = select(None, tiles)

        case "Linear Convolution w/ Window":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True, key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                 key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-", default=True, disabled=True),
                         sg.Checkbox("G", key="-G-", default=True, disabled=True),
                         sg.Checkbox("B", key="-B-", default=True, disabled=True)],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency",  group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-")],
                        [sg.Text("Window size:"), sg.Spin(list(range(3, 32, 2)), initial_value=3, key="-WSIZE-", readonly=True, size=(4, 1))],
                        [sg.Push(), sg.Button("Load kernel from file"), sg.Button("Enter kernel"), sg.Push()],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Linear Convolution Parameters", layout, keep_on_top=True, modal=True)
                
                W = None
                confirmed = False

                while True:
                    event, vals = win.read()

                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Load kernel from file":
                        file = sg.popup_get_file("Choose a file", file_types=((".txt files", "*.txt"),), keep_on_top=True)

                        if not file:
                            continue
                        try:
                            W = np.atleast_2d(load_W_from_file(file))
                        except ValueError:
                            popup_error("Could not read kernel file", keep_on_top=True)
                            continue

                        if W.shape[0] != W.shape[1] or W.shape[0] % 2 == 0:
                            popup_error("Kernel must be square and odd", keep_on_top=True)
                            continue
                        win["-WSIZE-"].update(value=W.shape[0])
                    elif event == "Enter kernel":
                        W = kernel_popup(window_size=int(vals["-WSIZE-"]))
                    elif event == "Ok":
                        if W is None:
                            popup_error("Please load or enter a kernel", keep_on_top=True)
                            continue
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()


                if confirmed:
                    mode = "frequency" if vals["-FREQ-"] else "spatial"

                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().linear_convolution_with_window(W, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.linear_convolution_with_window(W, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].linear_convolution_with_window(W=W, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_linear_convolution"))
                    selected = select(None, tiles)
                win.close()

        case "Mean Filter":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-", default=True, disabled=True),
                         sg.Checkbox("G", key="-G-", default=True, disabled=True),
                         sg.Checkbox("B", key="-B-", default=True, disabled=True)],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency",  group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-")],
                        [sg.Text("Window size:"), sg.Spin(list(range(3, 32, 2)), initial_value=3, key="-WSIZE-", readonly=True, size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Mean Filter Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False
                
                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break

                win.close()

                if confirmed:
                    window_size = int(vals["-WSIZE-"])
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().mean_filter(window_size=window_size, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.mean_filter(window_size=window_size, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].mean_filter(window_size=window_size, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_mean_filter"))
                    selected = select(None, tiles)
        
        case "Smart Mean (Gaussian Filter)":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",   group_id="CHANNEL_GROUP", default=True, key="-L-",   enable_events=True),
                         sg.Radio("RGB", group_id="CHANNEL_GROUP",               key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-", default=True, disabled=True),
                         sg.Checkbox("G", key="-G-", default=True, disabled=True),
                         sg.Checkbox("B", key="-B-", default=True, disabled=True)],
                        [sg.Push(), sg.Text("Window size:"), sg.Spin(list(range(3, 32, 2)), initial_value=3, key="-WSIZE-", readonly=True, size=(4, 1)),
                         sg.Text("Sigma:"),        sg.Input(default_text=1, key="-SIGMA-", size=(4, 1)), sg.Push()],
                        [sg.Text("Mode:")],
                        [sg.Push(), sg.Radio("Frequency",  group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-"), sg.Push()],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Smart Mean Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break

                win.close()
                
                if confirmed:
                    window_size = int(vals["-WSIZE-"])
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    try:
                        sigma = float(vals["-SIGMA-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().gaussian_mean(window_size=window_size, std=sigma, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.gaussian_mean(window_size=window_size, std=sigma, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].gaussian_mean(window_size=window_size, std=sigma, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_smart_mean"))
                    selected = select(None, tiles)

        case "Median Filter":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",   group_id="CHANNEL_GROUP", default=True,                   key="-L-",   enable_events=True),
                         sg.Radio("RGB", group_id="CHANNEL_GROUP",                                 key="-RGB-", enable_events=True, disabled=not is_rgb), 
                         sg.Checkbox("R", key="-R-", default=True, disabled=True),
                         sg.Checkbox("G", key="-G-", default=True, disabled=True),
                         sg.Checkbox("B", key="-B-", default=True, disabled=True)],
                        [sg.Text("Window Size:"), sg.Spin(list(range(3, 256, 2)), initial_value=3, key="-WSIZE-", readonly=True, size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Median Filter Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    window_size = int(vals["-WSIZE-"])
                                        
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().median_filter(window_size=window_size).luma2rgb()
                        else:
                            filtered_img = selected.img.median_filter(window_size=window_size)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].median_filter(window_size=window_size)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_median"))
                    selected = select(None, tiles)
        
        case "Differential Rank Impulse Detector (DRID)":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",   group_id="CHANNEL_GROUP", default=True, key="-L-",   enable_events=True),
                     sg.Radio("RGB", group_id="CHANNEL_GROUP",               key="-RGB-", enable_events=True, disabled=not is_rgb),
                     sg.Checkbox("R",                                        key="-R-",   default=True, disabled=True),
                     sg.Checkbox("G",                                        key="-G-",   default=True, disabled=True),
                     sg.Checkbox("B",                                        key="-B-",   default=True, disabled=True)],
                    [sg.Text("Filter:")],
                    [sg.Push(), sg.Radio("Rank Order ER",  group_id="FILTER_MODE",        default=True, key="-RANK_ORDER_ER-", enable_events=True),
                     sg.Radio("Median",                    group_id="FILTER_MODE",                      key="-MEDIAN-",        enable_events=True), sg.Push()],
                    [sg.pin(sg.Column([[sg.Text("ER:", size=(10, 1)), sg.Spin(list(range(0, 100)), initial_value=4, key="-ER-", readonly=True, size=(4, 1))]], key="-ER_OPTS-", visible=True))],
                    [sg.Text("Window Size:"), sg.Spin(list(range(3, 256, 2)), initial_value=3,          key="-WSIZE-", readonly=True, size=(4, 1))],
                    [sg.Text("r: "),          sg.Spin(list(range(1, 256, 1)), initial_value=3,          key="-r-",     readonly=True, size=(4, 1))],
                    [sg.Text("s:"),           sg.Spin(list(range(1, 256, 1)), initial_value=10,         key="-S-",     readonly=True, size=(4, 1))],
                    [sg.Text("Iterations:"),  sg.Spin(list(range(1, 256, 1)), initial_value=1,          key="-ITERS-", readonly=True, size=(4, 1))],
                    button_row("Ok", "Cancel"),
                ]
                win = sg.Window("DRID Filter", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break
                    if event in ("-RANK_ORDER_ER-", "-MEDIAN-"):
                        win["-ER_OPTS-"].update(visible=vals["-RANK_ORDER_ER-"])

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        window_size = int(vals["-WSIZE-"])
                        r           = int(vals["-r-"])
                        s           = int(vals["-S-"])
                        iterations  = int(vals["-ITERS-"])
                        ER   = int(vals["-ER-"])
                        ER   = window_size**2 // 2 if ER > window_size**2 else ER

                        if vals["-RANK_ORDER_ER-"]:
                            mode = "rank_order_er"
                        elif vals["-MEDIAN-"]:
                            mode = "median"
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()                

                if confirmed:
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().drid(r=r, s=s, mode=mode, window_size=window_size, iterations=iterations, ER=ER).luma2rgb()
                        else:
                            filtered_img = selected.img.drid(r=r, s=s, mode=mode, window_size=window_size, iterations=iterations, ER=ER)
                        suffix = "L"
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].drid(r=r, s=s, mode=mode, window_size=window_size, iterations=iterations, ER=ER)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])
 
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_drid_{mode}"))
                    selected = select(None, tiles)

        case "Rank Order (EV)":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,          key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                          key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Window Size:"), sg.Spin(list(range(3, 256, 2)), initial_value=3, key="-WSIZE-", readonly=True, size=(4, 1))],
                        [sg.Text("Adaptive EV:"),
                         sg.Radio("True",         group_id="ADAPTIVE_EV", default=True, key="-ADAPTIVE-"),
                         sg.Radio("False",        group_id="ADAPTIVE_EV",               key="-NOT_ADAPTIVE-")],
                        [sg.Text("EV:"),          sg.Input(default_text=25, key="-EV-", size=(4, 1)),
                         sg.Text("EV Scaler:"),   sg.Input(default_text=1, key="-SCALER-", size=(4, 1))],
                        [sg.Text("Iterations:"),  sg.Input(default_text=1, key="-ITERS-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Rank Order (EV) Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    window_size = int(vals["-WSIZE-"])
                    adaptive_EV = True if vals["-ADAPTIVE-"] else False
                    
                    try:
                        EV = int(vals["-EV-"].strip())
                        EV_scaler = float(vals["-SCALER-"].strip())
                        iterations = int(vals["-ITERS-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().rank_order_EV(window_size=window_size, EV=EV, EV_scaler=EV_scaler, adaptive_EV=adaptive_EV, iterations=iterations).luma2rgb()
                        else:
                            filtered_img = selected.img.rank_order_EV(window_size=window_size, EV=EV, EV_scaler=EV_scaler, adaptive_EV=adaptive_EV, iterations=iterations)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].rank_order_EV(window_size=window_size, EV=EV, EV_scaler=EV_scaler, adaptive_EV=adaptive_EV, iterations=iterations)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_rank_order_EV"))
                    selected = select(None, tiles)
            
        case "Rank Order (ER)":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP", default=True,            key="-L-",    enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                          key="-RGB-",  enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Window Size:"), sg.Spin(list(range(3, 256, 2)), initial_value=3, key="-WSIZE-", readonly=True, size=(4, 1))],
                        [sg.Text("ER:"),          sg.Spin(list(range(1, 256, 1)), initial_value=4, key="-ER-", readonly=True, size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Rank Order (ER) Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    window_size = int(vals["-WSIZE-"])
                    ER =  int(vals["-ER-"])

                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().rank_order_ER(window_size=window_size, ER=ER).luma2rgb()
                        else:
                            filtered_img = selected.img.rank_order_ER(window_size=window_size, ER=ER)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].rank_order_ER(window_size=window_size, ER=ER)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_rank_order_ER"))
                    selected = select(None, tiles)
        
        case "Wiener":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                # this section was generated using Cluade
                is_rgb = selected.img.mode == "RGB"
                BLURS = {
                    "-GAUSS-":   ("gaussian", "-GAUSS_OPTS-",   {"sigma": "-SIGMA-"}),
                    "-MOTION-":  ("motion",   "-MOTION_OPTS-",  {"length": "-LENGTH-", "angle": "-ANGLE-"}),
                    "-DEFOCUS-": ("defocus",  "-DEFOCUS_OPTS-", {"radius": "-RADIUS-"}),
                }

                def row(label, key, default):
                    return [sg.Text(f"{label}:", size=(7, 1)), sg.Input(default, key=key, size=(8, 1))]

                layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                     sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                     sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                     sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                    [sg.Radio("Gaussian", group_id="BLUR_GROUP", default=True, key="-GAUSS-",   enable_events=True),
                     sg.Radio("Motion",   group_id="BLUR_GROUP",               key="-MOTION-",  enable_events=True),
                     sg.Radio("Defocus",  group_id="BLUR_GROUP",               key="-DEFOCUS-", enable_events=True)],
                    row("Alpha", "-ALPHA-", 0.001),
                    [sg.pin(sg.Column([row("Sigma",  "-SIGMA-",  1)], key="-GAUSS_OPTS-"))],
                    [sg.pin(sg.Column([row("Length", "-LENGTH-", 3),
                                       row("Angle", "-ANGLE-", 90)],  key="-MOTION_OPTS-",  visible=False))],
                    [sg.pin(sg.Column([row("Radius", "-RADIUS-", 3)], key="-DEFOCUS_OPTS-", visible=False))],
                    button_row("Ok", "Cancel"),
                ]

                win = sg.Window("Wiener Filter", layout, keep_on_top=True, modal=True)
                confirmed = False
                params = None

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in BLURS:
                        for radio, (_, col_key, _) in BLURS.items():
                            win[col_key].update(visible=(radio == event))

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        radio = next(r for r in BLURS if vals[r])
                        blur, _, inputs = BLURS[radio]
                        try:
                            params = {"blur": blur, "alpha": float(vals["-ALPHA-"])}
                            params.update({name: (float if name == "sigma" else int)(vals[key]) for name, key in inputs.items()})
                        except ValueError:
                            popup_error("All fields must be numbers.", keep_on_top=True)
                            continue

                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()
                
                if confirmed and params is not None:
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().wiener(**params).luma2rgb()
                        else:
                            filtered_img = selected.img.wiener(**params)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].wiener(**params)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_wiener"))
                    selected = select(None, tiles)
        case "Ideal Mask":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP", default=True, key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",               key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Cutoff Frequency:"),       sg.Input(default_text=30,               key="-D0-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Ideal Filter Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    try:
                        D_0 =  int(vals["-D0-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().ideal_filter(D_0=D_0).luma2rgb()
                        else:
                            filtered_img = selected.img.ideal_filter(D_0=D_0)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].ideal_filter(D_0=D_0)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_ideal_filter"))
                    selected = select(None, tiles)



        case "Gaussian::noise":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Sigma:"), sg.Input(default_text=0.1, key="-STDFACTOR-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Gaussian Noise Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()


                if confirmed:
                    try:
                        std_factor =  float(vals["-STDFACTOR-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            noisy_img = selected.img.rgb2luma().apply_noise(std_factor=std_factor, noise="gaussian").luma2rgb()
                        else:
                            noisy_img = selected.img.apply_noise(std_factor=std_factor, noise="gaussian")
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_noise(std_factor=std_factor, noise="gaussian")
                        noisy_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=noisy_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_gaussian_noise"))
                    selected = select(None, tiles)
        
        case "Salt and Pepper":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("P:"), sg.Input(default_text=0.01, key="-PROB-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Salt & Pepper Impulse Noise Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    try:
                        p = float(vals["-PROB-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            noisy_img = selected.img.rgb2luma().apply_noise(p=p, noise="salt and pepper").luma2rgb()
                        else:
                            noisy_img = selected.img.apply_noise(p=p, noise="salt and pepper")
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_noise(p=p, noise="salt and pepper")
                        noisy_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=noisy_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_s&p_impulse"))
                    selected = select(None, tiles)

        case "Bipolar":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("P:"), sg.Input(default_text=0.01, key="-PROB-", size=(4, 1))],
                        [sg.Text("n1:"), sg.Input(default_text=0, key="-N1-", size=(4, 1)),
                         sg.Text("n2"), sg.Input(default_text=255, key="-N2-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Bipolar Impulse Noise Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    try:
                        p = float(vals["-PROB-"].strip())
                        n1 = int(vals["-N1-"].strip())
                        n2 = int(vals["-N2-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            noisy_img = selected.img.rgb2luma().apply_noise(p=p, n1=n1, n2=n2, noise="bipolar").luma2rgb()
                        else:
                            noisy_img = selected.img.apply_noise(p=p, n1=n1, n2=n2, noise="bipolar")
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_noise(p=p, n1=n1, n2=n2, noise="bipolar")
                        noisy_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=noisy_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_bipolar"))
                    selected = select(None, tiles)

        case "Random":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("P:"), sg.Input(default_text=0.01, key="-PROB-", size=(4, 1))],
                        [sg.Text("Min:"), sg.Input(default_text=0, key="-MIN-", size=(4, 1)),
                         sg.Text("Max"), sg.Input(default_text=255, key="-MAX-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Random Impulse Noise Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    try:
                        p = float(vals["-PROB-"].strip())
                        n_min = int(vals["-MIN-"].strip())
                        n_max = int(vals["-MAX-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            noisy_img = selected.img.rgb2luma().apply_noise(p=p, n_min=n_min, n_max=n_max, noise="random").luma2rgb()
                        else:
                            noisy_img = selected.img.apply_noise(p=p, n_min=n_min, n_max=n_max, noise="random")
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_noise(p=p, n_min=n_min, n_max=n_max, noise="random")
                        noisy_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=noisy_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_random_impulse"))
                    selected = select(None, tiles)

        case "Speckle":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Sigma:"), sg.Input(default_text=0.1, key="-SIGMA-", size=(4, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Speckle Noise Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    try:
                        sigma = float(vals["-SIGMA-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            noisy_img = selected.img.rgb2luma().apply_noise(std_factor=sigma, noise="speckle").luma2rgb()
                        else:
                            noisy_img = selected.img.apply_noise(std_factor=sigma, noise="speckle")
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_noise(std_factor=sigma, noise="speckle")
                        noisy_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])
 
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=noisy_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_speckle"))
                    selected = select(None, tiles)

        case "Periodic": 
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                values = [round(i * np.pi / 8, 4) for i in range(8)]
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP", default=True, key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",               key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Amplitude:"), sg.Input(default_text=50,               key="-AMPLITUDE-", size=(5, 1))],
                        [sg.Text("Phase"),      sg.Spin(values, initial_value=np.pi/8,  key="-PHASE-", readonly=True, size=(10, 1))],
                        [sg.Text("Fx:"),        sg.Input(default_text=10,               key="-FX-",        size=(5, 1))],
                        [sg.Text("Fy:"),        sg.Input(default_text=0,                key="-FY-",        size=(5, 1))],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Periodic Noise Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    try:
                        amplitude = float(vals["-AMPLITUDE-"].strip())
                        phase     = float(vals["-PHASE-"])
                        fx        = float(vals["-FX-"].strip())
                        fy        = float(vals["-FY-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number")
                        continue

                    if vals["-L-"]:
                        if is_rgb:
                            noisy_img = selected.img.rgb2luma().apply_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy, noise="periodic").luma2rgb()
                        else:
                            noisy_img = selected.img.apply_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy, noise="periodic")
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy, noise="periodic")
                        noisy_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=noisy_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_periodic"))
                    selected = select(None, tiles)


        case "Gaussian::blur":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                values = [round(i * 0.05, 2) for i in range(1, 101)]
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Sigma"), sg.Spin(values, initial_value=1.0, key="-SIGMA-", readonly=True, size=(4, 1))],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency", group_id="MODE_GROUP", default=True, key="-FREQ-"),
                         sg.Radio("Spatial",   group_id="MODE_GROUP",               key="-SPAT-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Gaussian Blur Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    std = float(vals["-SIGMA-"])

                    if vals["-L-"]:
                        if is_rgb:
                            blurred_img = selected.img.rgb2luma().apply_blur(std=std, blur="gaussian", mode=mode).luma2rgb()
                        else:
                            blurred_img = selected.img.apply_blur(std=std, blur="gaussian", mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_blur(std=std, blur="gaussian", mode=mode)
                        blurred_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])
                    
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=blurred_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_gaussian_blur"))
                    selected = select(None, tiles)
        
        case "Motion":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,     key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                     key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Length:"), sg.Spin(list(range(3, 256, 2)), initial_value=3, key="-LENGTH-", readonly=True, size=(4, 1))],
                        [sg.Text("Angle:"), sg.Spin(list(range(0, 360, 5)), initial_value=90, key="-ANGLE-",  readonly=True, size=(4, 1))],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency", group_id="MODE_GROUP", default=True, key="-FREQ-"),
                         sg.Radio("Spatial",   group_id="MODE_GROUP",               key="-SPAT-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Motion Blur Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    length = int(vals["-LENGTH-"])
                    angle = int(vals["-ANGLE-"])
                    
                    if vals["-L-"]:
                        if is_rgb:
                            blurred_img = selected.img.rgb2luma().apply_blur(length=length, angle=angle, blur="motion", mode=mode).luma2rgb()
                        else:
                            blurred_img = selected.img.apply_blur(length=length, angle=angle, blur="motion", mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_blur(length=length, angle=angle, blur="motion", mode=mode)
                        blurred_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])
 
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=blurred_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_motion_blur"))
                    selected = select(None, tiles)

        case "Defocus":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,     key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                     key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Radius:"), sg.Spin(list(range(3, 256, 2)), initial_value=3, key="-RADIUS-", readonly=True, size=(4, 1))],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency", group_id="MODE_GROUP", default=True,           key="-FREQ-"),
                         sg.Radio("Spatial",   group_id="MODE_GROUP",                         key="-SPAT-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Defocus Blur Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    mode   = "frequency" if vals["-FREQ-"] else "spatial"
                    radius = int(vals["-RADIUS-"])
                    
                    if vals["-L-"]:
                        if is_rgb:
                            blurred_img = selected.img.rgb2luma().apply_blur(radius=radius, blur="defocus", mode=mode).luma2rgb()
                        else:
                            blurred_img = selected.img.apply_blur(radius=radius, blur="defocus", mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].apply_blur(radius=radius, blur="defocus", mode=mode)
                        blurred_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])
                    
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=blurred_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_defocus_blur"))
                    selected = select(None, tiles)

        case "Unsharp Mask":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",   group_id="CHANNEL_GROUP",   default=True, key="-L-",   enable_events=True),
                         sg.Radio("RGB", group_id="CHANNEL_GROUP",                 key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("K"),    sg.Input(default_text=1.0, key="-K-", size=(4, 1))],
                        [sg.Text("Mode:")],
                        [sg.Push(), sg.Radio("Frequency",  group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-"), sg.Push()],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Unsharp Mask Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    try:
                        k = float(vals["-K-"].strip())
                    except ValueError:
                        popup_error("Please enter a valid number", keep_on_top=True)
                        continue
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().unsharp_mask(k=k, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.unsharp_mask(k=k, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, c in enumerate(("-R-", "-G-", "-B-")):
                            if vals[c]:
                                channels[i] = channels[i].unsharp_mask(k=k, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_unsharp_mask"))
                    selected = select(None, tiles)

        case "Laplace 1":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Direction:")],
                        [sg.Radio("Upward",    group_id="DIRECTION_GROUP", default="Upward",    key="-UP-"),
                         sg.Radio("Downward",  group_id="DIRECTION_GROUP",                      key="-DOWN-")],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency", group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",   group_id="MODE_GROUP",                           key="-SPAT-")],
                        [sg.Text("Add Mean:")],
                        [sg.Radio("True",      group_id="ADD_MEAN_GROUP",                       key="-ADD_MEAN-"),
                         sg.Radio("False",     group_id="ADD_MEAN_GROUP",  default="False",     key="-NOT_ADD_MEAN-")],
                        button_row("Ok", "Cancel"),
                        ]

                win = sg.Window("Laplace 1 Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    direction = "upward" if vals["-UP-"] else "downward"
                    add_mean = True if vals["-ADD_MEAN-"] else False
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().laplacian1(direction=direction, add_mean=add_mean, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.laplacian1(direction=direction, add_mean=add_mean, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].laplacian1(direction=direction, add_mean=add_mean, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])                        
                    
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_laplace1_{direction}"))
                    selected = select(None, tiles)

        case "Laplace 2":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Direction:")],
                        [sg.Radio("Upward",     group_id="DIRECTION_GROUP", default="Upward",    key="-UP-"),
                         sg.Radio("Downward",   group_id="DIRECTION_GROUP",                      key="-DOWN-")],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency",  group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-")],
                        [sg.Text("Add Mean:")], 
                        [sg.Radio("True",       group_id="ADD_MEAN_GROUP",                       key="-ADD_MEAN-"),
                         sg.Radio("False",      group_id="ADD_MEAN_GROUP",  default="False",     key="-NOT_ADD_MEAN-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Laplace 2 Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    direction = "upward" if vals["-UP-"] else "downward"
                    add_mean = True if vals["-ADD_MEAN-"] else False
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().laplacian2(direction=direction, add_mean=add_mean, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.laplacian2(direction=direction, add_mean=add_mean, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].laplacian2(direction=direction, add_mean=add_mean, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_laplace2_{direction}"))
                    selected = select(None, tiles)

        case "Directional Laplace":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",              group_id="CHANNEL_GROUP",   default=True, key="-L-",   enable_events=True),
                         sg.Radio("RGB",            group_id="CHANNEL_GROUP",                 key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Direction:")],
                        [sg.Radio("Horizontal",     group_id="DIRECTION_GROUP", default=True, key="-HORIZONTAL-"),
                         sg.Radio("Vertical",       group_id="DIRECTION_GROUP",               key="-VERTICAL-"),
                         sg.Radio("Left Diagonal",  group_id="DIRECTION_GROUP",               key="-LEFT-"),
                         sg.Radio("Right Diagonal", group_id="DIRECTION_GROUP",               key="-RIGHT-")],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency",      group_id="MODE_GROUP",      default=True, key="-FREQ-"),
                         sg.Radio("Spatial",        group_id="MODE_GROUP",                    key="-SPAT-")],
                        [sg.Text("Add Mean:")],     
                        [sg.Radio("True",           group_id="ADD_MEAN_GROUP",                key="-ADD_MEAN-"),
                         sg.Radio("False",          group_id="ADD_MEAN_GROUP",  default=True, key="-NOT_ADD_MEAN-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Directional Laplace Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    if vals["-HORIZONTAL-"]:
                        direction = "horizontal"
                    elif vals["-VERTICAL-"]:
                        direction = "vertical"
                    elif vals["-LEFT-"]:
                        direction = "left_diagonal"
                    else:
                        direction = "right_diagonal"

                    add_mean = True if vals["-ADD_MEAN-"] else False
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().directional_laplacian(direction=direction, add_mean=add_mean, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.directional_laplacian(direction=direction, add_mean=add_mean, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].directional_laplacian(direction=direction, add_mean=add_mean, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])
                    
                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_directional_laplace_{direction}"))
                    selected = select(None, tiles)            

        case "Sobel":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Direction:")],
                        [sg.Radio("Horizontal", group_id="DIRECTION_GROUP", default=True,        key="-HORIZONTAL-"),
                         sg.Radio("Vertical",   group_id="DIRECTION_GROUP",                      key="-VERTICAL-")],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency",  group_id="MODE_GROUP",      default=True,        key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-")],
                        [sg.Text("Add Mean:")], 
                        [sg.Radio("True",       group_id="ADD_MEAN_GROUP",                       key="-ADD_MEAN-"),
                         sg.Radio("False",      group_id="ADD_MEAN_GROUP",  default=True,        key="-NOT_ADD_MEAN-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Sobel Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    direction = "horizontal" if vals["-HORIZONTAL-"] else "vertical"
                    add_mean = True if vals["-ADD_MEAN-"] else False
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().sobel(direction=direction, add_mean=add_mean, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.sobel(direction=direction, add_mean=add_mean, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].sobel(direction=direction, add_mean=add_mean, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_sobel_{direction}"))
                    selected = select(None, tiles)

        case "Prewitt":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                is_rgb = selected.img.mode == "RGB"
                layout = [
                        [sg.Text("Channel(s):")],
                        [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-",   enable_events=True),
                         sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", enable_events=True, disabled=not is_rgb),
                         sg.Checkbox("R", key="-R-",   default=True, disabled=True),
                         sg.Checkbox("G", key="-G-",   default=True, disabled=True),
                         sg.Checkbox("B", key="-B-",   default=True, disabled=True)],
                        [sg.Text("Direction:")],
                        [sg.Radio("Horizontal", group_id="DIRECTION_GROUP", default="Upward",    key="-HORIZONTAL-"),
                         sg.Radio("Vertical",   group_id="DIRECTION_GROUP",                      key="-VERTICAL-")],
                        [sg.Text("Mode:")],
                        [sg.Radio("Frequency",  group_id="MODE_GROUP",      default="Frequency", key="-FREQ-"),
                         sg.Radio("Spatial",    group_id="MODE_GROUP",                           key="-SPAT-")],
                        [sg.Text("Add Mean:")], 
                        [sg.Radio("True",       group_id="ADD_MEAN_GROUP",                       key="-ADD_MEAN-"),
                         sg.Radio("False",      group_id="ADD_MEAN_GROUP",  default="False",     key="-NOT_ADD_MEAN-")],
                        button_row("Ok", "Cancel"),
                        ]
                win = sg.Window("Prewitt Parameters", layout, keep_on_top=True, modal=True)
                confirmed = False

                while True:
                    event, vals = win.read()
                    if event in (sg.WIN_CLOSED, "Cancel"):
                        break

                    if event in ("-L-", "-RGB-"):                
                        for k in ("-R-", "-G-", "-B-"):
                            win[k].update(disabled=vals["-L-"])

                    if event == "Ok":
                        if vals["-RGB-"] and not any(vals[k] for k in ("-R-", "-G-", "-B-")):
                            popup_error("Please choose at least one channel", keep_on_top=True)
                            continue
                        confirmed = True
                        break
                win.close()

                if confirmed:
                    direction = "horizontal" if vals["-HORIZONTAL-"] else "vertical"
                    add_mean = True if vals["-ADD_MEAN-"] else False
                    mode = "frequency" if vals["-FREQ-"] else "spatial"
                    
                    if vals["-L-"]:
                        if is_rgb:
                            filtered_img = selected.img.rgb2luma().prewitt(direction=direction, add_mean=add_mean, mode=mode).luma2rgb()
                        else:
                            filtered_img = selected.img.prewitt(direction=direction, add_mean=add_mean, mode=mode)
                    else:
                        channels = list(selected.img.split_channels())
                        for i, k in enumerate(("-R-", "-G-", "-B-")):
                            if vals[k]:
                                channels[i] = channels[i].prewitt(direction=direction, add_mean=add_mean, mode=mode)
                        filtered_img = Img.combine_channels(c1=channels[0], c2=channels[1], c3=channels[2])

                    stem = Path(selected.filename).stem
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_prewitt_{direction}"))
                    selected = select(None, tiles)

        case "Add Two Images":
            if len(tiles) < 2:
                popup_error("Two images needed", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    graph.TKCanvas.itemconfig(selected.bar,    fill="lightblue", outline="gray")
                    graph.TKCanvas.itemconfig(selected.square, fill="lightblue", outline="gray")
                     
                    selected2 = None
                    
                    while True:
                        cmp_event, cmp_values = window.read()
                        if cmp_event == sg.WIN_CLOSED:
                            break
                        if cmp_event == "-GRAPH-" and selected2 is None:
                            figure = graph.get_figures_at_location(cmp_values["-GRAPH-"])
                            if not figure:
                                break
                            for t in tiles:
                                if figure[-1] in t.figures():
                                    selected2 = t
                                    break
                            if selected2 is None:
                                break
                            graph.TKCanvas.itemconfig(selected2.bar,    fill="lightblue", outline="gray")
                            graph.TKCanvas.itemconfig(selected2.square, fill="lightblue", outline="gray")
                        elif cmp_event == "-GRAPH-+UP" and selected2 is not None:
                            break
                    if selected2 is not None:
                        is_rgb = selected.img.mode == "RGB" and selected2.img.mode == "RGB"
                        layout = [
                                [sg.Text("Channel(s):")],
                                [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-"),
                                 sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", disabled=not is_rgb)],
                                button_row("Ok", "Cancel"),
                                ]
                        win = sg.Window("Add Two Images", layout, keep_on_top=True, modal=True)
                        event, vals = win.read()
                        win.close()

                        if event == "Ok":
                            if vals["-L-"] and is_rgb:
                                img1 = selected.img.rgb2luma()
                                img2 = selected2.img.rgb2luma()
                                new_img = Img(img=(img1.img + img2.img - img1.mean()), mode=img1.mode)
                            else:
                                new_img = Img(img=(selected.img.img + selected2.img.img - selected.img.mean()), mode=selected.img.mode)

                            stem = Path(selected.filename).stem
                            tiles.append(Tile(img=new_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_added"))

                    for t in (selected, selected2):
                        if t is not None:
                            graph.TKCanvas.itemconfig(t.bar,    fill="lightgray", outline="gray")
                            graph.TKCanvas.itemconfig(t.square, fill="lightgray", outline="gray")
                    dragging = False
                    mouse_held = False
                    selected = select(None, tiles)
    
        case "Subtract Two Images":
            if len(tiles) < 2:
                popup_error("Two images needed", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    graph.TKCanvas.itemconfig(selected.bar,    fill="lightblue", outline="gray")
                    graph.TKCanvas.itemconfig(selected.square, fill="lightblue", outline="gray")
                     
                    selected2 = None
                    
                    while True:
                        cmp_event, cmp_values = window.read()
                        if cmp_event == sg.WIN_CLOSED:
                            break
                        if cmp_event == "-GRAPH-" and selected2 is None:
                            figure = graph.get_figures_at_location(cmp_values["-GRAPH-"])
                            if not figure:
                                break
                            for t in tiles:
                                if figure[-1] in t.figures():
                                    selected2 = t
                                    break
                            if selected2 is None:
                                break
                            graph.TKCanvas.itemconfig(selected2.bar,    fill="lightblue", outline="gray")
                            graph.TKCanvas.itemconfig(selected2.square, fill="lightblue", outline="gray")
                        elif cmp_event == "-GRAPH-+UP" and selected2 is not None:
                            break
                    if selected2 is not None:
                        is_rgb = selected.img.mode == "RGB" and selected2.img.mode == "RGB"
                        layout = [
                                [sg.Text("Channel(s):")],
                                [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-"),
                                 sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", disabled=not is_rgb)],
                                button_row("Ok", "Cancel"),
                                ]
                        win = sg.Window("Subtract Two Images", layout, keep_on_top=True, modal=True)
                        event, vals = win.read()
                        win.close()

                        if event == "Ok":
                            if vals["-L-"] and is_rgb:
                                new_img = Img(img=(selected.img.rgb2luma().img - selected2.img.rgb2luma().img + selected.img.rgb2luma().mean()), mode=selected.img.rgb2luma().mode)
                            else:
                                new_img = Img(img=(selected.img.img - selected2.img.img + selected.img.mean()), mode=selected.img.mode)

                            stem = Path(selected.filename).stem
                            tiles.append(Tile(img=new_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_subtracted"))

                    for t in (selected, selected2):
                        if t is not None:
                            graph.TKCanvas.itemconfig(t.bar,    fill="lightgray", outline="gray")
                            graph.TKCanvas.itemconfig(t.square, fill="lightgray", outline="gray")
                    dragging = False
                    mouse_held = False
                    selected = select(None, tiles)                        

        case "Multiply Two Images":
            if len(tiles) < 2:
                popup_error("Two images needed", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    graph.TKCanvas.itemconfig(selected.bar,    fill="lightblue", outline="gray")
                    graph.TKCanvas.itemconfig(selected.square, fill="lightblue", outline="gray")
                     
                    selected2 = None
                    
                    while True:
                        cmp_event, cmp_values = window.read()
                        if cmp_event == sg.WIN_CLOSED:
                            break
                        if cmp_event == "-GRAPH-" and selected2 is None:
                            figure = graph.get_figures_at_location(cmp_values["-GRAPH-"])
                            if not figure:
                                break
                            for t in tiles:
                                if figure[-1] in t.figures():
                                    selected2 = t
                                    break
                            if selected2 is None:
                                break
                            graph.TKCanvas.itemconfig(selected2.bar,    fill="lightblue", outline="gray")
                            graph.TKCanvas.itemconfig(selected2.square, fill="lightblue", outline="gray")
                        elif cmp_event == "-GRAPH-+UP" and selected2 is not None:
                            break
                    if selected2 is not None:
                        is_rgb = selected.img.mode == "RGB" and selected2.img.mode == "RGB"
                        layout = [
                                [sg.Text("Channel(s):")],
                                [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-"),
                                 sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", disabled=not is_rgb)],
                                button_row("Ok", "Cancel"),
                                ]
                        win = sg.Window("Multiply Two Images", layout, keep_on_top=True, modal=True)
                        event, vals = win.read()
                        win.close()

                        if event == "Ok":
                            if vals["-L-"] and is_rgb:
                                new_img = Img(img=selected.img.rgb2luma().img * selected2.img.rgb2luma().img, mode=selected.img.rgb2luma().mode)
                            else:
                                new_img = Img(img=selected.img.img * selected2.img.img, mode=selected.img.mode)

                            stem = Path(selected.filename).stem
                            tiles.append(Tile(img=new_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_multiplied"))

                    for t in (selected, selected2):
                        if t is not None:
                            graph.TKCanvas.itemconfig(t.bar,    fill="lightgray", outline="gray")
                            graph.TKCanvas.itemconfig(t.square, fill="lightgray", outline="gray")
                    dragging = False
                    mouse_held = False
                    selected = select(None, tiles)

        case "Divide Two Images":
            if len(tiles) < 2:
                popup_error("Two images needed", keep_on_top=True)
            else:
                if not selected:
                    popup_error("Please select an image", keep_on_top=True)
                else:
                    graph.TKCanvas.itemconfig(selected.bar,    fill="lightblue", outline="gray")
                    graph.TKCanvas.itemconfig(selected.square, fill="lightblue", outline="gray")
                     
                    selected2 = None
                    
                    while True:
                        cmp_event, cmp_values = window.read()
                        if cmp_event == sg.WIN_CLOSED:
                            break
                        if cmp_event == "-GRAPH-" and selected2 is None:
                            figure = graph.get_figures_at_location(cmp_values["-GRAPH-"])
                            if not figure:
                                break
                            for t in tiles:
                                if figure[-1] in t.figures():
                                    selected2 = t
                                    break
                            if selected2 is None:
                                break
                            graph.TKCanvas.itemconfig(selected2.bar,    fill="lightblue", outline="gray")
                            graph.TKCanvas.itemconfig(selected2.square, fill="lightblue", outline="gray")
                        elif cmp_event == "-GRAPH-+UP" and selected2 is not None:
                            break
                    if selected2 is not None:
                        is_rgb = selected.img.mode == "RGB" and selected2.img.mode == "RGB"
                        layout = [
                                [sg.Text("Channel(s):")],
                                [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-"),
                                 sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-", disabled=not is_rgb)],
                                button_row("Ok", "Cancel"),
                                ]
                        win = sg.Window("Divide Two Images", layout, keep_on_top=True, modal=True)
                        event, vals = win.read()
                        win.close()

                        if event == "Ok":
                            if vals["-L-"] and is_rgb:
                                new_img = Img(img=selected.img.rgb2luma().img / (selected2.img.rgb2luma().img + 1e-12), mode=selected.img.rgb2luma().mode)
                            else:
                                new_img = Img(img=selected.img.img / (selected2.img.img + 1e-12), mode=selected.img.mode)

                            stem = Path(selected.filename).stem
                            tiles.append(Tile(img=new_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{stem}_divided"))

                    for t in (selected, selected2):
                        if t is not None:
                            graph.TKCanvas.itemconfig(t.bar,    fill="lightgray", outline="gray")
                            graph.TKCanvas.itemconfig(t.square, fill="lightgray", outline="gray")
                    dragging = False
                    mouse_held = False
                    selected = select(None, tiles)



        case "Gaussian::generation":
            layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",                  group_id="CHANNEL_GROUP",   default=True,        key="-L-"),
                     sg.Radio("RGB",                group_id="CHANNEL_GROUP",                        key="-RGB-")],
                    [sg.Text("Height"),             sg.Input(default_text=512, key="-HEIGHT-",     size=(5, 1))],
                    [sg.Text("Width"),              sg.Input(default_text=512, key="-WIDTH-",      size=(5, 1))],
                    [sg.Text("Background Pixels"),  sg.Input(default_text=0,   key="-BACKGROUND-", size=(5, 1))],
                    [sg.Text("Mean"),               sg.Input(default_text=127, key="-MEAN-",       size=(5, 1))],
                    [sg.Text("Standard Deviation"), sg.Input(default_text=90,  key="-STD-",        size=(5, 1))],
                    [sg.Text("Sigma"),              sg.Input(default_text=0.1, key="-STDFACTOR-",  size=(5, 1))],
                    button_row("Ok", "Cancel"),
                    ]
            win = sg.Window("Gaussian Noise Parameters", layout, keep_on_top=True, modal=True)
            event, vals = win.read()
            win.close()

            if event == "Ok":
                channel = "L" if vals["-L-"] else "RGB"
                try:
                    height     =  int(vals["-HEIGHT-"].strip())
                    width      =  int(vals["-WIDTH-"].strip())
                    background =  int(vals["-BACKGROUND-"].strip())
                    mean       =  float(vals["-MEAN-"].strip())
                    std        =  float(vals["-STD-"].strip())
                    std_factor =  float(vals["-STDFACTOR-"].strip())
                except ValueError:
                    popup_error("Please enter a valid number")
                    continue

                noise = Img.generate_noise(mean=mean, std=std, std_factor=std_factor, height=height, width=width, background=background, mode=channel, noise="gaussian")
                tiles.append(Tile(img=noise, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"gaussian_noise"))
                selected = select(None, tiles)

        case "Periodic::generation": 
            values = [round(i * np.pi / 8, 4) for i in range(8)]
            layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",          group_id="CHANNEL_GROUP", default=True, key="-L-"),
                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",               key="-RGB-")],
                    [sg.Text("Height"),             sg.Input(default_text=512,      key="-HEIGHT-",     size=(5, 1))],
                    [sg.Text("Width"),              sg.Input(default_text=512,      key="-WIDTH-",      size=(5, 1))],
                    [sg.Text("Background Pixels"),  sg.Input(default_text=0,        key="-BACKGROUND-", size=(5, 1))],
                    [sg.Text("Amplitude:"), sg.Input(default_text=50,               key="-AMPLITUDE-",  size=(5, 1))],
                    [sg.Text("Phase"),      sg.Spin(values, initial_value=np.pi/8,  key="-PHASE-", readonly=True, size=(10, 1))],
                    [sg.Text("Fx:"),        sg.Input(default_text=10,               key="-FX-",         size=(5, 1))],
                    [sg.Text("Fy:"),        sg.Input(default_text=0,                key="-FY-",         size=(5, 1))],
                    button_row("Ok", "Cancel"),
                    ]
            win = sg.Window("Periodic Noise Parameters", layout, keep_on_top=True, modal=True)
            event, vals = win.read()
            win.close()

            if event == "Ok":
                channel = "L" if vals["-L-"] else "RGB"
                try:
                    height     = int(vals["-HEIGHT-"].strip())
                    width      = int(vals["-WIDTH-"].strip())
                    background = int(vals["-BACKGROUND-"].strip())
                    amplitude  = float(vals["-AMPLITUDE-"].strip())
                    phase      = float(vals["-PHASE-"])
                    fx         = float(vals["-FX-"].strip())
                    fy         = float(vals["-FY-"].strip())
                except ValueError:
                    popup_error("Please enter a valid number")
                    continue

                noise = Img.generate_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy, height=height, width=width, background=background, mode=channel, noise="periodic")

                tiles.append(Tile(img=noise, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"periodic_noise"))
                selected = select(None, tiles)

        case "Salt and Pepper::generation":
            layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True, key="-L-"),
                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",                 key="-RGB-")],
                    [sg.Text("Height"),             sg.Input(default_text=512,        key="-HEIGHT-",     size=(5, 1))],
                    [sg.Text("Width"),              sg.Input(default_text=512,        key="-WIDTH-",      size=(5, 1))],
                    [sg.Text("Background Pixels"),  sg.Input(default_text=0,          key="-BACKGROUND-", size=(5, 1))],
                    [sg.Text("P:"), sg.Input(default_text=0.01,                       key="-PROB-",       size=(4, 1))],
                    button_row("Ok", "Cancel"),
                    ]
            win = sg.Window("Salt & Pepper Impulse Noise Parameters", layout, keep_on_top=True, modal=True)
            event, vals = win.read()
            win.close()

            if event == "Ok":
                channel = "L" if vals["-L-"] else "RGB"
                try:
                    height     = int(vals["-HEIGHT-"].strip())
                    width      = int(vals["-WIDTH-"].strip())
                    background = int(vals["-BACKGROUND-"].strip())
                    p          = float(vals["-PROB-"].strip())
                except ValueError:
                    popup_error("Please enter a valid number")
                    continue

                noise = Img.generate_noise(p=p, height=height, width=width, background=background, mode=channel, noise="salt and pepper")
                tiles.append(Tile(img=noise, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"s&p_impulse_noise"))
                selected = select(None, tiles)

        case "Bipolar::generation":
            layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True,        key="-L-"),
                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",                        key="-RGB-")],
                    [sg.Text("Height"),             sg.Input(default_text=512,      key="-HEIGHT-",     size=(5, 1))],
                    [sg.Text("Width"),              sg.Input(default_text=512,      key="-WIDTH-",      size=(5, 1))],
                    [sg.Text("Background Pixels"),  sg.Input(default_text=0,        key="-BACKGROUND-", size=(5, 1))],
                    [sg.Text("P:"), sg.Input(default_text=0.01, key="-PROB-", size=(4, 1))],
                    [sg.Text("n1:"), sg.Input(default_text=0, key="-N1-", size=(4, 1)),
                     sg.Text("n2"), sg.Input(default_text=255, key="-N2-", size=(4, 1))],
                    button_row("Ok", "Cancel"),
                    ]
            win = sg.Window("Bipolar Impulse Noise Parameters", layout, keep_on_top=True, modal=True)
            event, vals = win.read()
            win.close()

            if event == "Ok":
                channel = "L" if vals["-L-"] else "RGB"
                try:
                    height     = int(vals["-HEIGHT-"].strip())
                    width      = int(vals["-WIDTH-"].strip())
                    background = int(vals["-BACKGROUND-"].strip())
                    p = float(vals["-PROB-"].strip())
                    n1 = int(vals["-N1-"].strip())
                    n2 = int(vals["-N2-"].strip())
                except ValueError:
                    popup_error("Please enter a valid number")
                    continue

                noise = Img.generate_noise(p=p, n1=n1, n2=n2, height=height, width=width, background=background, mode=channel, noise="bipolar")
                tiles.append(Tile(img=noise, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"bipolar_impulse_noise"))
                selected = select(None, tiles)

        case "Random::generation":
            layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",          group_id="CHANNEL_GROUP",   default=True, key="-L-"),
                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",                 key="-RGB-")],
                    [sg.Text("Height"),             sg.Input(default_text=512,        key="-HEIGHT-",     size=(5, 1))],
                    [sg.Text("Width"),              sg.Input(default_text=512,        key="-WIDTH-",      size=(5, 1))],
                    [sg.Text("Background Pixels"),  sg.Input(default_text=0,          key="-BACKGROUND-", size=(5, 1))],
                    [sg.Text("P:"),                 sg.Input(default_text=0.01,       key="-PROB-",       size=(4, 1))],
                    [sg.Text("Min:"),               sg.Input(default_text=0,          key="-MIN-",        size=(4, 1)),
                     sg.Text("Max"),                sg.Input(default_text=255,        key="-MAX-",        size=(4, 1))],
                    button_row("Ok", "Cancel"),
                    ]
            win = sg.Window("Random Impulse Noise Parameters", layout, keep_on_top=True, modal=True)
            event, vals = win.read()
            win.close()

            if event == "Ok":
                channel = "L" if vals["-L-"] else "RGB"
                try:
                    height     = int(vals["-HEIGHT-"].strip())
                    width      = int(vals["-WIDTH-"].strip())
                    background = int(vals["-BACKGROUND-"].strip())
                    p = float(vals["-PROB-"].strip())
                    n_min = int(vals["-MIN-"].strip())
                    n_max = int(vals["-MAX-"].strip())
                except ValueError:
                    popup_error("Please enter a valid number")
                    continue

                noise = Img.generate_noise(p=p, n_min=n_min, n_max=n_max, height=height, width=width, background=background, mode=channel, noise="random")
                tiles.append(Tile(img=noise, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"random_impulse_noise"))
                selected = select(None, tiles)

        case "Speckle::generation":
            layout = [
                    [sg.Text("Channel(s):")],
                    [sg.Radio("L",          group_id="CHANNEL_GROUP", default=True,   key="-L-"),
                     sg.Radio("RGB",        group_id="CHANNEL_GROUP",                 key="-RGB-")],
                    [sg.Text("Height"),             sg.Input(default_text=512,        key="-HEIGHT-",     size=(5, 1))],
                    [sg.Text("Width"),              sg.Input(default_text=512,        key="-WIDTH-",      size=(5, 1))],
                    [sg.Text("Background Pixels"),  sg.Input(default_text=127,        key="-BACKGROUND-", size=(5, 1))],
                    [sg.Text("Sigma:"),             sg.Input(default_text=0.1,        key="-SIGMA-",      size=(5, 1))],
                    button_row("Ok", "Cancel"),
                    ]
            win = sg.Window("Speckle Noise Parameters", layout, keep_on_top=True, modal=True)
            event, vals = win.read()
            win.close()

            if event == "Ok":
                channel = "L" if vals["-L-"] else "RGB"
                try:
                    height     = int(vals["-HEIGHT-"].strip())
                    width      = int(vals["-WIDTH-"].strip())
                    background = int(vals["-BACKGROUND-"].strip())
                    sigma      = float(vals["-SIGMA-"].strip())
                except ValueError:
                    popup_error("Please enter a valid number")
                    continue

                noise = Img.generate_noise(std_factor=sigma, height=height, width=width, background=background, mode=channel, noise="speckle")
                tiles.append(Tile(img=noise, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"speckle_noise"))
                selected = select(None, tiles)


#        case "Rotate 90° Clockwise":
#            if not selected:
#                popup_error("Please select an image", keep_on_top=True)
#            else:
#                selected.img.rotate()
#                
#        case "Rotate 90° Counterclockwise":
#            if not selected:
#                popup_error("Please select an image", keep_on_top=True)
#            else:
        

        case "Horizontal Flip":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                flipped_img = selected.img.flip(axis="y")
                tiles.append(Tile(img=flipped_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"horizontal_flip"))
                selected = select(None, tiles)

        case "Vertical Flip":
            if not selected:
                popup_error("Please select an image", keep_on_top=True)
            else:
                flipped_img = selected.img.flip(axis="x")
                tiles.append(Tile(img=flipped_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"vertical_flip"))
                selected = select(None, tiles)


        case "Clear All":
            if len(tiles) > 0:
                for t in tiles:
                    selected = t
                    t.delete_figures()
                tiles = []
                selected = None

window.close()
