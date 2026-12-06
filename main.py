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

    amplitude = 50
    phase = np.pi / 2 
    fx = 10
    fy = 0
    noise = img.apply_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy, noise="periodic")
    noise.show()



if __name__ == "__main__":
    main()
