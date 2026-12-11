# Image Processing GUI Application in Python

## Overview
This software provides the following features in general:
- graphical user interface for viewing and processing images
- processing of luminosity channel and individual RGB channels 
- frequency domain and spatial domain processing
- removal of noise and blur
- artificial corruption with noise and blur
- edge detection
- sharpening
- padding
- addition, subtraction, multiplication, division of two images with each other
- color channel transformations
- Fourier transform and inverse Fourier transform
- rotate and flip an image


## Features:
### GUI
The gui allows a user to easily import an image.
When a user imports an image, the image appears on the screen in a draggable tile.
The user can close the image by clicking the red 'X' button on the tile.

The gui contains a toolbar with several options on the top of the screen.
The options are as follows, from left to right on the toolbar:
- File
    - Import
    - Save
    - Exit
- Statistics
    - Show Stats
    - Show Histogram
    - Compare Two Images 
    - Show BSNR
    - Show ISNR
    - Show Magnitude Spectrum (2D)
    - Show Magnitude Spectrum (3D)
- Filters
    - Linear Convolution w/ Window
    - Mean Filter
    - Smart Mean (Gaussian Filter)
    - Median Filter
    - Differential Rank Impulse Detector (DRID)
    - Rank Order (EV)
    - Rank Order (ER)
    - Wiener
    - Ideal Mask
- Split/Combine
    - Split
    - Combine
- Transformations
    - RGB to L
    - L to RGB
    - RGB to YUV
    - YUV to RGB
    - RGB to HSI
    - HSI to RGB
    - Spatial to FFT
    - FFT to Spatial
- Pad
    - Zeros
    - Mirror
    - Apodization (not yet implemented)
- Sharpen
    - Unsharp Mask
- Edge Detection
    - Laplace 1
    - Laplace 2
    - Directional Laplace
    - Sobel
    - Prewitt
- Apply Noise
    - Additive
        - Gaussian
        - Periodic
    - Impulse
        - Salt and Pepper
        - Bipolar
        - Random
    - Multiplicative
        - Speckle
- Apply Blur
    - Gaussian
    - Motion
    - Defocus
- Generation
    - Apply Noise
        - Additive
            - Gaussian
            - Periodic
        - Impulse
            - Salt and Pepper
            - Bipolar
            - Random
        - Multiplicative
            - Speckle
- Operations
    - Add Two Images
    - Subtract Two Images
    - Multiply Two Images
    - Divide Two Images
- Orientation
    - Rotate 90° Clockwise
    - Rotate 90° Counterclockwise
    - Horizontal Flip
    - Vertical Flip
- Windows
    - Clear All
