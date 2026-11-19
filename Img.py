import numpy as np
import random
import math
from PIL import Image
import matplotlib.pyplot as plt


class Img:
    def __init__(self, img_path=None, img=None, mode=None):
        assert img_path is not None or img is not None, "Img needs path to image file, img_path, or image array, img, none given."
        if img_path is not None and img is None:
            img = np.array(Image.open(img_path)).astype(np.float64)
         
        self.img = img.reshape(img.shape[0], img.shape[1], -1)
        self.height = self.img.shape[0]
        self.width = self.img.shape[1]
        self.size = self.height * self.width
        self.channels = self.img.shape[2]
        self.mode = mode
        self.uv = None


    def min(self):
        smallest_pixel = np.full(self.channels, float('inf'))

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    smallest_pixel[k] = min(smallest_pixel[k], self.img[i, j, k])
        return smallest_pixel

    def max(self):
        greatest_pixel = np.full(self.channels, float('-inf'))

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    greatest_pixel[k] = max(greatest_pixel[k], self.img[i, j, k])
        return greatest_pixel

    def mean(self):
        sum = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    sum[k] += self.img[i, j, k]
        return sum / self.size


    def variance(self, mean=None):
        if mean is None:
            mean = self.mean()
        var = np.zeros(self.channels)
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    var[k] += (self.img[i, j, k] - mean[k])**2
        return var / self.size

    def std(self, var=None):
        if var is None:
            return self.variance()**0.5
        return var**0.5

    def SNR(self, mean=None, std=None):
        if mean is None and std is None:
            return self.mean() / self.std()
        if mean is not None and std is not None:
            return mean / std
        if mean is not None and std is None:
            return mean / self.std()
        if mean is None and std is not None:
            return self.mean() / std
    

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


    def compare(self, comparison_img: "Img", stats=["MSE", "RMSE", "PSNR"]):
        assert self.height == comparison_img.height, "MSE() expected both images to have identical dimensions"
        assert self.width == comparison_img.width, "MSE() expected both images to have identical dimensions"
        assert self.channels == comparison_img.channels, "MSE() expected both images to have identical dimensions"

        mse = self.MSE(comparison_img)
        rmse = mse**0.5
        psnr = 20 * np.log10(255 / rmse)
        
        if "MSE" in stats:
            print(f"MSE:  {mse}")
        if "RMSE" in stats:
            print(f"RMSE: {rmse}")
        if "PSNR" in stats:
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
    

    def stats(self):
        minimum = self.min()
        maximum = self.max()
        mean = self.mean()
        var = self.variance(mean=mean)
        std = self.std(var=var)
        snr = self.SNR(mean=mean, std=std)
        
        print(f"height:             {self.height}") 
        print(f"width:              {self.width}")
        print(f"channels:           {self.channels}")
        print(f"min-intensity:      {minimum[-1]:.4f}")
        print(f"max-intensity:      {maximum[-1]:.4f}")
        print(f"mean:               {mean[-1]:.4f}")
        print(f"variance:           {var[-1]:.4f}")
        print(f"standard-deviation: {std[-1]:.4f}")
        print(f"signal-noise ratio: {snr[-1]:.4f}")


    def rgb2yuv(self):
        assert self.channels == 3, "rgb2yuv() expected 3 channels"
        
        yuv_img = Img(img=self.img.copy(), mode="YUV")
        yuv = np.array([
            [0.299,     0.587,    0.114],
            [-0.14713, -0.28886,  0.436],
            [0.615,    -0.51499, -0.10001]
            ])

        for i in range(self.height):
            for j in range(self.width):
                yuv_img.img[i, j] = yuv @ yuv_img.img[i, j]

        return yuv_img 


    def yuv2rgb(self):
        assert self.channels == 3, "yuv2rgb() expected 3 channels"
        
        rgb_img = Img(img=self.img.copy(), mode="RGB")
        inv_yuv = np.array([
            [1,  0,        1.13983],
            [1, -0.39465, -0.5806],
            [1,  2.03211,  0]
            ])

        for i in range(self.height):
            for j in range(self.width):
                rgb_img.img[i, j] = inv_yuv @ rgb_img.img[i, j]

        return rgb_img


    def rgb2luma(self):
        assert self.channels == 3, "rgb2yuv() expected 3 channels"
        luma_img = self.rgb2yuv()
        luma_img.uv = luma_img.img[:, :, 1:3]
        luma_img.img = luma_img.img[:, :, 0:1]
        luma_img.mode = "L"
        luma_img.channels = 1
        
        return luma_img


    def luma2rgb(self):
        assert self.channels == 1, "luma2rgb() expected 1 channel"
        assert self.uv is not None, "luma2rgb() expected self.uv from rgb2luma()"

        rgb_img = Img(img=np.concatenate([self.img, self.uv], axis=-1), mode="RGB")
        rgb_img.channels = 3
        rgb_img = rgb_img.yuv2rgb()

        return rgb_img

    
    def rgb2hsi(self):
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
                    theta = np.degrees(np.arccos(np.clip(a / b, -1, 1)))
                    H[i, j] = theta if B <= G else 360 - theta

                total = R + G + B
                S[i, j] = 0 if total < 1e-10 else 1 - (3 / (total)) * (min(R, G, B))
                I[i, j] = (total) / 3

        H = H / 360 
        hsi_img = Img(img=np.stack([H, S, I], axis=-1), mode="HSI")
        hsi_img.channels = 3

        return hsi_img


    def hsi2rgb(self):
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

        rgb_img = Img(img=np.stack([R, G, B], axis=-1) * 255, mode="RGB")
        rgb_img.channels = 3
        return rgb_img


    # noise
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

        return noise[:, :self.width]


    def salt_and_pepper_impulse_noise(self, p=0.01):
        affected_pixels = int(np.round(p * (self.size)))

        noisy_img = self.img.copy()
        for k in range(self.channels):
            for i in range(affected_pixels):
                x, y = random.randint(0, self.height - 1), random.randint(0, self.width - 1)
                pixel_value = random.randint(0, 1)
                if pixel_value == 0:
                    noisy_img[x, y, k] = 0
                else:
                    noisy_img[x, y, k] = 255
        return noisy_img                        


    def bipolar_impulse_noise(self, p=0.01, n1=0, n2=255):
        affected_pixels = int(np.round(p * self.size))
        
        noisy_img = self.img.copy()
        for k in range(self.channels):
            for i in range(affected_pixels):
                x, y = random.randint(0, self.height - 1), random.randint(0, self.width - 1)
                pixel_value = random.randint(0, 1)
                if pixel_value == 0:
                    noisy_img[x, y, k] = n1
                else:
                    noisy_img[x, y, k] = n2
        return noisy_img


    def random_impulse_noise(self, p=0.01, n_min=0, n_max=255):
        affected_pixels = int(np.round(p * self.size))

        noisy_img = self.img.copy()
        for k in range(self.channels):
            for i in range(affected_pixels):
                x, y = random.randint(0, self.height - 1), random.randint(0, self.width - 1)
                pixel_value = random.randint(n_min, n_max)
                noisy_img[x, y, k] = pixel_value 
        return noisy_img
    

    def apply_noise(self, mean=None, std_factor=0.2, p=0.1, n1=0, n2=255, n_min=0, n_max=255, noise="gaussian"):
        match noise:
            case "gaussian":
                if mean is None:
                    mean = self.mean()
                    
                match self.mode:
                    case "RGB":
                        sigma = self.rgb2luma().std()[0]
                    case "L" | "R" | "G" | "B" | "Y" | "U" | "V" | "H" | "S" | "I":
                        sigma = self.std()[0]
                sigma *= std_factor

                noisy_img = self.img.copy()
                for k in range(self.channels):
                    noise_model = self.gaussian_noise(mean=mean[k], std=sigma)
                    noisy_img[:, :, k] = np.clip(np.round(noisy_img[:, :, k] + noise_model - mean[k]), 0, 255)
                noisy_img = Img(img=noisy_img, mode=self.mode)
                noisy_img.uv = None if self.uv is None else self.uv.copy()
                return noisy_img

            case "salt and pepper":
                noisy_img = self.salt_and_pepper_impulse_noise(p=p)
                noisy_img = Img(img=noisy_img, mode=self.mode)
                noisy_img.uv = None if self.uv is None else self.uv.copy()
                return noisy_img

            case "bipolar":
                noisy_img = self.bipolar_impulse_noise(p=p, n1=n1, n2=n2)
                noisy_img = Img(img=noisy_img, mode=self.mode)
                noisy_img.uv = None if self.uv is None else self.uv.copy()
                return noisy_img

            case "random":
                noisy_img = self.random_impulse_noise(p=p, n_min=n_min, n_max=n_max)
                noisy_img = Img(img=noisy_img, mode=self.mode)
                noisy_img.uv = None if self.uv is None else self.uv.copy()
                return noisy_img

    
    # padding
    def pad(self, pad_width=1, mode="mirror", return_class=True):  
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

        if return_class:
            padded_img = Img(img=padded_img, mode=self.mode)
            padded_img.uv = None if self.uv is None else self.uv.copy()
            return padded_img

        return padded_img


    # filters
    def linear_convolution_with_window(self, W, mode="spatial"):
        window_size = W.shape[0]
        filtered_img = self.img.copy()
        match mode:
            case "spatial":
                img = self.pad(pad_width=(window_size//2), mode="mirror", return_class=False)
                for k in range(self.channels):
                    for i in range(self.height):
                        for j in range(self.width):
                            window = img[i:window_size+i, j:window_size+j, k]
                            filtered_img[i, j, k] = (window.reshape(1, -1) @ W.reshape(-1, 1)).item()
            case "frequency":
                H = self.spatial_to_frequency(W=W, pad_height=self.height, pad_width=self.width)
                G = np.fft.fft2(self.img, axes=(0, 1))
                filtered_img = np.fft.ifft2(G * H[:, :, None], axes=(0, 1)).real

        filtered_img = Img(img=filtered_img, mode=self.mode)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img 
    

    def mean_filter(self, window_size, mode="spatial"):
        W = np.ones((window_size, window_size))
        W = W / W.sum()
        return self.linear_convolution_with_window(W=W, mode=mode)


    def gaussian_mean(self, window_size=3, std=1, mode="spatial"):
        window_size = min(window_size, 2 * math.ceil(3 * std) + 1)
        assert window_size % 2 != 0, "smart_mean() expected an odd window size (window_size)"

        W = np.zeros((window_size, window_size))
        for i in range(window_size):
            for j in range(window_size):
                x, y = i - window_size//2, j - window_size//2
                #W[i, j] = 1 / ((2 * math.pi * std**2)) * math.exp(-(x**2 + y**2) / (2 * std**2))
                W[i, j] =  math.exp(-(x**2 + y**2) / (2 * std**2))
        W = W / W.sum()
        
        return self.linear_convolution_with_window(W, mode=mode)
                    

    def rank_order_EV(self, window_size=3, EV=25, EV_scaler=1, adaptive_EV=True):
        filtered_img = self.img.copy()
        img = self.pad(pad_width=(window_size//2), mode="mirror", return_class=False)

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    EV_interval = []

                    window = img[i:window_size+i, j:window_size+j, k]
                    if adaptive_EV:
                        EV = EV_scaler * self.local_std(window.reshape(-1))

                    center_pixel = window.reshape(-1)[(window_size**2)//2]
                    variational_series = self.get_variational_series(window)
                    
                    for element in variational_series:
                        if np.abs(center_pixel - element) <= EV:
                            EV_interval.append(element)
                    filtered_img[i, j, k] = self.local_mean(np.array(EV_interval))
        filtered_img = Img(img=filtered_img, mode=self.mode) 
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img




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


    @staticmethod
    def get_variational_series(window):
        # flatten the (n x m) window
        return window.reshape(-1)


    def median_filter(self, window_size=3):
        # use a copy of the original image so as to not mutate the original image
        filtered_img = self.img.copy()

        # apply mirror padding to the image
        img = self.pad(pad_width=(window_size//2), mode="mirror", return_class=False)

        # calculate the median index of the variational series
        median_index = window_size**2 // 2

        # slide the filter over the noisy image from left to right, top to bottom.
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    # find the variational series of the window
                    variational_series, _ = self.insertion_sort(self.get_variational_series(img[i:window_size+i, j:window_size+j, k]))
                    # get the value that is the median of the variational series
                    median = variational_series[median_index]

                    # set the pixel at the center of the window to the median value
                    filtered_img[i, j, k] = median

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img


    def drid(self, r=2, s=10, filter_method="median", window_size=3, kernel=None):
        # make a copy of the image to avoid mutating the original image
        filtered_img = self.img.copy() 

        # apply mirror padding to the noisy image
        img = self.pad(pad_width=(window_size//2), mode="mirror", return_class=False)

        # get the index of the median of the variational series
        median_index = window_size**2 // 2

        # loop over the noisy image
        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    # take a (window_size x window_size) window 
                    window = img[i:window_size+i, j:window_size+j, k]

                    # get the variational series and the indices
                    variational_series, indices = self.insertion_sort(self.get_variational_series(window))
                   
                    center_pixel_rank = -1
                    for h in range(indices.shape[0]):
                        if indices[h] == median_index:
                            center_pixel_rank = h
                            break

                    median_pixel_rank = variational_series[median_index]
                    
                    if center_pixel_rank >= 0 and center_pixel_rank < r:
                        difference = np.abs(variational_series[center_pixel_rank] - variational_series[center_pixel_rank + 1])
                    elif center_pixel_rank >= variational_series.shape[0] - r and center_pixel_rank < variational_series.shape[0]:
                        difference = np.abs(variational_series[center_pixel_rank] - variational_series[center_pixel_rank - 1])
                    else:
                        continue
                    
                    if difference >= s:
                        match filter_method:
                            case "median":
                                filtered_img[i, j, k] = variational_series[median_index]
                            case "linear_convolution":
                                filtered_img[i, j, k] = (window.reshape(1, -1) @ W.reshape(-1, 1)).item()
                            case "mean":
                                W = np.ones((window_size, window_size)) * window_size**-2
                                filtered_img[i, j, k] = (window.reshape(1, -1) @ W).item()
                            case "smart_mean":
                                filtered_img[i, j, k] = (window.reshape(1, -1) @ W.reshape(-1, 1)).item()

        filtered_img = Img(img=np.clip(np.round(filtered_img), 0, 255), mode=self.mode)
        filtered_img.uv = None if self.uv is None else self.uv.copy()
        return filtered_img

         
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
            case _:
                print("show() doesn't support mode {self.mode}")
    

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
                    Image.fromarray(np.round(np.clip(self.img[:, :, k] + 128, 0, 255)).astype(np.uint8)).save(save_path)
            case _:
                print("save() doesn't support mode {self.mode}")


    def gaussian_blur(self, window_size=3, std=1):
        return self.gaussian_mean(window_size=window_size, std=std)

    def apply_blur(self, window_size, std=1, mode="gaussian"):
        match mode:
            case "gaussian":
                return self.gaussian_mean(window_size=window_size, std=std)

    
    def laplacian1(self, direction="upward", add_mean=False, mode="spatial"):
        if direction == "upward":
            W = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]])
        else:
            # downward
            W = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]])
        
        enhanced_img = self.linear_convolution_with_window(W, mode=mode)

        if add_mean:
            enhanced_img.img += self.mean()
        return enhanced_img



    def laplacian2(self, direction="upward", add_mean=False, mode="spatial"):
        if direction == "upward":
            W = np.array([[-1, -1, -1], [-1, 8, -1], [-1, -1, -1]])
        else:
            # downward
            W = np.array([[1, 1, 1], [1, -8, 1], [1, 1, 1]])

        enhanced_img = self.linear_convolution_with_window(W, mode=mode)
        if add_mean:
            enhanced_img.img += self.mean()
        return enhanced_img


    def laplacian_lines(self, direction="right diagonal", add_mean=False, mode="spatial"):
        assert direction in ("right diagonal", "horizontal", "vertical", "left diagonal"), f"laplacian_lines() expects a direction in (right diagonal, horizontal, vertical, left diagonal), {direction} was given"
        match direction:
            case "right diagonal":
                W = np.array([[2, -1, -1], [-1, 2, -1], [-1, -1, 2]])
            case "horizontal":
                W = np.array([[-1, -1, -1], [2, 2, 2], [-1, -1, -1]])
            case "vertical":
                W = np.array([[-1, 2, -1], [-1, 2, -1], [-1, 2, -1]])
            case "left diagonal":
                W = np.array([[-1, -1, 2], [-1, 2, -1], [2, -1, -1]])
        enhanced_img = self.linear_convolution_with_window(W, mode=mode)
        if add_mean:
            enhanced_img.img += self.mean()
        return enhanced_img


    def sobel(self, direction="horizontal", add_mean=False, mode="spatial"):
        assert direction in ("horizontal", "vertical"), f"sobel() expects a direction in (horizontal, vertical), {direction} was given"
        match direction:
            case "horizontal":
                W = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
            case "vertical":
                W = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
        enhanced_img = self.linear_convolution_with_window(W, mode=mode)
        if add_mean:
            enhanced_img.img += self.mean()
        return enhanced_img
 
    def prewitt(self, direction="horizontal", add_mean=False, mode="spatial"):
        assert direction in ("horizontal", "vertical"), f"prewitt() expects a direction in (horizontal, vertical), {direction} was given"
        match direction:
            case "horizontal":
                W = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]])
            case "vertical":
                W = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]])
        enhanced_img = self.linear_convolution_with_window(W, mode=mode)
        if add_mean:
            enhanced_img.img += self.mean()
        return enhanced_img


    @staticmethod
    def local_mean(A):
        sum = 0
        for i in range(A.shape[0]):
            sum += A[i]
        return sum / A.shape[0]


    @staticmethod
    def local_variance(A, mean=None):
        if mean is None:
            mean = Img.local_mean(A)
        var = 0 
        for i in range(A.shape[0]):
            var += (A[i] - mean)**2
        return var / A.shape[0] 
   

    @staticmethod 
    def local_std(A, var=None):
        if var is None:
            return Img.local_variance(A)**0.5
        return var**0.5


    def window_median(self, window):
        variational_series, _ = self.insertion_sort(window.reshape(-1))
        return variational_series[window.shape[0] * window.shape[1] // 2]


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
    def unsharp_mask(self, k=1.0, mode="spatial"):
        W = np.array([
            [-k/9, -k/9, -k/9],
            [-k/9, (k+1) - (k/9), -k/9],
            [-k/9, -k/9, -k/9]
            ])
        
        sharpened_img = self.linear_convolution_with_window(W, mode=mode)
        #sharpened_img.uv = None if self.uv is None else self.uv.copy()
        return sharpened_img


    def global_frequency_correction(img, window_width=3, window_height=3, k1=0.5, k2=1, k3=0.5, mode="arithmetic mean"):
        enhanced_img = img.astype(np.float64)
        img = img.astype(np.float64)
        img = pad(img, pad_width=window_width//2, mode="mirror")

        for k in range(self.channels):
            for i in range(self.height):
                for j in range(self.width):
                    window = img[i:window_width+i, j:window_height+j, k]
                    match mode:
                        case "median":
                            g = (k1 * img[i, j, k]) + (k2 * (img[i, j] - self.window_median(window))) + (k3 * self.window_median(window))
                        case "arithmetic mean":
                            g = (k1 * img[i, j, k]) + (k2 * (img[i, j, k] - self.window_mean(window))) + (k3 * self.window_mean(window))
                    enhanced_img[i, j, k] = g

        return np.clip(np.round(enhanced_img), 0, 255).astype(np.uint8)


    def split_channels(self):
        assert self.channels > 1, "Cannot split a single channel"
        match self.mode:
            case "RGB":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="R")
                c2 = Img(img=self.img[:, :, 1].copy(), mode="G")
                c3 = Img(img=self.img[:, :, 2].copy(), mode="B")
            case "YUV":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="Y")
                c2 = Img(img=self.img[:, :, 1].copy(), mode="U")
                c3 = Img(img=self.img[:, :, 2].copy(), mode="V")
            case "HSI":
                c1 = Img(img=self.img[:, :, 0].copy(), mode="H")
                c2 = Img(img=self.img[:, :, 1].copy(), mode="S")
                c3 = Img(img=self.img[:, :, 2].copy(), mode="I")
        return c1, c2, c3


    def combine_channels(c1: "Img", c2: "Img", c3: "Img"):
        img = np.stack((c1.img, c2.img, c3.img), axis=2)
        return Img(img=img, mode=f"{c1.mode}{c2.mode}{c3.mode}")

