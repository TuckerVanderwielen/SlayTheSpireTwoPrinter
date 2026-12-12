
"""
slay_printer.py - hotkey-driven mouse macros that prints images in Slay the Spire 2 (Windows).

Setup:
    pip install pydirectinput pynput
    pip install Pillow

Run:
    python slay_printer.py
    (If the game ignores the input, run your terminal as Administrator.)

Hotkeys (they work while the game is the focused window):
    F7  - print the image specified in IMAGE_PATH
    F9  - Stop the printing process
    F10 - Quit the script

Emergency stop: slam your mouse into the top-left corner of the screen.
"""
from PIL import Image
import threading
import time
import numpy as np
from tkinter import Tk, filedialog
import os
import pydirectinput
from pynput import keyboard

# $$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$
# $$$$$$$$$$$$$$$$$$  S E T T I N G S  $$$$$$$$$$$$$$$$$$
# $$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$
DRAWN_WIDTH = 60
HORIZONTAL_STRETCH = 4
VERTICAL_STRETCH = 3
COLOR_THRESHOLD = 128
DELAY_TO_START = 6  # seconds to wait before starting the drawing
SMALL_DELAY = 0.028  # seconds to wait between each mouse movement
IMAGE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slay_printer_images")

# $$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$
# $$$$$$$$$$$$$$$$$$  H O T   K E Y S  $$$$$$$$$$$$$$$$$$
# $$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$

DRAW_BW_KEY = keyboard.Key.f7
DRAW_BWG_KEY = keyboard.Key.f8
STOP_KEY = keyboard.Key.f9
QUIT_KEY = keyboard.Key.f10

stop_drawing = threading.Event()
is_drawing = threading.Event()

pydirectinput.PAUSE = 0        # no built-in delay after each action


# $$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$
# $$$$$$$$$$$$$$$$$  F U N C T I O N S  $$$$$$$$$$$$$$$$$
# $$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$

# ------------ Handling image processing ------------

def process_image(image_path): # Open Given Image and Convert to Grayscale 
    given_image = Image.open(image_path)
    #given_image.show() # debugging: shows the original image
    given_image = given_image.convert("RGBA")
    background = Image.new("RGBA", given_image.size, "white")
    drawn_image = Image.alpha_composite(background, given_image)
    drawn_image = drawn_image.convert("L")
    drawn_image = drawn_image.resize((DRAWN_WIDTH, int(drawn_image.height * (HORIZONTAL_STRETCH / VERTICAL_STRETCH) * (DRAWN_WIDTH / drawn_image.width) )))
    # drawn_image.resize((drawn_image.width * 8, drawn_image.height * 8), Image.NEAREST).show() #debugging: shows the grayscale image
    return drawn_image
    # -------------- Converts Grayscale Image to Black and white and creates a list of dark pixels_black_and_white --------------
    
def image_to_bw(drawn_image): # Open Given Image and Convert to Black and White
    pixels_black_and_white = []
    for x in range(drawn_image.width):
        for y in range(drawn_image.height):
            
            pixel = drawn_image.getpixel((x, y))
            
            if pixel < COLOR_THRESHOLD:
                
                pixels_black_and_white.append((x, y ,1))
                
            else:
                
                pixels_black_and_white.append((x, y ,0))
                
    drawn_image.show() # debugging: shows the black, gray, and white image
    
    return pixels_black_and_white, drawn_image.height

def image_to_bwg(drawn_image): # Open Given Image and Convert to Black, White, and Gray
    pixels_black_gray_white = []
    drawn_image.show() # debugging: shows the black, gray, and white image
    t1, t2 = find_thresholds(drawn_image)
    for x in range(drawn_image.width):
        for y in range(drawn_image.height):
            pixel = drawn_image.getpixel((x, y))
            if pixel < t1:
                drawn_image.putpixel((x, y), 0)  # black
                pixels_black_gray_white.append((x, y ,2))
            elif pixel < t2:
                drawn_image.putpixel((x, y), 128)  # gray
                pixels_black_gray_white.append((x, y ,1))
            else:
                drawn_image.putpixel((x, y), 255)  # white
                pixels_black_gray_white.append((x, y ,0))
    drawn_image.show() # debugging: shows the black, gray, and white image
    return pixels_black_gray_white, drawn_image.height

def score_split(pixels, t1, t2): # Splits the pixels into three lists based on the thresholds t1 and t2
    black = pixels[pixels < t1]
    gray = pixels[(pixels >= t1) & (pixels < t2)]
    white = pixels[pixels >= t2]
    
    overall_mean = pixels.mean()
    score = 0
    
    for pile in (black, gray, white):
        if len(pile) == 0:
            continue    # empty pile adds nothing
        weight = len(pile) / len(pixels)
        distance = (pile.mean() - overall_mean) ** 2
        score += weight * distance

    return score
def find_thresholds(image): # Finds the optimal thresholds for splitting the pixels into three lists
    img = np.array(image)
    pixels = img.flatten() # 2D image -> one long list of pixel values
    best_score = -1
    best_cuts = (0, 0)
    
    #try every possible pair of thresholds (t1, t2) where t1 < t2
    for t1 in range(1, 255):
        for t2 in range(t1 + 1, 256):
            s = score_split(pixels, t1, t2)
            if s > best_score:
                best_score = s
                best_cuts = (t1, t2)
    
    print(f"Optimal thresholds found: t1 = {best_cuts[0]}, t2 = {best_cuts[1]}")
    return best_cuts

# ------------ Controlling the mouse and keyboard ------------

def process_strokes_bw(pixels_black_and_white, image_height): # Processes the list of dark pixels_black_and_white to create a list of strokes (start and end points for each column of dark pixels_black_and_white)
    dark_strokes = []
    last_x = 0
    last_y = 0
    last_color = 0
    current_stroke = []
    for x, y, color in pixels_black_and_white:
        
        continues = (color == last_color and x == last_x and y == last_y + 1)
        
        if continues and color == 1:
            current_stroke[2] = y  # update the end of the stroke
        else:
            if last_color == 1:
                dark_strokes.append(tuple(current_stroke))
            current_stroke = [x, y, y]
        last_x, last_y, last_color = x, y, color
        
    if last_color == 1: # if the last pixel was dark, save the current stroke
        dark_strokes.append(tuple(current_stroke))
        
    return dark_strokes

def process_strokes_bwg(pixels_black_gray_white, image_height): # Processes the list of dark pixels_black_gray_white to create a list of strokes (start and end points for each column of dark pixels_black_gray_white)
    all_strokes = []
    last_x = 0
    last_y = 0
    last_color = 0
    current_stroke = []
    
    for x, y, color in pixels_black_gray_white:
        
        continues = (color == last_color and x == last_x and y == last_y + 1)
        
        if continues and color != 0:
            current_stroke[2] = y  # update the end of the stroke
        else:
            if last_color != 0:
                all_strokes.append(tuple(current_stroke))
            if color != 0:
                current_stroke = [x, y, y, color]
        last_x, last_y, last_color = x, y, color
    
    if last_color != 0: # if the last pixel was Black or Gray, save the current stroke
            all_strokes.append(tuple(current_stroke))
    return all_strokes


def draw_image_bw(dark_strokes, image_height, start_x, start_y, horizontal_stretch, vertical_stretch): # Draws the image based on the list of dark strokes
    start_x = start_x - (DRAWN_WIDTH * horizontal_stretch) // 2  # center the drawing horizontally
    start_y = start_y - (image_height * vertical_stretch) // 2  # center the drawing vertically
    for x, start_stroke, end_stroke in dark_strokes:
        
        if stop_drawing.is_set(): # if the stop_drawing event is set, stop drawing
            print("Drawing stopped.")
            break
        
        pydirectinput.moveTo(start_x + x * horizontal_stretch, start_y + start_stroke * vertical_stretch)
        pydirectinput.mouseDown(button = "right")
        time.sleep(SMALL_DELAY)  # small delay to ensure the click is registered
        pydirectinput.moveTo(start_x + x * horizontal_stretch, start_y + end_stroke * vertical_stretch)
        time.sleep(SMALL_DELAY)  
        pydirectinput.mouseUp(button = "right")
        time.sleep(SMALL_DELAY)  
    pydirectinput.mouseUp(button = "right")
    is_drawing.clear()  # Clear the event to indicate that drawing is not in progress    
def draw_image_bwg(all_strokes, image_height, start_x, start_y, horizontal_stretch, vertical_stretch): # Draws the image based on the list of dark strokes
    start_x = start_x - (DRAWN_WIDTH * horizontal_stretch) // 2  # center the drawing horizontally
    start_y = start_y - (image_height * vertical_stretch) // 2  # center the drawing vertically
    for x, start_stroke, end_stroke, color in all_strokes:
        
        if stop_drawing.is_set(): # if the stop_drawing event is set, stop drawing
            print("Drawing stopped.")
            break
        if color == 2:  # Black
            print(f"Drawing black stroke at column {x}, from row {start_stroke} to {end_stroke}")
            pydirectinput.moveTo(start_x + x * horizontal_stretch, start_y + start_stroke * vertical_stretch)
            pydirectinput.mouseDown(button = "right")
            time.sleep(SMALL_DELAY)  # small delay to ensure the click is registered
            pydirectinput.moveTo(start_x + x * horizontal_stretch, start_y + end_stroke * vertical_stretch)
            time.sleep(SMALL_DELAY)  
            pydirectinput.mouseUp(button = "right")
            time.sleep(SMALL_DELAY)
        elif color == 1:  # Gray
            print(f"Drawing gray stroke at column {x}, from row {start_stroke} to {end_stroke}")
            if x % 2  == 0:  # Draw only on even columns for gray
                pydirectinput.moveTo(start_x + x * horizontal_stretch, start_y + start_stroke * vertical_stretch)
                pydirectinput.mouseDown(button = "right")
                time.sleep(SMALL_DELAY)  # small delay to ensure the click is registered
                pydirectinput.moveTo(start_x + x * horizontal_stretch, start_y + end_stroke * vertical_stretch)
                time.sleep(SMALL_DELAY)  
                pydirectinput.mouseUp(button = "right")
                time.sleep(SMALL_DELAY)
    pydirectinput.mouseUp(button = "right")
    is_drawing.clear()  # Clear the event to indicate that drawing is not in progress


# ------------ Handling keyboard input and threading ------------
def on_press(key):
    if key == DRAW_BW_KEY:
        if is_drawing.is_set():
            print("Already drawing. Please wait until the current drawing is finished or press F9 to stop.")
            return  
        stop_drawing.clear()
        dark_strokes = process_strokes_bw(pixels_black_and_white, image_height)
        start_x, start_y = pydirectinput.position()
        is_drawing.set()  # Set the event to indicate that drawing is in progress
        threading.Thread(target=draw_image_bw, args=(dark_strokes, image_height, start_x, start_y, HORIZONTAL_STRETCH, VERTICAL_STRETCH)).start()
    if key == DRAW_BWG_KEY:
        if is_drawing.is_set():
            print("Already drawing. Please wait until the current drawing is finished or press F9 to stop.")
            return  
        stop_drawing.clear()
        all_strokes = process_strokes_bwg(pixels_black_gray_white, image_height)
        start_x, start_y = pydirectinput.position()
        is_drawing.set()  # Set the event to indicate that drawing is in progress
        threading.Thread(target=draw_image_bwg, args=(all_strokes, image_height, start_x, start_y, HORIZONTAL_STRETCH, VERTICAL_STRETCH)).start()
    elif key == STOP_KEY:
            stop_drawing.set()  # Set the event to stop drawing
            is_drawing.clear()  # Clear the event to indicate that drawing is not in progress
            print("Stopping drawing...")
    elif key == QUIT_KEY:
        stop_drawing.set()
        is_drawing.clear()
        pydirectinput.mouseUp(button = "right")
        print("Stopping drawing and exiting the program...")
        return False  # Stop the listener and exit the program

if __name__ == "__main__":
    root = Tk()
    root.withdraw()  # Hide the main window
    root.attributes("-topmost", True)
    # ------------ Prompt User to select an image ------------
    image_path = filedialog.askopenfilename(
        title="Pick an image to draw",
        initialdir=IMAGE_FOLDER,
        filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.webp", )]
        )
    
    if image_path == "":
        print("No image selected. Exiting.")
        exit()

    drawn_image = process_image(image_path)
    pixels_black_and_white, image_height = image_to_bw(drawn_image)
    pixels_black_gray_white, image_height = image_to_bwg(drawn_image)
    with keyboard.Listener(on_press=on_press) as listener:
            listener.join()
