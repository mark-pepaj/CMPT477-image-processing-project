import os
import io
import PySimpleGUI as sg
from PIL import Image

def png_bytes(pil_img):
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return buf.getvalue()

def remove_image():
    global image_ids, close_ids
    for fid in image_ids:
        graph.delete_figure(fid)
    image_ids, close_ids = [], []

def show_image(path):
    global image_ids, close_ids
    remove_image()
    pil = Image.open(path)
    pil.thumbnail((W - 40, H - 40))
    w, h = pil.size
    x, y = 20, 20
    box_w = w + 2 * PAD
    box_h = BAR + h + PAD

    frame = graph.draw_rectangle((x, y), (x + box_w, y + box_h), fill_color="#3a3a3a", line_color="#555555")
    bar = graph.draw_rectangle((x, y), (x + box_w, y + BAR), fill_color="#2b2b2b", line_color="#555555")
    name = os.path.basename(path)
    if len(name) > 40:
        name = name[:37] + "..."
    title = graph.draw_text(name, (x + 8, y + BAR / 2), color="white", font=("Helvetica", 10), text_location=sg.TEXT_LOCATION_LEFT)

    m = 3
    #bx1, by1 = x + box_w - BAR + m, y + m
    bx1, by1 = x + box_w - m, y + m
    bx2, by2 = x + box_w - m, y + BAR - m
    btn = graph.draw_rectangle((bx1, by1), (bx2, by2),
                               fill_color="#c0392b", line_color="#c0392b")
    btn_txt = graph.draw_text("X", ((bx1 + bx2) / 2, (by1 + by2) / 2),
                              color="white", font=("Helvetica", 10, "bold"))

    # 5. the image, below the title bar
    pic = graph.draw_image(data=png_bytes(pil), location=(x + PAD, y + BAR))

    image_ids = [frame, bar, title, btn, btn_txt, pic]
    close_ids = [btn, btn_txt]


sg.theme("dark gray 13")
W, H = 2000, 2000
BAR = 26
PAD = 4
pressed = False
dragging = False
image_ids = []
close_ids = []

layout = [
        [sg.Menu([["File", ["Import", "Exit"]]])],
        [sg.Graph(
            canvas_size=(W, H),
            graph_bottom_left=(0, H),
            graph_top_right=(W, 0),
            background_color="#101010",
            key="-GRAPH-",
            enable_events=True,
            drag_submits=True,
            )],
        ]

window = sg.Window("Image Processor", layout, finalize=True, resizable=True)
graph = window["-GRAPH-"]

while True:
    event, values = window.read()
    
    match event:
        case sg.WIN_CLOSED | "Exit":
            break
        case "Import":
            #file = sg.popup_get_file("Choose a file", file_types=((".png files", ".png"),), keep_on_top=True)
            show_image("DATA/images/Barbara.png")
        case "-GRAPH-":
            pos = values["-GRAPH-"]
            if not pressed:
                pressed = True
                hits = graph.get_figures_at_location(pos)
                if any(f in close_ids for f in hits):
                    remove_image()
                elif any(f in image_ids for f in hits):
                    dragging = True
                    last = pos
            elif dragging:
                dx, dy = pos[0] - last[0], pos[1] - last[1]
                for fid in image_ids:
                    graph.move_figure(fid, dx, dy)
                last = pos 
        case "-GRAPH-+UP":
            pressed = False
            dragging = False


window.close()
