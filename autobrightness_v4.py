import cv2, threading, time, pystray, os, logging, json
import screen_brightness_control as sbc
import tkinter as tk
from PIL import Image, ImageDraw

# VS Code Debug Logging
if "vscode" in os.environ.get("TERM_PROGRAM", "").lower() or "VSCODE_PID" in os.environ:
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(message)s')

# Globals
user_interval = 10
current_interval = 10
stable_count = 0
running = True
paused = False
last_lum = None
last_b = None
override_enabled = True
min_b, max_b = 10, 100
min_int, max_int = 0, 255

def load_settings():
    global min_b, max_b, min_int, max_int, override_enabled, user_interval, current_interval
    if os.path.exists("settings.json"):
        with open("settings.json", "r") as f:
            d = json.load(f)
            min_b, max_b = d.get("min_b", 10), d.get("max_b", 100)
            min_int, max_int = d.get("min_int", 0), d.get("max_int", 255)
            override_enabled = d.get("override", True)
            user_interval = d.get("interval", 10)
            current_interval = user_interval

def save_settings():
    with open("settings.json", "w") as f:
        json.dump({
            "min_b": min_b, "max_b": max_b, 
            "min_int": min_int, "max_int": max_int, 
            "override": override_enabled, "interval": user_interval
        }, f)

def get_cam():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    ret, frame = cap.read()
    cap.release()
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean() if ret else None

def bg_loop():
    global last_lum, last_b, paused, current_interval, stable_count
    while running:
        if not paused:
            if override_enabled and last_b is not None:
                try:
                    if abs(sbc.get_brightness()[0] - last_b) > 5:
                        paused = True
                        icon.notify("Manual adjustment detected pausing automatic adjustment")
                        continue
                except: pass

            lum = get_cam()
            if lum is not None:
                if last_lum is not None:
                    if (abs(lum - last_lum) / 255.0) * 100 <= 8:
                        stable_count += 1
                        if stable_count >= 5:
                            current_interval = min(60, current_interval * 2)
                            stable_count = 0
                    else:
                        current_interval = user_interval
                        stable_count = 0
                
                last_lum = lum
                lum_c = max(min_int, min(lum, max_int))
                fraction = (lum_c - min_int) / (max_int - min_int) if max_int > min_int else 1
                last_b = int(min_b + (max_b - min_b) * fraction)
                sbc.set_brightness(last_b)
                logging.debug(f"Intensity: {lum:.2f} | Brightness: {last_b}% | Interval: {current_interval}s")

        for _ in range(current_interval):
            if not running: break
            time.sleep(1)

def open_ui(icon, item):
    def run_tk():
        root = tk.Tk()
        root.title("Brightness Settings")
        root.attributes('-topmost', True)
        
        lum_display = last_lum if last_lum is not None else 0.0
        tk.Label(root, text=f"Last Capture Intensity: {lum_display:.2f}/255").pack(pady=5)
        
        tk.Label(root, text="Intensity for Min Brightness").pack()
        s_min_i = tk.Scale(root, from_=0, to=255, orient='horizontal')
        s_min_i.set(min_int); s_min_i.pack()

        tk.Label(root, text="Intensity for Max Brightness").pack()
        s_max_i = tk.Scale(root, from_=0, to=255, orient='horizontal')
        s_max_i.set(max_int); s_max_i.pack()

        tk.Label(root, text="Minimum Brightness %").pack()
        s_min_b = tk.Scale(root, from_=0, to=100, orient='horizontal')
        s_min_b.set(min_b); s_min_b.pack()

        tk.Label(root, text="Maximum Brightness %").pack()
        s_max_b = tk.Scale(root, from_=0, to=100, orient='horizontal')
        s_max_b.set(max_b); s_max_b.pack()

        var_over = tk.BooleanVar(value=override_enabled)
        tk.Checkbutton(root, text="Pause on Manual Adjustment", variable=var_over).pack(pady=5)

        def save():
            global min_int, max_int, min_b, max_b, override_enabled
            min_int, max_int = s_min_i.get(), s_max_i.get()
            min_b, max_b = s_min_b.get(), s_max_b.get()
            override_enabled = var_over.get()
            save_settings()
            root.destroy()
            
        tk.Button(root, text="Save Settings", command=save).pack(pady=5)
        root.mainloop()
    threading.Thread(target=run_tk).start()

def set_int(icon, item): 
    global user_interval, current_interval, stable_count
    user_interval = int(item.text)
    current_interval = user_interval
    stable_count = 0
    save_settings()

def force_start(icon, item): 
    global paused, last_b; paused = False
    try: last_b = sbc.get_brightness()[0]
    except: pass

def force_pause(icon, item): global paused; paused = True
def quit_app(icon, item): global running; running = False; icon.stop()

def create_icon():
    img = Image.new('RGB', (64, 64), color='black')
    ImageDraw.Draw(img).ellipse((16, 16, 48, 48), fill='white')
    return img

if __name__ == "__main__":
    load_settings()
    
    int_options = [
        pystray.MenuItem(str(i), set_int, radio=True, checked=lambda item, val=i: user_interval == val) 
        for i in range(5, 65, 5)
    ]
    
    menu = pystray.Menu(
        pystray.MenuItem("Open", open_ui),
        pystray.MenuItem("Adjust Interval", pystray.Menu(*int_options)),
        pystray.MenuItem("Force Start", force_start),
        pystray.MenuItem("Force Pause", force_pause),
        pystray.MenuItem("Close", quit_app)
    )
    
    icon = pystray.Icon("AutoBrightness", create_icon(), "Auto Brightness", menu)
    threading.Thread(target=bg_loop, daemon=True).start()
    icon.run()