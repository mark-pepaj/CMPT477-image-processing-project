import io
import os
import numpy as np
from PIL import Image

from Img import Img

img = Img(img_path="../DATA/images/Airplane-F16_Y.tif", mode="Y")
W = Img.gaussian_kernel(window_size=3, std=5)

blurry_img = img.linear_convolution_with_window(W)
blurry_img.show()

K = Img(img=blurry_img.img - blurry_img.rank_order_EV(EV_scaler=2.5).img, mode=blurry_img.mode).variance() / blurry_img.variance()

H = Img.gaussian_kernel(window_size=3, std=5)
H = Img.spatial_to_frequency(H)

H_conj = np.conj(H)
G = np.fft.fft2(blurry_img.img[:, :, 0])


deblurred_img = np.fft.ifft2((H_conj / (np.abs(H**2) + K)) * G).real
deblurred_img = Img(img=deblurred_img, mode="Y")
deblurred_img.show()

ISNR = 10 * np.log1p(((img.img - blurry_img.img).sum())**2 / ((img.img - deblurred_img.img).sum())**2)
print(ISNR)



#deblurred_img = blurry_img.wiener()
#deblurred_img.show()
