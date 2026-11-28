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


def kernel_popup(window_size=3):
    layout = [[sg.Input("0", key=(i, j), size=(6, 1)) for j in range(window_size)] for i in range(window_size)]
    layout.append([sg.Button("OK"), sg.Button("Cancel")])
    win = sg.Window(f"{window_size}x{window_size} Kernel", layout, keep_on_top=True, modal=True)
    event, vals = win.read()
    win.close()
    if event != "OK":
        return None
    try:
        return np.array([[float(vals[(i, j)]) for j in range(window_size)] for i in range(window_size)])
    except ValueError:
        sg.popup_error("Every box must be a number", keep_on_top=True)
        return None 


class Tile:
    def __init__(self, img_path=None, img:"Img"=None, x=30, y=10, name=None):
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
menu_def = [
        ['File', ['Import', 'Save', 'Exit']],
        ['Statistics', ['Show Stats', 'Show Histogram', 'Compare Two Images']],
        ['Filters', ['Linear Convolution w/ Window', 'Mean Filter', 'Smart Mean (Gaussian Filter)',  'Differential Rank Impulse Detector (DRID)', 'Rank Order (EV)', 'Rank Order (ER)', 'Wiener']],
        ['Edge Detection', ['Unsharp Masking', 'Laplace 1', 'Laplace 2', 'Sobel', 'Prewitt']],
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
            for t in tiles:
                graph.TKCanvas.itemconfig(t.square, fill="gray", outline="black")
                graph.TKCanvas.itemconfig(t.bar,    fill="gray", outline="black")
            if selected:
                graph.TKCanvas.itemconfig(selected.bar, fill="lightgray", outline="gray")
                graph.TKCanvas.itemconfig(selected.square, fill="lightgray", outline="gray")
        case "Save":
            if selected:
                save_path = sg.popup_get_file(
                        "Save Image As",
                        save_as=True,
                        no_window=True,
                        default_extension=".png",
                        )
                if save_path:
                    selected.img.save(save_path)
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

                            for t in tiles:
                                graph.TKCanvas.itemconfig(t.square, fill="gray", outline="black")
                                graph.TKCanvas.itemconfig(t.bar,    fill="gray", outline="black")

                            graph.TKCanvas.itemconfig(selected.bar,    fill="lightgray", outline="gray")
                            graph.TKCanvas.itemconfig(selected.square, fill="lightgray", outline="gray")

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
                selected.img.histogram(show=True)
            else:
                sg.popup("No Image Selected")
        case "Compare Two Images":
            sg.popup("Feature Not Available") 
        case "Linear Convolution w/ Window":
            window_size = window_size_popup()
            if window_size:
                W = kernel_popup(window_size=window_size)

            if selected:
                filtered_img = selected.img.linear_convolution_with_window(W)
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_linear_convolution"))
            else:
                sg.popup("No Image Selected") 
        case "Mean Filter":
            window_size = window_size_popup()
            if selected:
                filtered_img = selected.img.mean_filter(window_size=window_size)
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_mean_filter"))
            else:
                sg.popup("No Image Selected") 
        case "Smart Mean (Gaussian Filter)":
            # need to enter window size and sigma
            sg.popup("Feature Not Available") 
        case "Differential Rank Impulse Detector (DRID)":
            # need to enter r, s, filtering mode, iterations,
            # window_size, and optional kernel if linear
            # convolution filtering was chosen
            if selected:
                filtered_img = selected.img.drid()
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_drid"))
            else:
                sg.popup("No Image Selected") 
        case "Rank Order (EV)":
            if selected:
                filtered_img = selected.img.rank_order_EV()
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_rank_order_EV"))
            else:
                sg.popup("No Image Selected") 
        case "Rank Order (ER)":
            if selected:
                filtered_img = selected.img.rank_order_ER()
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_rank_order_ER"))
            else:
                sg.popup("No Image Selected") 
        case "Wiener":
            if selected:
                filtered_img = selected.img.wiener()
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_wiener"))
            else:
                sg.popup("No Image Selected") 
        case "Gaussian":
            if selected:
                filtered_img = selected.img.apply_noise(noise="gaussian")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_gaussian_blur"))
            else:
                sg.popup("No Image Selected") 
        case "Salt and Pepper":
            if selected:
                filtered_img = selected.img.apply_noise(noise="salt and pepper")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_s&p_impulse"))
            else:
                sg.popup("No Image Selected") 
        case "Bipolar":
            if selected:
                filtered_img = selected.img.apply_noise(noise="bipolar")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_bipolar"))
            else:
                sg.popup("No Image Selected") 
        case "Random":
            if selected:
                filtered_img = selected.img.apply_noise(noise="random")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_random_impulse"))
            else:
                sg.popup("No Image Selected") 
        case "Motion":
            if selected:
                filtered_img = selected.img.apply_blur(blur="motion")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", "")}_motion_blur"))
            else:
                sg.popup("No Image Selected") 
        case "Defocus":
            if selected:
                filtered_img = selected.img.apply_blur(blur="defocus")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", '')}_defocus_blur"))
            else:
                sg.popup("No Image Selected") 
        case "Unsharp Masking":
            if selected:
                values = [round(i * 0.05, 2) for i in range(1, 101)]
                layout = [
                        [sg.Text("Window size:"), sg.Spin(values, initial_value=1.0, key="n", readonly=True, size=(4, 1))],
                        [sg.Button("Ok"), sg.Button("Cancel")],
                        ]
                win = sg.Window("Window Size", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()
                k = int(vals["n"]) if event == "OK" else None
                if k:
                    filtered_img = selected.img.unsharp_mask(k=k)
                    tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", '')}_unsharp_mask"))
            else:
                sg.popup("No Image Selected") 
        case "Laplace 1":
            if selected:
                layout = [
                        [sg.Text("Laplace 1 Parameters")],
                        [sg.Radio("Upward", group_id="DIRECTION_GROUP", default="Upward", key="Direction"), sg.Radio("Downward", group_id="DIRECTION_GROUP", key="Direction")],
                        [sg.Radio("Frequency", group_id="MODE_GROUP", default="Frequency", key="Mode"), sg.Radio("Spatial", group_id="MODE_GROUP", key="Mode")],
                        [sg.Radio("True", group_id="ADD_MEAN_GROUP", default="True", key="Add Mean"), sg.Radio("False", group_id="ADD_MEAN_GROUP", key="Add Mean")],
                        [sg.Button("Ok"), sg.Button("Cancel")],
                        ]
                win = sg.Window("Window Size", layout, keep_on_top=True, modal=True)
                event, vals = win.read()
                win.close()

                direction = vals["Direction"] if event == "Ok" else None
                dircetion = "upward" if direction is True else "downward"
                add_mean = vals["Add Mean"] if event == "Ok" else None
                mode = vals["Mode"] if event == "Ok" else None
                mode = "frequency" if mode is True else "spatial"

                #direction = "upward"
                #add_mean  = False 
                #mode      = "frequency" 


                filtered_img = selected.img.laplacian1(direction=direction, add_mean=add_mean, mode=mode)
                filtered_img = selected.img.laplacian1(mode="frequency")
                tiles.append(Tile(img=filtered_img, x=spawn_x + 10 * len(tiles), y=spawn_y + 10 * len(tiles), name=f"{selected.filename.replace(".png", '')}_laplace1"))
            else:
                sg.popup("No Image Selected") 


            pass
        case "Laplace 2":
            pass
        case "Sobel":
            pass
        case "Prewitt":
            pass
window.close()
