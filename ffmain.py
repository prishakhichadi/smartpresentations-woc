'''from ffstt import record_chunk, transcribe_local
from ffsemantic_matcher import SemanticMatcher
import numpy as np

bullet_points = [
    "Introduce the project and team",
    "Explain the problem statement",
    "Describe the methodology",
    "Show results and analysis",
    "Conclude and future work"
]

matcher = SemanticMatcher(bullet_points)

while True:
    audio = record_chunk()
    if np.mean(np.abs(audio)) < 0.01:
        print("⚠️ Too quiet — speak louder.")
        continue

    text = transcribe_local(audio)
    print("📝 TEXT:", text.strip())

    covered, missed = matcher.process_text(text)
    if covered:
        print(f"✅ Covered: {covered}")
    if missed:
        print(f"❌ Remaining bullets: {missed}")

'''

# ffmain.py

import threading
import tkinter as tk
from ffoverlay_tk import FloatingOverlay
from ffparagraph_tracker import ParagraphTracker
import ffstt
import time


# ---------------------------------------------------------
# CREATE ROOT WINDOW (VISIBLE!) — DO NOT WITHDRAW
# ---------------------------------------------------------

root = tk.Tk()
root.title("App")
root.geometry("300x200")   # Temporary size until overlay loads


# ---------------------------------------------------------
# SCRIPT INPUT WINDOW AS TOPLEVEL
# ---------------------------------------------------------

input_win = tk.Toplevel(root)
input_win.title("Enter Script")
input_win.geometry("600x450")

input_win.transient(root)       # Correct parent link
input_win.grab_set()            # Keeps window in focus until Start pressed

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



# ---------------------------------------------------------
# MAIN APP STARTS AFTER SCRIPT IS ENTERED
# ---------------------------------------------------------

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




# ---------------------------------------------------------
# START THE SINGLE TK INTERFACE LOOP
# ---------------------------------------------------------

root.mainloop()
