import threading
import time
import customtkinter as ctk
from tkinter import filedialog
from slide_controller import SlideController
from ffscript_window import ScriptWindow
from ffoverlay_tk import FloatingOverlay
#from ffparagraph_tracker import ParagraphTracker
from ffparagraph_tracker import SentenceTracker
import ffstt

ctk.set_appearance_mode("light")

root = ctk.CTk()
root.attributes("-alpha", 0)   


sw = ScriptWindow(root)
root.wait_window(sw.win)     # waits until user presses "Start Presentation"

script = sw.script_text
if not script:
    print("No script provided — exiting.")
    exit()

root.deiconify()             #??



ppt_path = filedialog.askopenfilename(
    title="Select PowerPoint file",
    filetypes=[("PowerPoint files", "*.pptx")]
)

if not ppt_path:
    print("No PPT selected — exiting.")
    exit()

slide_controller = SlideController(ppt_path)


stop_event = threading.Event()



overlay = FloatingOverlay(root, stop_event)
overlay.set_slide_controller(slide_controller)
tracker = SentenceTracker(script, threshold=0.45)
tracker.set_callback(overlay.display_missed_async)   


def stt_callback(text):
    tracker.update(text)
    cur = tracker.current_sentence()

    if cur:
        overlay.set_current_async(cur)
    else:
        overlay.set_current_async("Heard: " + text[:200])


threading.Thread(
    target=ffstt.stt_loop,
    args=(stt_callback, stop_event),
    daemon=True
).start()


root.mainloop()

print("Application exited cleanly.")
