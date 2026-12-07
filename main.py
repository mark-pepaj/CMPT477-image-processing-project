import io
import os
import numpy as np
import random
import math
from PIL import Image
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from Img import Img

def main():

    img = Img(img_path="DATA/images/SailBoat.tif", mode="L")
    noise = img.apply_noise(std_factor=0.2, noise="speckle")
    noise.show()

    #noise = Img.generate_noise(mean=127, std=90, std_factor=0.2, noise="gaussian")
    #noise = Img.generate_noise(p=0.01, background=100, noise="salt and pepper")
    #noise = Img.generate_noise(p=0.01, background=100, n1=50, n2=150, noise="bipolar")
    #noise = Img.generate_noise(p=0.01, background=100, n_min=0, n2=255, noise="random")
    #noise = Img.generate_noise(mean=127, std=90, background=100, std_factor=0.2, noise="speckle")
    #noise = Img.generate_noise(mean=127, std=90, std_factor=0.2, noise="periodic")

if __name__ == "__main__":
    main()
