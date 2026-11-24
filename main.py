import io
import os
import numpy as np
from PIL import Image
import PySimpleGUI as sg

from Img import Img


def show_image(img, filename):
    cw, ch = graph.get_size()
    img = Image.fromarray(img.squeeze().astype(np.uint8))
    img.thumbnail((cw - 40 - 2 * PAD, ch - 40 - BAR - PAD))
    buf = io.BytesIO()
    img.save(buf, format="PNG", compress_level=0)

    data = buf.getvalue()
    w, h = img.size
    x, y = 20, 20

    x_frame = img.width + 2 * PAD 
    y_frame = BAR + img.height + PAD

    frame = graph.draw_rectangle((x, y), (x + x_frame, y + y_frame), fill_color="#AAAAAA", line_color="#757575")
    bar = graph.draw_rectangle((x, y), (x + x_frame, y + BAR), fill_color="#969696", line_color="#757575")
    if len(filename) > 40:
        filename = filename[:37] + "..."
    title = graph.draw_text(filename, (x + 8, y + BAR / 2), color="#FFFFFF", font=("Helvetica", 11), text_location=sg.TEXT_LOCATION_LEFT)

    m = 3
    bx1, by1 = x + x_frame - BAR + m, y + m
    bx2, by2 = x + x_frame - m, y + BAR - m
    btn = graph.draw_rectangle((bx1, by1), (bx2, by2), fill_color="Red", line_color="Black")
    btn_text = graph.draw_text("X", ((bx1 + bx2) / 2, (by1 + by2 + m) / 2), color="White", font=("Helvetica", 12, "bold"))

    pic = graph.draw_image(data=data, location=(x + PAD, y + BAR))


sg.theme("LightGrey1")

W, H = 2048, 1024
BAR = 32
PAD = 8
background_color = "#FFFFFF"

menu_def = [
        ['File', ['Import', 'Save', 'Exit']],
        ['Statistics', ['Show Stats', 'Show Histogram', 'Compare Two Images']],
        ['Filters', ['Linear Convolution w/ Window', 'Mean Filter', 'Smart Mean (Gaussian Filter)',  'Differential Rank Impulse Detector (DRID)', 'Rank Order (EV)', 'Rank Order (ER)', 'Wiener']],
        ['Noise', ['Additive', ['Gaussian'], 'Impulse', ['Salt and Pepper', 'Bipolar', 'Random'], 'Multiplicative', [], 'Periodic', []]],
        ['Blur', ['Gaussian', 'Motion', 'Defocus']],
        ['Help', 'Documentation'], 
        ]

sg.set_options(auto_size_buttons=True,
        margins=(0, 0),
        button_color=sg.COLOR_SYSTEM_DEFAULT)

layout = [[sg.Menu(menu_def)],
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

window = sg.Window("Image Processor", layout, location=(0, 0), keep_on_top=True, resizable=True, margins=(0, 0)).Finalize()
windows = []
graph = window["-GRAPH-"]

image_window = None
while True:
    event, values = window.read()

    match event:
        case "Import":
            file = sg.popup_get_file("Choose a file", file_types=((".png files", "*.png"),), keep_on_top=True)
            if file:
                windows.append(Img(img_path=file, mode="L"))
        case "Save":
            # Open the native Save As dialog
            save_path = sg.popup_get_file(
                "Save Image As",
                save_as=True,
                no_window=True,
                default_extension=".png",
                file_types=(("PNG Files", "*.png"), ("JPEG Files", "*.jpg"), ("TIFF Files", "*.tif"))
            )
            if save_path:
                Image.fromarray(window[0].img).save(save_path)
                sg.popup("Saved!", f"Image saved to {save_path}")
        case sg.WIN_CLOSED | "Exit":
            break
    for win in windows:
        show_image(img=win.img, filename=os.path.basename(file))


window.close()
