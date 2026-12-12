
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

from tkinter import Tk, filedialog
import os
import pydirectinput
from pynput import keyboard

#---------------- settings you can change ----------------
DRAWN_WIDTH = 200
HORIZONTAL_STRETCH = 4
VERTICAL_STRETCH = 3
COLOR_THRESHOLD = 128
DELAY_TO_START = 6  # seconds to wait before starting the drawing
SMALL_DELAY = 0.028  # seconds to wait between each mouse movement
IMAGE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slay_printer_images")

#----------------- hotkeys ----------------

DRAW_KEY = keyboard.Key.f7
STOP_KEY = keyboard.Key.f9
QUIT_KEY = keyboard.Key.f10

stop_drawing = threading.Event()
is_drawing = threading.Event()

pydirectinput.PAUSE = 0        # no built-in delay after each action

# ------------ Functions for handling image processing ------------

def process_image(image_path): # Open Given Image and Convert to Grayscale 
    given_image = Image.open(image_path)
    # given_image.show() # debugging: shows the original image
    given_image = given_image.convert("RGBA")
    background = Image.new("RGBA", given_image.size, "white")
    drawn_image = Image.alpha_composite(background, given_image)
    drawn_image = drawn_image.convert("L")
    drawn_image = drawn_image.resize((DRAWN_WIDTH, int(drawn_image.height * (HORIZONTAL_STRETCH / VERTICAL_STRETCH) * (DRAWN_WIDTH / drawn_image.width) )))
    # drawn_image.resize((drawn_image.width * 8, drawn_image.height * 8), Image.NEAREST).show() #debugging: shows the grayscale image

    # -------------- Converts Grayscale Image to Black and white and creates a list of dark pixels_black_and_white --------------
    pixels_black_and_white = []
    for x in range(drawn_image.width):
        for y in range(drawn_image.height):
            pixel = drawn_image.getpixel((x, y))
            if pixel < COLOR_THRESHOLD:
                drawn_image.putpixel((x, y), 0)  # black
                pixels_black_and_white.append((x, y ,1))
                # print("##", end="")
            else:
                drawn_image.putpixel((x, y), 255)  # white
                # print("  ", end="")
                pixels_black_and_white.append((x, y ,0))
        print()  # new line after each row
    # drawn_image.resize((drawn_image.width * 8, drawn_image.height * 8), Image.NEAREST).show() # debugging: shows the black and white image
    return pixels_black_and_white, drawn_image.height

# ------------ Functions for controlling the mouse and keyboard ------------

def process_strokes(pixels_black_and_white, image_height): # Processes the list of dark pixels_black_and_white to create a list of strokes (start and end points for each column of dark pixels_black_and_white)
    dark_strokes = []
    last_x = 0
    last_y = 0
    last_color = 0
    curent_stroke = []
    for x, y, color in pixels_black_and_white:
        if color == 1:                                     # if the pixel is dark
            if last_color == 0:                                      # if the last pixel was light, start a new stroke
                curent_stroke = [x, y, y]
            elif x == last_x:                    # if the last pixel was dark and on the same column, extend the current stroke
                curent_stroke[2] = y  # update the end of the stroke
            else:                                                    # if the last pixel was dark but on a different column, save the current stroke and start a new one
                dark_strokes.append((curent_stroke[0], curent_stroke[1], curent_stroke[2]))
                curent_stroke = [x, y, y]
        else:                                              # if the pixel is light
            if last_color == 1:                                      # if the last pixel was dark, save the current stroke
                dark_strokes.append((curent_stroke[0], curent_stroke[1], curent_stroke[2]))
        last_x = x
        last_y = y
        last_color = color
        
    if last_color == 1: # if the last pixel was dark, save the current stroke
        dark_strokes.append((curent_stroke[0], curent_stroke[1], curent_stroke[2]))
        
    return dark_strokes
def draw_image(dark_strokes, image_height, start_x, start_y, horizontal_stretch, vertical_stretch): # Draws the image based on the list of dark strokes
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
def draw_image_less_dots(dark_strokes, image_height, start_x, start_y, horizontal_stretch, vertical_stretch): # Draws the image based on the list of dark strokes
    start_x = start_x - (DRAWN_WIDTH * horizontal_stretch) // 2  # center the drawing horizontally
    start_y = start_y - (image_height * vertical_stretch) // 2  # center the drawing vertically
    for x, start_stroke, end_stroke in dark_strokes:
        if (end_stroke - start_stroke) < 2:  # if the stroke is less than 2 pixels_black_and_white, skip it
            continue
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


# ------------ Functions for handling keyboard input ------------
def on_press(key):
    if key == DRAW_KEY:
        if is_drawing.is_set():
            print("Already drawing. Please wait until the current drawing is finished or press F9 to stop.")
            return  
        stop_drawing.clear()
        pixels_black_and_white, image_height = process_image(image_path)
        dark_strokes = process_strokes(pixels_black_and_white, image_height)
        start_x, start_y = pydirectinput.position()
        is_drawing.set()  # Set the event to indicate that drawing is in progress
        threading.Thread(target=draw_image, args=(dark_strokes, image_height, start_x, start_y, HORIZONTAL_STRETCH, VERTICAL_STRETCH)).start()
    if key == keyboard.Key.f8:
            if is_drawing.is_set():
                print("Already drawing. Please wait until the current drawing is finished or press F9 to stop.")
                return  
            stop_drawing.clear()
            pixels_black_and_white, image_height = process_image(image_path)
            dark_strokes = process_strokes(pixels_black_and_white, image_height)
            start_x, start_y = pydirectinput.position()
            is_drawing.set()  # Set the event to indicate that drawing is in progress
            threading.Thread(target=draw_image_less_dots, args=(dark_strokes, image_height, start_x, start_y, HORIZONTAL_STRETCH, VERTICAL_STRETCH)).start()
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

    with keyboard.Listener(on_press=on_press) as listener:
            listener.join()
