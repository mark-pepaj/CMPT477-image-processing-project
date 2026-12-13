import io
import os
import numpy as np
import random
import math
from PIL import Image
import matplotlib.pyplot as plt
from matplotlib.figure import Figure


class Img:
    # constructor takes either a path to an image file or an image as a numpy array,
    # and the mode of the image (RGB, HSI, YUV, R, G, B, H, S, etc. etc.)
    def __init__(self, img_path=None, img=None, mode=None, dtype=np.float64):
        assert img_path is not None or img is not None, "Img needs path to image file, img_path, or image array, img, none given."
        if img_path is not None and img is None:
            img = np.array(Image.open(img_path)).astype(np.float64)
         
        # img is reshaped so that 3D images stay the same but 2D images are shaped as (:, :, 1)
        # this allows functions to easily process 3D images and 2D images by looping over the channels
        self.img = np.asarray(img, dtype=dtype).reshape(img.shape[0], img.shape[1], -1).copy()
        self.height = self.img.shape[0]
        self.width = self.img.shape[1]
        self.size = self.height * self.width
        self.channels = self.img.shape[2]

        if mode == "N/A":
            mode = Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8).squeeze()).mode
        self.mode = mode

        self.dtype = dtype
        # save the uv from YUV, so that a Y image can be restored to YUV
        self.uv = None


    # get the smallest pixel; for 3D images it returns smallest for each channel
    def min(self):
        smallest_pixel = np.full(self.channels, float('inf'))

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    smallest_pixel[k] = min(smallest_pixel[k], self.img[i, j, k])
        return smallest_pixel

    # get the greatest pixel; for 3D images it returns greatest for each channel
    def max(self):
        greatest_pixel = np.full(self.channels, float('-inf'))

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    greatest_pixel[k] = max(greatest_pixel[k], self.img[i, j, k])
        return greatest_pixel

    # get the mean of the image; for 3D images it returns mean for each channel
    def mean(self):
        sum = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    sum[k] += self.img[i, j, k]
        return sum / self.size


    # get the variance of the image; for 3D images it returns variance for each channel
    def variance(self, mean=None):
        if mean is None:
            mean = self.mean()
        var = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    var[k] += (self.img[i, j, k] - mean[k])**2
        return var / self.size

    # get the standard deviation of the image; for 3D images it returns standard deviation for each channel
    def std(self, var=None):
        if var is None:
            return self.variance()**0.5
        return var**0.5

    # get the signal-to-noise ratio of the image
    def SNR(self, mean=None, std=None):
        if mean is None and std is None:
            return self.mean() / self.std()
        if mean is not None and std is not None:
            return mean / std
        if mean is not None and std is None:
            return mean / self.std()
        if mean is None and std is not None:
            return self.mean() / std
    
    
    # get the mean square error between two images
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

    
    # get the root mean square error between two images
    def RMSE(self, comparison_img: "Img"):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width, "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"

        return self.MSE(comparison_img)**0.5
    

    # get the peak signal to noise ratio between two images (standard deviation between the images)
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
    
    @staticmethod
    def BSNR(blurry_img: "Img", deblurred_img: "Img"):
        if blurry_img.mode == "RGB":
            noise = blurry_img.rgb2luma().rank_order_EV()
        else:
            noise = blurry_img.rank_order_EV()
    
        noise_variance = Img.local_variance((blurry_img.img - noise.img).reshape(-1))
        return 10 * np.log10(((blurry_img.img - deblurred_img.img)**2).sum() / (deblurred_img.size * noise_variance))

    @staticmethod
    def ISNR(original_img: "Img", blurry_img: "Img", deblurred_img: "Img"):
        return 10 * np.log10(((original_img.img - blurry_img.img)**2).sum() / ((original_img.img - deblurred_img.img)**2).sum())


    # get the MSE, RMSE, and PSNR all at once and print
    # can also select only one or two of them (i.g. "RMSE", "PSNR")
    def compare(self, comparison_img: "Img", stats=["MSE", "RMSE", "PSNR"]):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width, "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"
    
        mse = self.MSE(comparison_img)
        rmse = mse**0.5
        psnr = np.zeros(self.channels)
        for k in range(self.channels):
            if rmse[k] == 0:
                psnr[k] = float("inf")
            else:
                psnr[k] = 20 * np.log10(255 / rmse[k])
        
        if "MSE" in stats:
            print(f"MSE:  {mse}")
        if "RMSE" in stats:
            print(f"RMSE: {rmse}")
        if "PSNR" in stats:
            print(f"PSNR: {psnr}")

        return mse, rmse, psnr


    # get the histogram of an image as an object of Img
    def histogram(self):
        histogram = np.zeros(256, dtype=int)

        img = np.zeros((self.height, self.width))
        for k in range(self.channels):
            img[:, :] += self.img[:, :, k]
        img /= self.channels

        for i in range(self.height):
            for j in range(self.width):
                histogram[np.clip(int(np.round(img[i, j])), 0, 255)] += 1
        
        dpi = 75
        fig = Figure(figsize=(self.width / dpi, self.height / dpi), dpi=dpi)
        ax = fig.subplots()
        x = np.arange(256)

        ax.fill_between(x, histogram, step="mid", color="gray", alpha=0.3)
        ax.step(x, histogram, where="mid", color="gray", linewidth=0.8)

        ax.set_xlim(0, 255)
        ax.set_xlabel("Intensity")
        ax.set_ylabel("Frequency")
        fig.tight_layout()

        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        buf.seek(0)

        return Img(img=np.array(Image.open(buf).convert("L")), mode="L", dtype=self.dtype)


    def magnitude_spectrum(self, dimensions=2):
        if self.mode not in ("FFT", "FR", "FG", "FB"):
            img = self.spatial2fft().img
        else:
            img = self.img.copy()

        magnitude = np.log1p(np.abs(np.fft.fftshift(img, axes=(0, 1))))
        magnitude = (magnitude - magnitude.min()) / (np.ptp(magnitude) + 1e-12) * 255
        magnitude = np.round(magnitude).astype(np.uint8).squeeze()
        magnitude = magnitude.reshape(magnitude.shape[0], magnitude.shape[1], -1)

        if dimensions == 2:
            return Img(img=magnitude.squeeze(), mode="L", dtype=self.dtype)
        
        magnitude = magnitude.squeeze()

        x = np.arange(magnitude.shape[0])
        y = np.arange(magnitude.shape[1])

        X, Y = np.meshgrid(y, x)
        fig = Figure(figsize=(5, 5))
        ax = fig.add_subplot(projection="3d")

        # 3D plot of the magnitude spectrum
        ax.plot_surface(X, Y, magnitude, cmap="viridis", rcount=128, ccount=128, linewidth=0)

        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        buf.seek(0)

        return Img(img=np.array(Image.open(buf).convert("RGB")), mode="RGB", dtype=self.dtype)

        
    

    # compute and print the stats of an image
    def stats(self, show=False):
        minimum = self.min()
        maximum = self.max()
        mean = self.mean()
        var = self.variance(mean=mean)
        std = self.std(var=var)
        snr = self.SNR(mean=mean, std=std)
        
        if show:
            print(f"height:             {self.height}") 
            print(f"width:              {self.width}")
            print(f"channels:           {self.channels}")
            print(f"min-intensity:      {minimum[-1]:.4f}")
            print(f"max-intensity:      {maximum[-1]:.4f}")
            print(f"mean:               {mean[-1]:.4f}")
            print(f"variance:           {var[-1]:.4f}")
            print(f"standard-deviation: {std[-1]:.4f}")
            print(f"signal-noise ratio: {snr[-1]:.4f}")
        
        return self.height, self.width, self.channels, minimum, maximum, mean, var, std, snr


    # convert an RGB image to YUV
    def rgb2yuv(self):
        # image must be RGB
        assert self.mode == "RGB", "rgb2yuv() expected an RGB image"
        
        yuv_img = Img(img=self.img.copy(), mode="YUV", dtype=self.dtype)
        yuv = np.array([
            [0.299,     0.587,    0.114],
            [-0.14713, -0.28886,  0.436],
            [0.615,    -0.51499, -0.10001]
            ])

        for i in range(self.height):
            for j in range(self.width):
                yuv_img.img[i, j] = yuv @ yuv_img.img[i, j]

        return yuv_img 


    # convert a YUV image to RGB 
    def yuv2rgb(self):
        # image must be YUV
        assert self.mode == "YUV", "yuv2rgb() expected a YUV image"
        
        rgb_img = Img(img=self.img.copy(), mode="RGB", dtype=self.dtype)
        inv_yuv = np.array([
            [1,  0,        1.13983],
            [1, -0.39465, -0.5806],
            [1,  2.03211,  0]
            ])

        for i in range(self.height):
            for j in range(self.width):
                rgb_img.img[i, j] = inv_yuv @ rgb_img.img[i, j]

        return rgb_img

    
    # convert RGB image to YUV and extract the Luminosity channel
    def rgb2luma(self):
        # image must be RGB
        assert self.mode == "RGB", "rgb2yuv() expected an RGB image"
        luma_img = self.rgb2yuv()
        luma_img.uv = luma_img.img[:, :, 1:3]
        luma_img.img = luma_img.img[:, :, 0:1]
        luma_img.mode = "L"
        luma_img.channels = 1
        
        return luma_img

    
    # convert image from Luminosity channel back to RGB
    def luma2rgb(self):
        # image must be Y channel image
        assert self.mode == "L", "luma2rgb() expected an image in the Y channel"
        # image must contain the .uv attribute which is passed down from rgb2luma(), without it the image cannot be restored
        assert self.uv is not None, "luma2rgb() expected self.uv from rgb2luma()"

        yuv_img = Img(img=np.concatenate([self.img, self.uv], axis=-1), mode="YUV", dtype=self.dtype)
        rgb_img = yuv_img.yuv2rgb()

        return rgb_img

    
    # convert image from RGB to HSI
    def rgb2hsi(self):
        # image must be RGB
        assert self.mode == "RGB", "rgb2hsi() expected an RGB image"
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
                    theta = np.degrees(np.arccos(np.clip(a / b, -1, 1)))
                    H[i, j] = theta if B <= G else 360 - theta

                total = R + G + B
                S[i, j] = 0 if total < 1e-10 else 1 - (3 / (total)) * (min(R, G, B))
                I[i, j] = (total) / 3

        H = H / 360 
        hsi_img = Img(img=np.stack([H, S, I], axis=-1), mode="HSI", dtype=self.dtype)
        hsi_img.channels = 3

        return hsi_img


    # convert image from HSI back to RGB
    def hsi2rgb(self):
        # image must be HSI
        assert self.mode == "HSI", "hsi2rgb() expected an HSI image"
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

        rgb_img = Img(img=np.stack([R, G, B], axis=-1) * 255, mode="RGB", dtype=self.dtype)
        rgb_img.channels = 3
        return rgb_img


    # returns noise model as array
    # takes mean and std for the noise
    def gaussian_noise(self, mean=127, std=90):
        def box_muller(m, sigma):
            r = 1 - random.random()
            fi = random.random()
            z1 = np.sqrt(-2 * np.log(r)) * np.sin(2 * math.pi * fi)
            z2 = np.sqrt(-2 * np.log(r)) * np.cos(2 * math.pi * fi)
            
            x1 = m + z1 * sigma
            x2 = m + z2 * sigma

            return x1, x2
        
        noise = np.zeros((self.height, self.width + (self.width % 2)))
        for i in range(self.height):
            for j in range(0, self.width + (self.width % 2), 2):
                noise[i, j], noise[i, j+1] = box_muller(m=mean, sigma=std)

        return np.clip(np.round(noise[:, :self.width]), 0, 255)


    # returns noisy image as array
    # takes percentage of affected pixels
    def salt_and_pepper_impulse_noise(self, p=0.01):
        affected_pixels = int(np.round(p * (self.size)))

        noise = self.img.copy()
        for k in range(self.channels):
            for i in range(affected_pixels):
                x, y = random.randint(0, self.height - 1), random.randint(0, self.width - 1)
                pixel_value = random.randint(0, 1)
                if pixel_value == 0:
                    noise[x, y, k] = 0
                else:
                    noise[x, y, k] = 255
        return np.clip(np.round(noise), 0, 255)


    # returns noisy image as an array
    # takes percentage of affected pixels, and two values for the impulse pixels
    def bipolar_impulse_noise(self, p=0.01, n1=0, n2=255):
        affected_pixels = int(np.round(p * self.size))
        
        noise = self.img.copy()
        for k in range(self.channels):
            for i in range(affected_pixels):
                x, y = random.randint(0, self.height - 1), random.randint(0, self.width - 1)
                pixel_value = random.randint(0, 1)
                if pixel_value == 0:
                    noise[x, y, k] = n1
                else:
                    noise[x, y, k] = n2
        return np.clip(np.round(noise), 0, 255)


    # returns the noisy image as an array
    # takes the percentage of affected pixels, and a min and max value for the impulse pixels
    def random_impulse_noise(self, p=0.01, n_min=0, n_max=255):
        affected_pixels = int(np.round(p * self.size))

        noise = self.img.copy()
        for k in range(self.channels):
            for i in range(affected_pixels):
                x, y = random.randint(0, self.height - 1), random.randint(0, self.width - 1)
                pixel_value = random.randint(n_min, n_max)
                noise[x, y, k] = pixel_value 
        return np.clip(np.round(noise), 0, 255)


    def speckle_noise(self, std_factor=0.05):
        half_width = std_factor * 3**0.5
        noise = np.random.uniform(1 - half_width, 1 + half_width, size=self.img.shape)

        return np.clip(np.round(self.img * noise), 0, 255)
            

    def periodic_noise(self, amplitude=30, phase=0, fx=10, fy=0):
        X, Y = np.mgrid[0:self.height, 0:self.width]

        sinusoid = amplitude * np.sin(2 * np.pi * (fx * X / self.height + fy * Y / self.width) + phase)
        noise = self.img.astype(np.float64) + sinusoid[:, :, None]

        return np.clip(np.round(noise), 0, 255)


    @staticmethod 
    def generate_noise(mean=127, std=90, std_factor=0.2, p=0.1, n1=0, n2=255, n_min=0, n_max=255, amplitude=30, phase=0, fx=10, fy=0, height=512, width=512, background=127, mode="L", noise="gaussian"):
        channels = 1 if mode == "L" else 3
        canvas = Img(img=np.full((height, width, channels), background, dtype=np.float64), mode=mode)
        
        noise_model = None 
        match noise:
            case "gaussian":
                std *= std_factor

                noise_model = canvas.img.copy()

                for k in range(channels):
                    noisy_canvas   = canvas.gaussian_noise(mean=mean, std=std)
                    noise_model[:, :, k] = np.clip(np.round(noisy_canvas), 0, 255)

            case "salt and pepper":
                noise_model = canvas.salt_and_pepper_impulse_noise(p=p)

            case "bipolar":
                noise_model = canvas.bipolar_impulse_noise(p=p, n1=n1, n2=n2)

            case "random":
                noise_model = canvas.random_impulse_noise(p=p, n_min=n_min, n_max=n_max)
    
            case "speckle":
                noise_model = canvas.speckle_noise(std_factor=std_factor)

            case "periodic":
                noise_model = canvas.periodic_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy)
        
        if noise_model is not None:
            noise_model = Img(img=noise_model, mode=mode)
            return noise_model


    # applies different types of noise to an image and returns a noisy image as an Img object
    def apply_noise(self, std_factor=0.2, p=0.1, n1=0, n2=255, n_min=0, n_max=255, amplitude=30, phase=0, fx=10, fy=0, noise="gaussian"):
        noisy_img = None
        match noise:
            case "gaussian":
                mean = self.mean()
                sigma = self.rgb2luma().std()[0] if self.mode == "RGB" else self.std()[0]
                sigma *= std_factor

                noisy_img = self.img.copy()
                for k in range(self.channels):
                    noise_model = self.gaussian_noise(mean=mean[k], std=sigma)
                    noisy_img[:, :, k] = np.clip(np.round(noisy_img[:, :, k] + noise_model - mean[k]), 0, 255)

            case "salt and pepper":
                noisy_img = self.salt_and_pepper_impulse_noise(p=p)

            case "bipolar":
                noisy_img = self.bipolar_impulse_noise(p=p, n1=n1, n2=n2)

            case "random":
                noisy_img = self.random_impulse_noise(p=p, n_min=n_min, n_max=n_max)

            case "speckle":
                noisy_img = self.speckle_noise(std_factor)

            case "periodic":
                noisy_img = self.periodic_noise(amplitude=amplitude, phase=phase, fx=fx, fy=fy)

        if noisy_img is not None:
            noisy_img = Img(img=noisy_img, mode=self.mode, dtype=self.dtype)
            noisy_img.uv = None if self.uv is None else self.uv.copy()
            return noisy_img

    
    # applies padding to the image and returns the padded image as an Img object
    # can do zero padding or mirror padding
    def pad(self, pad_width=1, mode="mirror", return_object=True):  
        padded_img = self.img.copy()
        match mode:
            case "zero":
                zeros = np.zeros((padded_img.shape[0], pad_width, self.channels))
                padded_img = np.append(zeros, padded_img, axis=1)
                padded_img = np.append(padded_img, zeros, axis=1)

                zeros = np.zeros((pad_width, padded_img.shape[1], self.channels))
                padded_img = np.append(zeros, padded_img, axis=0)
                padded_img = np.append(padded_img, zeros, axis=0)
            case "mirror":
                left_edge = np.fliplr(padded_img[:, 1:pad_width+1])
                right_edge = np.fliplr(padded_img[:, (-1 - pad_width):-1])
                padded_img = np.append(left_edge, padded_img, axis=1)
                padded_img = np.append(padded_img, right_edge, axis=1)

                top_edge = np.flipud(padded_img[1 : pad_width + 1, :])
                bottom_edge = np.flipud(padded_img[(-1 - pad_width) : -1, :])
                padded_img = np.append(top_edge, padded_img, axis=0)
                padded_img = np.append(padded_img, bottom_edge, axis=0)
            case "apodize":
                pass

        if return_object:
            padded_img = Img(img=padded_img, mode=self.mode, dtype=self.dtype)
            padded_img.uv = None if self.uv is None else self.uv.copy()
            return padded_img

        return padded_img


    # takes a kernel and performs linear convolution with the image and the kernel
    def linear_convolution_with_window(self, W, mode="spatial", clip=True):
        window_size = W.shape[0]
        filtered_img = self.img.copy()
        match mode:
            case "spatial":
                img = self.pad(pad_width=(window_size//2), mode="mirror", return_object=False)
                for k in range(self.channels):
                    for i in range(self.height):
                        for j in range(self.width):
                            window = img[i:window_size+i, j:window_size+j, k]
                            filtered_img[i, j, k] = (window.reshape(1, -1) @ W.reshape(-1, 1)).item()
            case "frequency":
                H = self.spatial_to_frequency(W=W[::-1, ::-1], pad_height=self.height, pad_width=self.width)
                G = np.fft.fft2(self.img, axes=(0, 1))
                filtered_img = np.fft.ifft2(G * H[:, :, None], axes=(0, 1)).real

        filtered_img = Img(img=filtered_img, mode=self.mode, dtype=self.dtype)
        if clip:
            filtered_img.img = np.clip(np.round(filtered_img.img), 0, 255)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img 
    

    # takes a window size for the filter
    # performs linear convolution with the filter
    # can do spatial or frequency domain processing, frequency is default for speed
    def mean_filter(self, window_size, mode="frequency"):
        W = np.ones((window_size, window_size))
        W = W / W.sum()
        return self.linear_convolution_with_window(W=W, mode=mode)


    # takes the window size and a parameter sigma and generates a gaussian mean kernel
    # performs linear convolution with the kernel
    # can do spatial or frequency domain processing, frequency is default for speed
    def gaussian_mean(self, window_size=None, std=1, mode="frequency"):
        W = self.gaussian_kernel(window_size, std)
        return self.linear_convolution_with_window(W, mode=mode)


    # builds a normalized (window_size x window_size) gaussian kernel
    @staticmethod
    def gaussian_kernel(window_size=None, std=1):
        if window_size == None:
            window_size = 2 * math.ceil(3 * std) + 1
        W = np.zeros((window_size, window_size))
        for i in range(window_size):
            for j in range(window_size):
                x, y = i - window_size//2, j - window_size//2
                W[i, j] = math.exp(-(x**2 + y**2) / (2 * std**2))
        return W / W.sum()


    # takes window size; can use fixed EV or adaptive EV
    # can also scale the EV with EV_scaler
    def rank_order_EV(self, window_size=3, EV=25, EV_scaler=1, adaptive_EV=True, iterations=1):
        # make a copy of the noisy image
        filtered_img = self.img.copy()

        # index of the center pixel in the flattened (unsorted) window
        center_index = (window_size**2) // 2

        for _ in range(iterations):
            # pad the current result so each iteration works on the previous one
            img = Img(img=filtered_img, mode=self.mode).pad(pad_width=(window_size//2), mode="mirror", return_object=False)

            for k in range(self.channels):
                for i in range(self.height):
                    for j in range(self.width):
                        # cut a window
                        window = img[i:window_size+i, j:window_size+j, k]

                        # the center pixel and its neighbors come from the unsorted window
                        center_pixel = window.reshape(-1)[center_index]

                        # get the variational series of the window
                        variational_series, _ = self.get_variational_series(window)
                        EV = EV_scaler * self.local_std(variational_series) if adaptive_EV else EV

                        # still sorted, and always contains the center pixel, so never empty
                        EV_interval = variational_series[np.abs(center_pixel - variational_series) <= EV]
                        filtered_img[i, j, k] = self.local_mean(EV_interval)

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode, dtype=self.dtype) 
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img




    def rank_order_ER(self, window_size=3, ER=4):
        if ER < 0 or ER > (window_size**2 // 2):
            ER = window_size**2 // 2

        filtered_img = self.img.copy()
        img = self.pad(pad_width=window_size//2, mode="mirror", return_object=False)

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    window = img[i : window_size + i, j : window_size + j, k]
                    variational_series, indices = self.get_variational_series(window)
                    center_pixel_rank = np.where(indices == (window_size**2)//2)[0][0]

                    ranks = np.arange(variational_series.shape[0])
                    ER_interval = variational_series[np.abs(center_pixel_rank - ranks) <= ER]
                    filtered_img[i, j, k] = self.window_median(ER_interval)

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode, dtype=self.dtype)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img




    # insertion sort for building variational series; fast for arrays with small n
    @staticmethod
    def insertion_sort(A):
        indices = np.arange(A.shape[0])

        A = A.copy()
        i = 1
        while i < A.shape[0]:
            key = A[i]
            key_idx = i
            j = i - 1
            while j >= 0 and A[j] > key:
                A[j + 1] = A[j]
                indices[j + 1] = indices[j]
                j -= 1
            A[j + 1] = key
            indices[j + 1] = key_idx
            i += 1
            
        return A, indices


    # helper function to get the variational series
    @staticmethod
    def get_variational_series(window, sort=True):
        # flatten the (n x m) window
        window = window.reshape(-1)
        if sort:
            window, indices = Img.insertion_sort(window)
            return window, indices
        return window
        


    def median_filter(self, window_size=3):
        # use a copy of the original image so as to not mutate the original image
        filtered_img = self.img.copy()

        # apply mirror padding to the image
        img = self.pad(pad_width=(window_size//2), mode="mirror", return_object=False)

        # calculate the median index of the variational series
        median_index = window_size**2 // 2

        # slide the filter over the noisy image from left to right, top to bottom.
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    # find the variational series of the window
                    variational_series, _ = self.get_variational_series(img[i:window_size+i, j:window_size+j, k])
                    # get the value that is the median of the variational series
                    median = variational_series[median_index]

                    # set the pixel at the center of the window to the median value
                    filtered_img[i, j, k] = median

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode, dtype=self.dtype)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img


    # differential rank impulse detector with filter
    def drid(self, r=2, s=10, mode="median", window_size=3, kernel=None, iterations=1, ER=4):
        # make a copy of the image to avoid mutating the original image
        filtered_img = self.img.copy() 

        # get the index of the median of the variational series
        # (this is also the index of the center pixel in the flattened window)
        median_index = window_size**2 // 2

        # kernel used to replace detected impulses (unused for median)
        match mode:
            case "rank_order_er":
                W = None
            case "median":
                W = None
            case "mean":
                W = np.ones((window_size, window_size)) / window_size**2
            case "smart_mean":
                W = kernel if kernel is not None else self.gaussian_kernel(window_size, 1)
            case "linear_convolution":
                assert kernel is not None, "drid() with mode='linear_convolution' needs a kernel"
                W = kernel
            case _:
                raise ValueError(f"drid() doesn't support mode {mode}")

        for _ in range(iterations):
            # pad the current result so each iteration works on the previous one
            img = Img(img=filtered_img, mode=self.mode).pad(pad_width=(window_size//2), mode="mirror", return_object=False)

            # loop over the noisy image
            for k in range(self.channels):
                for i in range(self.height):
                    for j in range(self.width):
                        # take a (window_size x window_size) window 
                        window = img[i:window_size+i, j:window_size+j, k]

                        # get the variational series and the indices
                        variational_series, indices = self.get_variational_series(window)
                       
                        center_pixel_rank = -1
                        for h in range(indices.shape[0]):
                            if indices[h] == median_index:
                                center_pixel_rank = h
                                break
                        
                        if center_pixel_rank >= 0 and center_pixel_rank < r:
                            difference = np.abs(variational_series[center_pixel_rank] - variational_series[center_pixel_rank + 1])
                        elif center_pixel_rank >= variational_series.shape[0] - r and center_pixel_rank < variational_series.shape[0]:
                            difference = np.abs(variational_series[center_pixel_rank] - variational_series[center_pixel_rank - 1])
                        else:
                            continue
                        
                        if difference >= s:
                            if mode == "median":
                                filtered_img[i, j, k] = variational_series[median_index]
                            elif mode in ("mean", "smart_mean", "linear_convolution"):
                                filtered_img[i, j, k] = (window.reshape(1, -1) @ W.reshape(-1, 1)).item()
                            elif mode == "rank_order_er":
                                variational_series_ranks = np.arange(variational_series.shape[0])
                                ER_interval = variational_series[np.abs(center_pixel_rank - variational_series_ranks) <= ER]
                                filtered_img[i, j, k] = self.window_median(ER_interval)

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode, dtype=self.dtype)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img

         
    # display an image
    # works for different modes (RGB, HSI, YUV, Y, R, G, B, etc.)
    def show(self):
        match self.mode:
            case "L":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).show()
            case "RGB":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).show()
            case "R" | "G" | "B":
                Image.fromarray(np.round(np.clip(self.img.squeeze(), 0, 255)).astype(np.uint8)).show()
            case "HSI":
                for k in range(self.channels):
                    Image.fromarray(np.round(np.clip(self.img[:, :, k] * 255, 0, 255)).astype(np.uint8)).show()
            case "H" | "S" | "I":
                    Image.fromarray(np.round(np.clip(self.img.squeeze() * 255, 0, 255)).astype(np.uint8)).show()
            case "YUV":
                for k in range(self.channels):
                    Image.fromarray(np.round(np.clip(self.img[:, :, k] + 128, 0, 255)).astype(np.uint8)).show()
            case "Y" | "U" | "V":
                    Image.fromarray(np.round(np.clip(self.img.squeeze() + 128, 0, 255)).astype(np.uint8)).show()
            case "FFT" | "FR" | "FG" | "FB":
                magnitude = np.log1p(np.abs(np.fft.fftshift(self.img, axes=(0, 1))))
                magnitude = (magnitude - magnitude.min()) / (np.ptp(magnitude) + 1e-12) * 255
                magnitude = np.round(magnitude).astype(np.uint8).squeeze()
                Image.fromarray(magnitude).show()
            case _:
                print(f"show() doesn't support mode {self.mode}")
    

    # save an image as a .png
    # provide a path where the file should be stored
    # HSI and YUV images are saved as one grayscale file per channel: img_H.png, img_S.png, ...
    def save(self, save_path="img.png"):
        def to_uint8(a):
            return np.round(np.clip(a, 0, 255)).astype(np.uint8)

        stem, ext = os.path.splitext(save_path)
        match self.mode:
            case "RGB" | "L" | "R" | "G" | "B":
                Image.fromarray(to_uint8(self.img.squeeze())).save(save_path)
            case "HSI":
                for k in range(self.channels):
                    Image.fromarray(to_uint8(self.img[:, :, k] * 255)).save(f"{stem}_{self.mode[k]}{ext}")
            case "H" | "S" | "I":
                Image.fromarray(to_uint8(self.img.squeeze() * 255)).save(save_path)
            case "YUV":
                Image.fromarray(to_uint8(self.img[:, :, 0])).save(f"{stem}_Y{ext}")
                for k in range(1, self.channels):
                    Image.fromarray(to_uint8(self.img[:, :, k] + 128)).save(f"{stem}_{self.mode[k]}{ext}")
            case "U" | "V":
                Image.fromarray(to_uint8(self.img.squeeze() + 128)).save(save_path)
            case "FFT" | "FR" | "FG" | "FB":
                magnitude = np.log1p(np.abs(np.fft.fftshift(self.img, axes=(0, 1))))
                magnitude = (magnitude - magnitude.min()) / (np.ptp(magnitude) + 1e-12) * 255
                magnitude = np.round(magnitude).astype(np.uint8).squeeze()
                Image.fromarray(magnitude).save(save_path)
            case _:
                print(f"save() doesn't support mode {self.mode}")


    # gaussian blur is just gaussian mean
    def gaussian_blur(self, std=1, mode="frequency"):
        W = self.gaussian_kernel(std=std)
        return self.linear_convolution_with_window(W, mode=mode)

    
    @staticmethod
    def uniform_linear_motion_kernel(length=3, angle=90):
        length = length if length % 2 != 0 else length + 1
        angle = np.deg2rad(angle)
        W = np.zeros((length, length))
        c = length // 2
        for i in range(length):
            for j in range(length):
                x, y = c - i, c - j
                if np.sqrt(x**2 + y**2) <= (length / 2) and np.abs(x * np.cos(angle) - y * np.sin(angle)) <= 0.5:
                    W[i, j] = 1
        return W / W.sum()


    def uniform_linear_motion_blur(self, length=3, angle=90, mode="frequency"):
        W = self.uniform_linear_motion_kernel(length=length, angle=angle)
        return self.linear_convolution_with_window(W, mode=mode)

    
    @staticmethod
    def uniform_optical_defocus_kernel(radius=3):
        W = np.zeros((radius, radius))
        center = radius // 2
        for i in range(radius):
            for j in range(radius):
                x, y = center - i, center - j
                if np.abs(x) < (radius / 2) and np.abs(y) < (radius / 2):
                    W[i, j] = 1
        return W / (W**2).sum()

    def uniform_optical_defocus_blur(self, radius=3, mode="frequency"):
        W = self.uniform_optical_defocus_kernel(radius=radius)
        return self.linear_convolution_with_window(W, mode=mode)


    # function to apply blur
    # takes optional parameters for each of the modes
    def apply_blur(self, window_size=3, std=1, length=3, angle=90, radius=3, blur="gaussian", mode="frequency"):
        match blur:
            case "gaussian":
                return self.gaussian_blur(std=std, mode=mode)
            case "motion":
                return self.uniform_linear_motion_blur(length=length, angle=angle, mode=mode)
            case "defocus":
                return self.uniform_optical_defocus_blur(radius=radius, mode=mode)
    

    def wiener(self, sigma=1, alpha=1e-3, length=3, angle=90, radius=3, blur="gaussian"):
        assert blur in ("gaussian", "motion", "defocus"), "wiener() expects blur in ('gaussian', 'motion', 'defocus')"
        match blur:
            case "gaussian":
                W = self.gaussian_kernel(std=sigma)
            case "motion":
                W = self.uniform_linear_motion_kernel(length=length, angle=angle)
            case "defocus":
                W = self.uniform_optical_defocus_kernel(radius=radius)

        filtered_img = np.zeros(self.img.shape, dtype=float)
        rank_order_img = self.rank_order_EV(EV_scaler=2.5).img
        var = self.variance()

        for k in range(self.channels):
            H = self.spatial_to_frequency(W, pad_height=self.height, pad_width=self.width)
            H_conj = np.conj(H)
            G = np.fft.fft2(self.img[:, :, k].squeeze())
            
            K = Img(img=self.img[:, :, k].squeeze() - rank_order_img[:, :, k].squeeze(), mode="L").variance() / var[k].squeeze()
            filtered_img[:, :, k] = np.fft.ifft2((H_conj / (np.abs(H**2) + alpha * K)) * G).real

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode, dtype=self.dtype)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img


    # laplace1 edge detection
    # upward/downward, can add mean if desired
    # works in spatial and frequency, frequency is faster so its default
    def laplacian1(self, direction="upward", add_mean=False, mode="frequency"):
        if direction == "upward":
            W = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]])
        else:
            # downward
            W = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]])
        
        enhanced_img = self.linear_convolution_with_window(W, mode=mode, clip=not add_mean)

        if add_mean:
            enhanced_img.img = np.clip(np.round(enhanced_img.img + self.mean()), 0, 255)
        return enhanced_img


    # laplace1 edge detection
    # upward/downward, can add mean if desired
    # works in spatial and frequency, frequency is faster so its default
    def laplacian2(self, direction="upward", add_mean=False, mode="frequency"):
        if direction == "upward":
            W = np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]])
        else:
            # downward
            W = np.array([[1, 1, 1], [1, -8, 1], [1, 1, 1]])

        enhanced_img = self.linear_convolution_with_window(W, mode=mode, clip=not add_mean)
        if add_mean:
            enhanced_img.img = np.clip(np.round(enhanced_img.img + self.mean()), 0, 255)
        return enhanced_img


    # this does edge detection in different directions
    # uses the kernels taken from the lecture slides
    # can add mean if desired
    # works in spatial and frequency, frequency is faster so its default
    def directional_laplacian(self, direction="right_diagonal", add_mean=False, mode="frequency"):
        assert direction in ("right_diagonal", "horizontal", "vertical", "left_diagonal"), f"laplacian_lines() expects a direction in (right_diagonal, horizontal, vertical, left_diagonal), {direction} was given"
        match direction:
            case "right_diagonal":
                W = np.array([[2, -1, -1], [-1, 2, -1], [-1, -1, 2]])
            case "horizontal":
                W = np.array([[-1, -1, -1], [2, 2, 2], [-1, -1, -1]])
            case "vertical":
                W = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
            case "left_diagonal":
                W = np.array([[-1, -1, 2], [-1, 2, -1], [2, -1, -1]])
        enhanced_img = self.linear_convolution_with_window(W, mode=mode, clip=not add_mean)
        if add_mean:
            enhanced_img.img = np.clip(np.round(enhanced_img.img + self.mean()), 0, 255)
        return enhanced_img


    # sobel users the kernels from the lecture slides, computers linear convolution with the kernel
    # can add mean if desired
    # works in spatial and frequency, frequency is faster so its default
    def sobel(self, direction="horizontal", add_mean=False, mode="frequency"):
        assert direction in ("horizontal", "vertical"), f"sobel() expects a direction in (horizontal, vertical), {direction} was given"
        match direction:
            case "horizontal":
                W = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
            case "vertical":
                W = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
        enhanced_img = self.linear_convolution_with_window(W, mode=mode, clip=not add_mean)
        if add_mean:
            enhanced_img.img = np.clip(np.round(enhanced_img.img + self.mean()), 0, 255)
        return enhanced_img
 
    # prewitt uses the kernels from the lecture slides, computes linear convolution with the kernel
    # can add mean if desired
    # works in spatial and frequency, frequency is faster so its default
    def prewitt(self, direction="horizontal", add_mean=False, mode="frequency"):
        assert direction in ("horizontal", "vertical"), f"prewitt() expects a direction in (horizontal, vertical), {direction} was given"
        match direction:
            case "horizontal":
                W = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]])
            case "vertical":
                W = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]])
        enhanced_img = self.linear_convolution_with_window(W, mode=mode, clip=not add_mean)
        if add_mean:
            enhanced_img.img = np.clip(np.round(enhanced_img.img + self.mean()), 0, 255)
        return enhanced_img


    # helper function to get the mean of a window
    @staticmethod
    def local_mean(A):
        sum = 0
        for i in range(A.shape[0]):
            sum += A[i]
        return sum / A.shape[0]

    
    # helper function to get the variance of a window
    # can pass mean in if its already computed
    @staticmethod
    def local_variance(A, mean=None):
        if mean is None:
            mean = Img.local_mean(A)
        var = 0 
        for i in range(A.shape[0]):
            var += (A[i] - mean)**2
        return var / A.shape[0] 
   

    # helper function to get the standard deviation of a window
    # can pass var in if its already computed
    @staticmethod 
    def local_std(A, var=None):
        if var is None:
            return Img.local_variance(A)**0.5
        return var**0.5


    # helper function to get the median of a window
    def window_median(self, window):
        variational_series, _ = self.insertion_sort(np.asarray(window).reshape(-1))
        return variational_series[variational_series.shape[0] // 2]


    # takes a kernel, zero pads it, and computes the FFT
    @staticmethod
    def spatial_to_frequency(W=None, pad_height=512, pad_width=512):
        w_size = W.shape[0]
        h = np.zeros((pad_height, pad_width))
        h[:w_size, :w_size] = W
        
        for _ in range(w_size//2):
            h = np.append(h, [h[0]], axis=0)
            h = np.delete(h, 0, axis=0)
            h = np.append(h, h[:, 0].reshape(-1, 1), axis=1)
            h = np.delete(h, 0, axis=1)

        H = np.fft.fft2(h)
        return H


    # this function applies unsharp masking and takes as arguments the image, the coefficient, k, and the size of the local window
    def unsharp_mask(self, k=1.0, mode="frequency"):
        # linear convolution with this window (taken from the lecture slides)
        W = np.array([
            [-k/9, -k/9, -k/9],
            [-k/9, (k+1) - (k/9), -k/9],
            [-k/9, -k/9, -k/9]
            ])
        
        sharpened_img = self.linear_convolution_with_window(W, mode=mode)
        return sharpened_img


#    def global_frequency_correction(img, window_width=3, window_height=3, k1=0.5, k2=1, k3=0.5, mode="arithmetic mean"):
#        enhanced_img = img.astype(np.float64)
#        img = img.astype(np.float64)
#        img = pad(img, pad_width=window_width//2, mode="mirror")
#
#        for k in range(self.channels):
#            for i in range(self.height):
#                for j in range(self.width):
#                    window = img[i:window_width+i, j:window_height+j, k]
#                    match mode:
#                        case "median":
#                            g = (k1 * img[i, j, k]) + (k2 * (img[i, j] - self.window_median(window))) + (k3 * self.window_median(window))
#                        case "arithmetic mean":
#                            g = (k1 * img[i, j, k]) + (k2 * (img[i, j, k] - self.window_mean(window))) + (k3 * self.window_mean(window))
#                    enhanced_img[i, j, k] = g
#
#        return np.clip(np.round(enhanced_img), 0, 255).astype(np.uint8)


    # takes a new min and new max, and the max an intensity can be (for uint8, 256 is max)
#    def equalize_histogram(self, new_min=0, new_max=255, max_val=256):
#        # H/S/I channels live in [0, 1]; everything else in [0, 255]
#        scale = 255 if self.mode in ("H", "S", "I") else 1
#        indices = np.clip(np.round(self.img * scale), 0, max_val - 1).astype(int)
#
#        # get the a histogram
#        histogram = Img(img=indices, mode=self.mode).histogram(show=False)[0]
#
#        # perform histogram equalization according to the algorithm, by building a mapping from original pixel values to new pixel values
#        S = np.zeros(max_val, dtype=float)  
#        d = (new_max - new_min) / self.size
#
#        S[0], S[-1] = new_min + histogram[0] * d, new_max
#        
#        for i in range(1, max_val-1):
#            for j in range(i+1):
#                S[i] += histogram[j]
#            S[i] = S[i] * d + new_min
#
#        S = np.clip(np.round(S), 0, max_val-1)
#        equalized_img = S[indices] / scale
#        equalized_img = Img(img=equalized_img, mode=self.mode)
#        equalized_img.uv = None if self.uv is None else self.uv.copy()
#        # return the histogram equalized image as an object of Img
#        return equalized_img


    # takes an image and splits the 3d array into 3 seperate arrays and returns them as objects of Img
    def split_channels(self):
        assert self.channels > 1, "Cannot split a single channel"
        match self.mode:
            case "RGB":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="R", dtype=self.dtype)
                c2 = Img(img=self.img[:, :, 1].copy(), mode="G", dtype=self.dtype)
                c3 = Img(img=self.img[:, :, 2].copy(), mode="B", dtype=self.dtype)
            case "YUV":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="Y", dtype=self.dtype)
                c2 = Img(img=self.img[:, :, 1].copy(), mode="U", dtype=self.dtype)
                c3 = Img(img=self.img[:, :, 2].copy(), mode="V", dtype=self.dtype)
            case "HSI":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="H", dtype=self.dtype)
                c2 = Img(img=self.img[:, :, 1].copy(), mode="S", dtype=self.dtype)
                c3 = Img(img=self.img[:, :, 2].copy(), mode="I", dtype=self.dtype)
            case "FFT":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="FR", dtype=self.dtype)
                c2 = Img(img=self.img[:, :, 1].copy(), mode="FG", dtype=self.dtype)
                c3 = Img(img=self.img[:, :, 2].copy(), mode="FB", dtype=self.dtype)
        return c1, c2, c3


    # takes 3 objects of Img and stacks their arrays; returns an Img object of the stacked array
    @staticmethod
    def combine_channels(c1: "Img", c2: "Img", c3: "Img"):
        if c1.dtype == c2.dtype and c2.dtype == c3.dtype:
            dtype = c1.dtype
        else:
            dtype = np.float64
        img = np.stack((c1.img, c2.img, c3.img), axis=2)
        mode = f"{c1.mode}{c2.mode}{c3.mode}"
        if mode == "FRFGFB":
            mode = "FFT"
        return Img(img=img, mode=mode, dtype=dtype)


    def spatial2fft(self):
        img_fft = np.fft.fft2(self.img, axes=(0, 1))
        return Img(img=img_fft, mode="FFT", dtype=np.complex64)


    def fft2spatial(self):
        spatial_img = np.fft.ifft2(self.img, axes=(0, 1)).real
        return Img(img=spatial_img, mode="N/A", dtype=np.float64)

    
    def ideal_filter(self, D_0=50, mode="low"):
        img_fft = np.fft.fft2(self.img, axes=(0, 1))
        img_fft_shifted = np.fft.fftshift(img_fft, axes=(0, 1))
        filtered_img = self.img.copy()

        u, v = np.ogrid[:self.height, :self.width]
        D = (np.sqrt((u - self.height//2)**2 + (v - self.width//2)**2))
        mask = (D <= D_0)

        filtered_img = np.fft.ifft2(np.fft.ifftshift(img_fft_shifted * mask[:, :, None], axes=(0, 1)), axes=(0, 1)).real 
        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img
    

#    def rotate(self, angle=90, mode="clockwise"):
#        assert mode in ("clockwise, counterclockwise"), f"rotate() expected either clockwise or counterclockwise for mode, got {mode}"
#        assert angle % 90 == 0, "rotate() can only rotate in multiples of 90 degrees"
#
#        return Img(img=rotated_img, mode=self.mode, dtype=self.dtype)


    def flip(self, axis="x"):
        assert axis in ("x", "y"), f"flip() expected axis in (x, y), got {axis}"
        if axis == "x":
            flipped_img = Img(img=self.img[::-1, :, :], mode=self.mode, dtype=self.dtype)
        else:
            flipped_img = Img(img=self.img[:, ::-1, :], mode=self.mode, dtype=self.dtype)

        return flipped_img
