# import the Img class from Img.py which I designed
from Img import Img
import numpy as np

def main():

    # create an object of the image from the path to the file and specify the mode
#    img = Img(img_path="DATA/images/Airplane-F16.tif", mode="RGB")
#    R, G, B = img.split_channels()
#
#    noisy_R = R.apply_noise(mean=R.mean(), std_factor=0.2, noise="gaussian")
#    noisy_G = G.apply_noise(mean=G.mean(), std_factor=0.2, noise="gaussian")
#    noisy_B = B.apply_noise(mean=B.mean(), std_factor=0.2, noise="gaussian")
#    
#    noisy_img = Img.combine_channels(noisy_R, noisy_G, noisy_B)
#
#    filtered_R = noisy_R.rank_order_EV(EV_scaler=2.5)
#    filtered_G = noisy_G.rank_order_EV(EV_scaler=2.5)
#    filtered_B = noisy_B.rank_order_EV(EV_scaler=2.5)
#
#    filtered_img = Img.combine_channels(filtered_R, filtered_G, filtered_B)
#
#    print("Noisy image")
#    img.compare(comparison_img=noisy_img)
#    filtered_img.compare(comparison_img=noisy_img)
#
#    print()
#    print("Image filtered with rank order ev, adaptive ev * 2.5")
#    img.rgb2luma().compare(comparison_img=filtered_img.rgb2luma())
#    img.compare(comparison_img=filtered_img)


    img = Img(img_path="DATA/images/Airplane-F16.tif", mode="RGB")
    R, G, B = img.split_channels()

    noisy_R = R.apply_noise(p=0.01, noise="salt and pepper")
    noisy_G = G.apply_noise(p=0.01, noise="salt and pepper")
    noisy_B = B.apply_noise(p=0.01, noise="salt and pepper")
    
    noisy_img = Img.combine_channels(noisy_R, noisy_G, noisy_B)

    filtered_R = noisy_R.drid()
    filtered_G = noisy_G.drid()
    filtered_B = noisy_B.drid()

    filtered_img = Img.combine_channels(filtered_R, filtered_G, filtered_B)

    print("Noisy image")
    img.rgb2luma().compare(comparison_img=noisy_img.rgb2luma(), stats=["PSNR"])
    #noisy_img.show()
    
    print("\nImage filtered with rank order ev, adaptive ev * 2.5")
    img.rgb2luma().compare(comparison_img=filtered_img.rgb2luma(), stats=["PSNR"])
    #img.compare(comparison_img=filtered_img)
    filtered_img.show()

if __name__ == "__main__":
    main()



