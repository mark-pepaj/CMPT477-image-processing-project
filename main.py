import io
import os
import numpy as np
from PIL import Image
import PySimpleGUI as sg
import matplotlib.pyplot as plt

from Img import Img


# generated using Claude
# this function takes an image file and gets the png bytes that PySimpleGUI needs to display the image
def to_png_bytes(img, size=None):
    if size:
        img = img.resize(size)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class Tile:
    def __init__(self, img_path=None, img:"Img"=None, x=30, y=10):
        if img is None and img_path is not None:
            self.pil = Image.open(img_path)
            self.img = Img(img_path=img_path, mode=self.pil.mode)
        elif img is not None and img_path is None:
            self.pil = Image.fromarray(np.clip(np.round(img.img.squeeze()), 0, 255).astype(np.uint8))
            self.img = img

        self.size = (int(self.img.width), int(self.img.height))

        self.pad = 10

        self.bar_x_i = x
        self.bar_y_i = y 

        self.bar_x_f = self.img.height + self.bar_x_i + self.pad
        self.bar_y_f = self.bar_x_i 

        self.square_x_i = self.bar_x_i
        self.square_y_i = self.bar_x_i
        self.square_x_f = self.img.height + self.bar_x_i + self.pad
        self.square_y_f = self.img.width  + self.bar_x_i + self.pad 

        self.image_x = self.bar_x_i + self.pad / 2 
        self.image_y = self.bar_x_i + self.pad / 2

        self.title_x = self.bar_x_i + self.pad/2
        self.title_y = self.bar_y_i + self.pad 

        self.close_x_i = self.bar_x_f - 20 
        self.close_y_i = self.bar_y_i + 2 
        self.close_x_f = self.bar_x_f - 4
        self.close_y_f = self.bar_y_f - 2        

        self.bar = graph.draw_rectangle((self.bar_x_i, self.bar_y_i), (self.bar_x_f, self.bar_y_f), fill_color="lightgray", line_color="gray")
        filename = os.path.basename(img_path) if img_path else "Untitled"
        self.title = graph.draw_text(filename, text_location=sg.TEXT_LOCATION_LEFT, location=(self.title_x, self.title_y), color="black", font=("Arial", 10))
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
menu_def = [
        ['File', ['Import', 'Save', 'Exit']],
        ['Statistics', ['Show Stats', 'Show Histogram', 'Compare Two Images']],
        ['Filters', ['Linear Convolution w/ Window', 'Mean Filter', 'Smart Mean (Gaussian Filter)',  'Differential Rank Impulse Detector (DRID)', 'Rank Order (EV)', 'Rank Order (ER)', 'Wiener']],
        ['Noise', ['Additive', ['Gaussian'], 'Impulse', ['Salt and Pepper', 'Bipolar', 'Random'], 'Multiplicative', [], 'Periodic', []]],
        ['Blur', ['Gaussian', 'Motion', 'Defocus']],
        ]


# this line sets some options
sg.set_options(auto_size_buttons=True,
        margins=(0, 0),
        button_color=sg.COLOR_SYSTEM_DEFAULT)

# this defines the layout of the GUI
# has a menu and a graph
# the graph is like a workspace where images can be shown and dragged around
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

# declare a window which creates the actual GUI from the layout
# some of these parameters are just options that define how the GUI window should behave
window = sg.Window("Image Processor", layout, location=(0, 0), keep_on_top=True, resizable=True, margins=(0, 0), finalize=True)
# create a reference to the Graph
graph = window["-GRAPH-"]



tiles = []
spawn_x = 30
spawn_y = 10
selected = None
dragging = False

# the event loop
while True:
    event, values = window.read()
    match event:
        case "Import":
            file = sg.popup_get_file("Choose a file", file_types=((".png files", "*.png"),), keep_on_top=True)
            if file:
                selected = Tile(img_path=file, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles))
                tiles.append(selected)

#        case "Save":
#            if len(tiles) > 0:
#                save_path = sg.popup_get_file(
#                        "Save Image As",
#                        save_as=True,
#                        no_window=True,
#                        default_extension=".png",
#                        )
#                if save_path:
#                    tiles[0].save(save_path)
                    #sg.popup(f"Saved to:\n{save_path}")
        case sg.WIN_CLOSED | "Exit":
            break
        case "-GRAPH-":
            mouse_x, mouse_y = values["-GRAPH-"]
            if len(tiles) > 0:
                if not dragging:
                    figure = graph.get_figures_at_location(values["-GRAPH-"])
                    if figure:
                        for t in tiles:
                            if figure[-1] in t.figures():
                                selected = t
                                break
                        if figure[-1] not in (selected.close, selected.close_txt):
                            selected.to_front()
                            dragging = True
                            (top_left_x, top_left_y), _ = graph.get_bounding_box(selected.bar)
                            x_off, y_off = mouse_x - top_left_x, mouse_y - top_left_y
                        else:
                            selected.delete_figures()
                            selected = None
                else:
                    if selected:
                        selected.move_figures(x=mouse_x - x_off, y=mouse_y - y_off)
        case "-GRAPH-+UP":
            if selected:
                dragging = False
        # processing methods
        case "Show Stats":
            if selected:
                minimum, maximum, mean, var, std, snr = selected.stats()
                sg.popup(
                        f"Min: {np.round(minimum, 4)}\t  Max: {np.round(maximum, 4)}",
                        f"Mean: {np.round(mean, 4)}\tVariance: {np.round(var, 4)}",
                        f"Standard Deviation: {np.round(std, 4)}",
                        f"SNR:                {np.round(snr, 4)}",
                        title="Image Statistics"
                        )
        case "Show Histogram":
            if selected:
                selected.histogram(show=True)
        case "Compare Two Images":
            sg.popup("Feature Not Available") 
        case "Linear Convolution w/ Window":
            #if selected:
            #    tiles.append(selected.img.linear_convolution_with_window())
            sg.popup("Feature Not Available") 
        case "Mean Filter":
            if selected:
                filtered_img = selected.img.mean_filter(window_size=3)
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles)))
            else:
                sg.popup("No Image Selected") 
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

window.close()
