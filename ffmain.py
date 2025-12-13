import threading
import tkinter as tk
from ffoverlay_tk import FloatingOverlay
from ffparagraph_tracker import ParagraphTracker
import ffstt
import time

root = tk.Tk()
root.title("App")
root.geometry("300x200")   


input_win = tk.Toplevel(root)
input_win.title("Enter Script")
input_win.geometry("600x450")

input_win.transient(root)       
input_win.grab_set()           

tk.Label(input_win, text="Enter your presentation script:",
         font=("Arial", 14)).pack(pady=6)

text_box = tk.Text(input_win, wrap="word", font=("Arial", 13))
text_box.pack(expand=True, fill="both", padx=10, pady=10)

script = ""


def start_app():
    global script
    script = text_box.get("1.0", tk.END).strip()

    if not script:
        print("Empty script — not starting")
        return

    input_win.grab_release()
    input_win.destroy()

    launch_overlay_and_stt()


btn = tk.Button(input_win, text="Start", command=start_app,
                font=("Arial", 14), width=10)
btn.pack(pady=10)


def launch_overlay_and_stt():
    global overlay, tracker, stop_event

    stop_event = threading.Event()   # CREATE FIRST before passing it

    overlay = FloatingOverlay(root, stop_event)

    tracker = ParagraphTracker(script, threshold=0.45)
    tracker.set_callback(overlay.display_missed)

    def stt_callback(text):
        tracker.update(text)
        cur = tracker.current_paragraph()

        if cur:
            overlay.set_current(cur)
        else:
            overlay.set_current("Heard: " + text[:200])

    threading.Thread(
        target=ffstt.stt_loop,
        args=(stt_callback, stop_event),
        daemon=True
    ).start()


root.mainloop()
