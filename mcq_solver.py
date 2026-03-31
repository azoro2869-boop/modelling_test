import os
import sys
import time
import math
import threading
import tkinter as tk
import pyautogui
import pyperclip
from pynput import mouse
from google import genai
from google.genai import types

# === PASTE YOUR API KEY HERE ===
API_KEY = "Paste it here"

# --- STEALTH COLORS ---
COLOR_IDLE = "#000000"     # Pure Black 
COLOR_THINK = "#555555"    # Dark Grey 
COLOR_A = "#FF0000"        # Bright Red
COLOR_B = "#00FF00"        # Bright Green
COLOR_C = "#0000FF"        # Bright Blue
COLOR_D = "#FFFF00"        # Bright Yellow

# Global state to track their stealth clicks
drag_start = None
waiting_for_unhighlight_click = False
is_processing = False

# Global AI instances
global_client = None
global_update_color = None

def verify_api_key():
    if API_KEY == "YOUR_API_KEY_HERE" or not API_KEY.strip():
        print("❌ You need to paste your API key directly into the code!")
        print("1. Go to: https://aistudio.google.com/app/apikey to get your free key.")
        print("2. Open this file (mcq_solver.py) and change line 14 to put your real key inside the quotes.")
        os._exit(1)
    os.environ["GEMINI_API_KEY"] = API_KEY

def perform_api_call(client, text, color_callback):
    """Hits the Gemini API using pure text for insane speed and accuracy."""
    try:
        color_callback(COLOR_THINK)
        
        prompt = (
            "You are an expert Multiple Choice test solver. "
            "I am providing you with the text of a question that I just highlighted. \n\n"
            "QUESTION TEXT:\n---\n"
            f"{text}\n---\n\n"
            "Determine the correct answer. You MUST output ONLY a single exact letter corresponding "
            "to the correct option (A, B, C, or D). "
            "Do not provide any explanations at all. If the text is incomplete or not a question, output 'IGNORE'."
        )
        
        # Using gemini-2.5-flash for maximum speed!
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,     
            config=types.GenerateContentConfig(temperature=0.0)
        )
        
        answer = response.text.strip().upper()
        
        # Convert output to proper color
        if answer == "A":
            color_callback(COLOR_A)
        elif answer == "B":
            color_callback(COLOR_B)
        elif answer == "C":
            color_callback(COLOR_C)
        elif answer == "D":
            color_callback(COLOR_D)
        else:
            color_callback(COLOR_IDLE)
            
    except Exception as e:
        color_callback(COLOR_IDLE)
        print(f"❌ API Error: {e}")

def trigger_api_from_clipboard(client, color_callback):
    """Fires instantly on the unhighlight-click event."""
    global is_processing
    try:
        # Give the operating system a microscopic 0.1s to finish their click
        time.sleep(0.1)
        
        text = pyperclip.paste()
        
        # --- NEW: WIPE THE CLIPBOARD ---
        # We instantly erase the OS clipboard so nobody can press Ctrl+V and see what you copied!
        pyperclip.copy('')
        
        if len(text.strip()) > 10:
            perform_api_call(client, text, color_callback)
        else:
            color_callback(COLOR_IDLE)
    except Exception as e:
        color_callback(COLOR_IDLE)
    finally:
        is_processing = False

def stealth_copy_only():
    """Just copies the text. Does not trigger API."""
    time.sleep(0.1) # tiny delay to ensure mouse dragged completely
    pyautogui.hotkey('ctrl', 'c')

def on_click(x, y, button, pressed):
    """Hooks directly into your operating system's mouse events."""
    global drag_start, is_processing, waiting_for_unhighlight_click
    
    # We only care about normal Left Clicks
    if button == mouse.Button.left:
        if pressed:
            # We record exactly where you clicked down
            drag_start = (x, y)
        else:
            # The millisecond you release the button
            if drag_start:
                end_x, end_y = (x, y)
                start_x, start_y = drag_start
                
                distance = math.hypot(end_x - start_x, end_y - start_y)
                
                # If you dragged more than 40 pixels, you highlighted something!
                if distance > 40:
                    if not is_processing:
                        # 1. Silently copy it to clipboard so we have the data
                        threading.Thread(target=stealth_copy_only, daemon=True).start()
                        
                        # 2. Tell our program to wait for you to do a normal CLICK to unhighlight.
                        waiting_for_unhighlight_click = True
                        
                else:
                    # If distance < 40, it was a pure, normal single click!
                    if waiting_for_unhighlight_click and not is_processing:
                        # YOU JUST UNHIGHLIGHTED THE TEXT! 
                        # This is the exact trigger to fire the API!
                        waiting_for_unhighlight_click = False
                        is_processing = True
                        
                        threading.Thread(target=trigger_api_from_clipboard, args=(global_client, global_update_color), daemon=True).start()
                    else:
                        # Just a random click on screen, ensure we cancel any hanging states and stay black
                        waiting_for_unhighlight_click = False
                        if not is_processing:
                            global_update_color(COLOR_IDLE)
                            
            drag_start = None

def main():
    verify_api_key()
    
    global global_client, global_update_color
    global_client = genai.Client()

    # --- Setup Tkinter Stealth "Dot" ---
    root = tk.Tk()
    root.title("System Service")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.geometry("5x5-1-1") # Exact bottom right pixel
    root.configure(bg=COLOR_IDLE)
    
    def update_color(hex_color):
        root.after(0, lambda: root.configure(bg=hex_color))
    
    global_update_color = update_color

    # --- Start the Global Mouse Hook ---
    listener = mouse.Listener(on_click=on_click)
    listener.start()

    print("🕵️ MANUAL UN-HIGHLIGHT PROTOCOL ACTIVATED!")
    print("A microscopic 5-pixel dot is running invisibly in the bottom-right corner.")
    print("AI Model: 'Gemini 2.5 Flash' for MAXIMUM speed.")
    print("-" * 50)
    print("How to use:")
    print("1. Click and drag your mouse to highlight a question.")
    print("2. Release your mouse. (Nothing will happen yet, the question stays highlighted).")
    print("3. Left-click anywhere else on your screen to UN-HIGHLIGHT the text.")
    print("4. The moment you click to unhighlight, it instantly grabs the answer via the API!")
    print("5. Watch the corner dot for the answer:")
    print("   ❤️(A)   💚(B)   💙(C)   💛(D)")
    print("-" * 50)
    print("Press Ctrl+C in this terminal to quit.")
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\n\nGoodbye! Disabled stealth monitoring.")

if __name__ == "__main__":
    main()
