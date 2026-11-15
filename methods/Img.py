import numpy as np
from PIL import Image
import matplotlib.pyplot as plt

class Img:
    def __init__(self, img_path, mode):
        img = np.array(Image.open(img_path)).astype(np.float64)
        img = img.reshape(img.shape[0], img.shape[1], -1)
        
        self.img = img
        self.height = self.img.shape[0]
        self.width = self.img.shape[1]
        self.size = self.height * self.width
        self.channels = self.img.shape[2]
        self.mode = mode

        self.uv = None

        self.update_stats()

    def update_stats(self):
        self.min, self.max = self.get_min_max()
        self.mean = self.get_mean()
        self.var = self.get_variance()
        self.std = self.get_std()
        self.snr = self.get_SNR()

    def get_min_max(self):
        smallest_pixel = np.full(self.channels, float('inf'))
        greatest_pixel = np.full(self.channels, float('-inf'))

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    smallest_pixel[k] = min(smallest_pixel[k], self.img[i, j, k])
                    greatest_pixel[k] = max(greatest_pixel[k], self.img[i, j, k])
        return smallest_pixel, greatest_pixel

    def get_mean(self):
        sum = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    sum[k] += self.img[i, j, k]
        return sum / self.size


    def get_variance(self):
        var = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    var[k] += (self.img[i, j, k] - self.mean[k])**2
        return var / self.size

    def get_std(self):
        return self.var**0.5

    def get_SNR(self):
        return self.mean / self.std
    
    def MSE(self, comparison_img: "Img"):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width,   "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"

        mse = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    mse[k] += (self.img[i, j, k] - comparison_img.img[i, j, k])**2
        return mse / self.size

    
    def RMSE(self, comparison_img: "Img"):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width, "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"

        return self.MSE(comparison_img)**0.5
    
    def PSNR(self, comparison_img: "Img"):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width, "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"

        psnr = np.zeros(self.channels)
        rmse = self.RMSE(comparison_img)
        for k in range(self.channels):
            if rmse[k] == 0:
                psnr[k] = float('inf')
            else:
                psnr[k] = 20 * np.log10(255 / rmse[k])
        return psnr


    def compare(self, comparison_img: "Img", silent=False):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width, "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"

        mse = self.MSE(comparison_img)
        rmse = mse**0.5
        psnr = 20 * np.log10(255 / rmse)
        
        if not silent:
            print(f"MSE:  {mse}")
            print(f"RMSE: {rmse}")
            print(f"PSNR: {psnr}")

        return mse, rmse, psnr

    def histogram(self, show=True, save_path=None):
        histogram = np.zeros((self.channels, 256), dtype=int)

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    histogram[k, np.clip(int(self.img[i, j, k]), 0, 255)] += 1

            fig = plt.figure()
            plt.bar(np.arange(256), histogram[k], label=f"channel {k}")
            plt.xlabel('Intensities')
            plt.ylabel('Frequency')

            if save_path is not None:
                plt.savefig(save_path)
            if show:
                plt.show()
            plt.close(fig)

        return histogram
    
    def show_stats(self):
        print(f"height:             {self.height}") 
        print(f"width:              {self.width}")
        print(f"channels:           {self.channels}")
        print(f"min-intensity:      {self.min}")
        print(f"max-intensity:      {self.max}")
        print(f"mean:               {self.mean}")
        print(f"variance:           {self.var}")
        print(f"standard-deviation: {self.std}")
        print(f"signal-noise ratio: {self.snr}")


    def rgb2yuv(self, update=True):
        assert self.channels == 3, "rgb2yuv() expected 3 channels"

        yuv = np.array([
            [0.299,     0.587,    0.114],
            [-0.14713, -0.28886,  0.436],
            [0.615,    -0.51499, -0.10001]
            ])

        for i in range(self.height):
            for j in range(self.width):
                self.img[i, j] = yuv @ self.img[i, j]
        
        self.mode = "YUV"
        if update:
            self.update_stats()


    def yuv2rgb(self):
        assert self.channels == 3, "yuv2rgb() expected 3 channels"

        yuv = np.array([
            [1,  0,        1.13983],
            [1, -0.39465, -0.5806],
            [1,  2.03211,  0]
            ])

        for i in range(self.height):
            for j in range(self.width):
                self.img[i, j] = yuv @ self.img[i, j]

        self.mode = "RGB"
        self.update_stats()


    def rgb2luma(self):
        assert self.channels == 3, "rgb2yuv() expected 3 channels"
        self.rgb2yuv(update=False)
        self.uv = np.array(self.img[:, :, 1:3])
        self.img = self.img[:, :, 0:1]
        self.channels = 1
        self.mode = "L"        
        self.update_stats()


    def luma2rgb(self):
        assert self.channels == 1, "luma2rgb() expected 1 channel"
        assert self.uv is not None, "luma2rgb() expected self.uv from rgb2luma()"

        self.img = np.concatenate([self.img, self.uv], axis=-1)
        self.channels = 3
        self.mode = "RGB"
        self.yuv2rgb()

    
    def rgb2hsi(self, update=True):
        assert self.channels == 3, "rgb2hsi() expected 3 channels"
        rgb = self.img / 255
        
        H = np.zeros((self.height, self.width))
        S = np.zeros((self.height, self.width))
        I = np.zeros((self.height, self.width))

        for i in range(self.height):
            for j in range(self.width):
                R = rgb[i, j, 0]
                G = rgb[i, j, 1]
                B = rgb[i, j, 2]

                a = (0.5 * ((R - G) + (R - B)))
                b = ((R - G)**2 + (R - B) * (G - B))**0.5
                if b <= 1e-10:
                    H[i, j] = 0
                else:
                    theta = np.degrees(np.arccos(a / b))
                    H[i, j] = theta if B <= G else 360 - theta

                total = R + G + B
                S[i, j] = 0 if total < 1e-10 else 1 - (3 / (total)) * (min(R, G, B))
                I[i, j] = (total) / 3

        H = H / 360 
        self.img = np.stack([H, S, I], axis=-1)
        self.channels = 3
        self.mode = "HSI"
        if update:
            self.update_stats()


    def hsi2rgb(self, update=True):

        H = self.img[:, :, 0] * 360
        S = self.img[:, :, 1]
        I = self.img[:, :, 2]

        R = np.zeros((self.height, self.width))
        G = np.zeros((self.height, self.width))
        B = np.zeros((self.height, self.width))

        for i in range(self.height):
            for j in range(self.width):
                if H[i, j] < 120:
                    h = H[i, j]
                    B[i, j] = I[i, j] * (1 - S[i, j])
                    R[i, j] = I[i, j] * (1 + S[i, j] * np.cos(np.radians(h)) / np.cos(np.radians(60 - h)))
                    G[i, j] = 3 * I[i, j] - (R[i, j] + B[i, j])
                elif H[i, j] >= 120 and H[i, j] < 240:
                    h = H[i, j] - 120
                    R[i, j] = I[i, j] * (1 - S[i, j])
                    G[i, j] = I[i, j] * (1 + ((S[i, j] * np.cos(np.radians(h))) / (np.cos(np.radians(60 - h)))))
                    B[i, j] = 3 * I[i, j] - (R[i, j] + G[i, j])
                else:
                    h = H[i, j] - 240
                    G[i, j] = I[i, j] * (1 - S[i, j])
                    B[i, j] = I[i, j] * (1 + ((S[i, j] * np.cos(np.radians(h))) / (np.cos(np.radians(60 - h)))))
                    R[i, j] = 3 * I[i, j] - (G[i, j] + B[i, j])

        self.img = np.stack([R, G, B], axis=-1) * 255
        self.channels = 3
        self.mode = "RGB"
        if update:
            self.update_stats()


    def show(self):
        match self.mode:
            case "L":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).show()
            case "RGB":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).show()
            case "HSI":
                for k in range(self.channels):
                    Image.fromarray((self.img[:, :, k] * 255).astype(np.uint8)).show()
            case "YUV":
                for k in range(self.channels):
                    Image.fromarray((self.img[:, :, k]).astype(np.uint8)).show()
    

    def save(self, save_path="img.png"):
        match self.mode:
            case "L":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).save(save_path)
            case "RGB":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).save(save_path)
            case "HSI":
                for k in range(self.channels):
                    Image.fromarray(np.round(np.clip(self.img[:, :, k] * 255, 0, 255)).astype(np.uint8)).save(save_path)
            case "YUV":
                for k in range(self.channels):
                    Image.fromarray(np.round(np.clip(self.img[:, :, k], 0, 255)).astype(np.uint8)).save(save_path)
