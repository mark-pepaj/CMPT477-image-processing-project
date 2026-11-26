import io
import os
import numpy as np
from PIL import Image
import PySimpleGUI as sg

from Img import Img

def to_png_bytes(img, size=None):
    if size:
        img = img.resize(size)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


sg.theme("LightGrey1")

W, H = 2048, 1024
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

window = sg.Window("Image Processor", layout, location=(0, 0), keep_on_top=True, resizable=True, margins=(0, 0), finalize=True)
graph = window["-GRAPH-"]

"""
(20, 20)                    (512 + 20, 20)
        ---------------------
        | title       close |
(30, 30)--------------------- (512 + 30 + pad/2, )
        | ----------------- |
        | |               | |
        | |               | |
        | |               | |
        | |               | |
        | |               | |
        | ----------------- |
        ---------------------
(30, 512 + 30)              (512 + 30 + pad/2, 512 + 30 + pad/2)
"""


pad = 10

bar_x_i = 30
bar_y_i = 10
bar_x_f = 512 + 30 + pad
bar_y_f = 30 

square_x_i = 30
square_y_i = 30 
square_x_f = 512 + 30 + pad
square_y_f = 512 + 30 + pad 

image_x = 30 + pad / 2 
image_y = 30 + pad / 2

title_x = bar_x_i + pad/2
title_y = bar_y_i + pad 

close_x_i = bar_x_f - 20 
close_y_i = bar_y_i + 2 
close_x_f = bar_x_f - 4
close_y_f = bar_y_f - 2


bar = None
title = None
close = None
square = None
image = None
dragging = False

while True:
    event, values = window.read()
    match event:
        case "Import":
            file = sg.popup_get_file("Choose a file", file_types=((".png files", "*.png"),), keep_on_top=True)
            if file:
                img = Img(img_path=file, mode="Y")
                pil = Image.open(file)

                if image:
                    graph.delete_figure(image)
                    graph.delete_figure(title)
                    graph.delete_figure(close)
                    graph.delete_figure(close_txt)
                    graph.delete_figure(bar)
                    graph.delete_figure(square)

                img = Img(img_path=file, mode=pil.mode)
                size = (int(img.width), int(img.height))

                bar = graph.draw_rectangle((bar_x_i, bar_y_i), (bar_x_f, bar_y_f), fill_color="lightgray", line_color="gray")
                title = graph.draw_text(os.path.basename(file), text_location=sg.TEXT_LOCATION_LEFT, location=(title_x, title_y), color="black", font=("Arial", 10))
                close = graph.draw_rectangle((close_x_i, close_y_i), (close_x_f, close_y_f), fill_color="red", line_color="gray")
                close_txt = graph.draw_text("X", text_location=sg.TEXT_LOCATION_LEFT, location=(close_x_i + pad/2 - 2, close_y_i + pad/2 + 3), color="white", font=("Arial", 12))
                square = graph.draw_rectangle((square_x_i, square_y_i), (square_x_f, square_x_f), fill_color="lightgray", line_color="gray")
                image = graph.draw_image(data=to_png_bytes(pil, size), location=(image_x, image_y))
        case "Save":
            if image:
                save_path = sg.popup_get_file(
                        "Save Image As",
                        save_as=True,
                        no_window=True,
                        default_extension=".png",
                        )
                if save_path:
                    img.save(save_path)
                    sg.popup(f"Saved to:\n{save_path}")
        case sg.WIN_CLOSED | "Exit":
            break
        case "-GRAPH-":
            mouse_x, mouse_y = values["-GRAPH-"]
            if not dragging:
                figure = graph.get_figures_at_location(values["-GRAPH-"])
                if figure:
                    if figure[-1] in (bar, title):
                        dragging = True
                        (top_left_x, top_left_y), _ = graph.get_bounding_box(bar)
                        x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y
                    elif figure[-1] in (close, close_txt):
                        graph.delete_figure(image)
                        graph.delete_figure(title)
                        graph.delete_figure(close)
                        graph.delete_figure(close_txt)
                        graph.delete_figure(bar)
                        graph.delete_figure(square)
            else:
                graph.relocate_figure(bar,    mouse_x - x_off, mouse_y - y_off)
                graph.relocate_figure(title,  mouse_x - x_off + pad/2, mouse_y - y_off + pad)
                graph.relocate_figure(close,  mouse_x - x_off + 512 - 10, mouse_y - y_off + 2)
                graph.relocate_figure(close_txt,  mouse_x - x_off + 512 - pad + 3, mouse_y - y_off + pad)
                graph.relocate_figure(square, mouse_x - x_off, mouse_y - y_off + pad + 10)
                graph.relocate_figure(image,  mouse_x - x_off + pad/2, mouse_y - y_off + pad + pad + pad/2)
        case "-GRAPH-+UP":
            dragging = False
        # processing methods
        case "Show Stats":
            if image:
                minimum, maximum, mean, var, std, snr = img.stats()
                sg.popup(
                        f"Min:  {np.round(minimum, 4)}  \tMax:      {np.round(maximum, 4)}",
                        f"Mean: {np.round(mean, 4)}\tVariance: {np.round(var, 4)}",
                        f"Standard Deviation: {np.round(std, 4)}",
                        f"SNR:                {np.round(snr, 4)}",
                        title="Image Statistics"
                        )
        case "Show Histogram":
            sg.popup("Feature Not Available") 
        case "Compare Two Images":
            sg.popup("Feature Not Available") 
        case "Linear Convolution w/ Window":
            sg.popup("Feature Not Available") 
        case "Mean Filter":
            sg.popup("Feature Not Available") 
        case "Smart Mean (Gaussian Filter)":
            sg.popup("Feature Not Available") 
        case "Differential Rank Impulse Detector (DRID)":
            sg.popup("Feature Not Available") 
        case "Rank Order (EV)":
            sg.popup("Feature Not Available") 
        case "Rank Order (ER)":
            sg.popup("Feature Not Available") 
        case "Wiener":
            sg.popup("Feature Not Available") 
        case "Gaussian":
            sg.popup("Feature Not Available") 
        case "Salt and Pepper":
            sg.popup("Feature Not Available") 
        case "Bipolar":
            sg.popup("Feature Not Available") 
        case "Random":
            sg.popup("Feature Not Available") 
        case "Motion":
            sg.popup("Feature Not Available") 
        case "Defocus":
            sg.popup("Feature Not Available") 
        case "Documentation":
            sg.popup("Feature Not Available") 

window.close()
