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

start_x = 20
start_y = 20

square = None
bar = None
image_id = None
title = None

dragging = False
while True:
    event, values = window.read()
    match event:
        case "Import":
            file = sg.popup_get_file("Choose a file", file_types=((".png files", "*.png"),), keep_on_top=True)
            if file:
                img = Img(img_path=file, mode="Y")
                pil = Image.open(file)

                top_left, bottom_right = (start_x, start_y), (img.width + start_x + 8, img.height + start_y + 8)

                if image_id:
                    graph.delete_figure(image_id)
                    graph.delete_figure(title)
                    graph.delete_figure(bar)
                    graph.delete_figure(square)

                square = graph.draw_rectangle(top_left, bottom_right, fill_color="lightgray", line_color="gray")
                bar = graph.draw_rectangle((start_x, start_y), (img.width + start_x + 8, 0), fill_color="lightgray", line_color="gray")
                title = graph.draw_text(os.path.basename(file), text_location=sg.TEXT_LOCATION_LEFT, location=(24, 10), color="black", font=("Arial", 10))

                (top_left_x, top_left_y), (bottom_right_x, bottom_right_y) = graph.get_bounding_box(square)
                size = (int(img.width), int(img.height))
                image_id = graph.draw_image(data=to_png_bytes(pil, size), location=(top_left_x+4, top_left_y+4))
        case "Save":
            pass
        case sg.WIN_CLOSED | "Exit":
            break
        case "-GRAPH-":
            mouse_x, mouse_y = values["-GRAPH-"]
            if not dragging:
                figure = graph.get_figures_at_location(values["-GRAPH-"])
                if square in figure:
                    dragging = True
                    (top_left_x, top_left_y), _ = graph.get_bounding_box(square)
                    x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y
                if image_id in figure:
                    dragging = True
                    (top_left_x, top_left_y), _ = graph.get_bounding_box(image_id)
                    x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y
                if bar in figure:
                    dragging = True
                    (top_left_x, top_left_y), _ = graph.get_bounding_box(bar)
                    x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y
                if title in figure:
                    dragging = True
                    (top_left_x, top_left_y), _ = graph.get_bounding_box(title)
                    x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y

            else:
                graph.relocate_figure(square, mouse_x - x_off, mouse_y - y_off)
                graph.relocate_figure(bar, mouse_x - x_off, mouse_y - y_off - 20)
                graph.relocate_figure(title, mouse_x - x_off + 4, mouse_y - y_off - 10)
                graph.relocate_figure(image_id, mouse_x - x_off + 4, mouse_y - y_off + 4)
        case "-GRAPH-+UP":
            dragging = False
        # processing methods
        case "Show Stats":
            sg.popup("Feature Not Available") 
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
