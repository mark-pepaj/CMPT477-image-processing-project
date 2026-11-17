import numpy as np
from PIL import Image
import PySimpleGUI as sg

sg.theme("dark gray 13")

menu_def = [
        ['File', ['Import', 'Save', 'Exit']],
        ['Statistics', ['Compute Statistics', 'Show Histogram', 'Compare Two Images']],
        ['Spatial Filters', ['Linear Convolution w/ Window', 'Mean Filter', 'Smart Mean (Gaussian Filter)',  'Differential Rank Impulse Detection (DRID)', 'Rank Order (EV)', 'Rank Order (ER)']],
        ['Frequency Filters', ['Wiener']],
        ['Noise', ['Additive', ['Gaussian'], 'Multiplicative', [], 'Impulse', ['Salt and Pepper', 'Bipolar', 'Random'], 'Periodic', []]],
        ['Blur', ['Gaussian', 'Motion', 'Focal Defocus']],
        ['Help', 'Documentation'], 
        ]

sg.set_options(auto_size_buttons=True,
        margins=(0, 0),
        button_color=sg.COLOR_SYSTEM_DEFAULT)

layout = [[sg.Menu(menu_def)],
          ]

window = sg.Window("Image Processor", layout, location=(0, 0), keep_on_top=True, resizable=True).Finalize()

while True:
    event, values = window.read()

    match event:
        case "Import":
            file = sg.popup_get_file("Choose a file", file_types=((".png files", ".png"),), keep_on_top=True)
            if file is not None:
                window["-IMAGE-"].update(file)
        case "Save":
            pass
        case sg.WIN_CLOSED:
            break
        case "Exit":
            break


window.close()
