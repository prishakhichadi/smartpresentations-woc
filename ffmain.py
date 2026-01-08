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
from ffslide_sentence_tracker import SlideSentenceTracker
import time
_last_ui_update = 0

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

root = ctk.CTk()
root.withdraw()

stop_event = threading.Event()



overlay = FloatingOverlay(root, stop_event)
overlay.set_slide_controller(slide_controller)

# Build slide → sentences dict
slide_sentences = {
    i: slide_controller.get_slide_sentences(i)
    for i in range(slide_controller.total_slides)
}

tracker = SlideSentenceTracker(slide_sentences, threshold=0.45)
tracker.set_missed_callback(
    lambda sent, slide: overlay.display_missed_async(
        f"Slide {slide + 1}\n\n{sent}"
    )
)


def stt_callback(text):
    global _last_ui_update

    # Ignore very short/noisy text
    if len(text.strip()) < 5:
        return

    now = time.time()
    if now - _last_ui_update < 0.4:
        return  # throttle UI updates to ~2.5/sec

    _last_ui_update = now

    cur_slide = slide_controller.current_slide

    tracker.update(text, cur_slide)

    cur = tracker.current_sentence(cur_slide)
    if cur:
        overlay.set_current_async(cur)
    else:
        # IMPORTANT: still show something so UI doesn't look dead
        overlay.set_current_async("Listening…")




threading.Thread(
    target=ffstt.stt_loop,
    args=(stt_callback, stop_event),
    daemon=True
).start()


root.mainloop()

print("Application exited cleanly.")
