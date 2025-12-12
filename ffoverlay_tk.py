
'''


import tkinter as tk
import queue

# --- Neo-AI Dark UI Palette ---
PANEL_BG = "#0F0F10"
HEADER_COLOR = "#8FABD4"
DIVIDER_COLOR = "#4A70A9"
TEXT_COLOR = "#EFECE3"


class FloatingOverlay:
    def __init__(self, root, stop_event, width=700, height=420):
        self.root = root
        self.stop_event = stop_event
        self.width = width
        self.height = height
        self.queue = queue.Queue()

        # Main Neo-AI panel
        self.win = tk.Toplevel(self.root)
        self.win.title("")
        self.win.geometry(f"{width}x{height}+100+100")
        self.win.configure(bg=PANEL_BG)
        self.win.attributes("-alpha", 0.95)
        self.win.attributes("-topmost", True)
        self.win.overrideredirect(True)  # clean frameless look

        # Drag window from anywhere
        self.win.bind("<ButtonPress-1>", self.start_move)
        self.win.bind("<B1-Motion>", self.do_move)

        # --- CURRENT PARAGRAPH HEADER ---
        header1 = tk.Label(
            self.win,
            text="CURRENT PARAGRAPH",
            font=("Helvetica", 15, "bold"),
            bg=PANEL_BG,
            fg=HEADER_COLOR,
            pady=6
        )
        header1.pack(fill="x", padx=20, pady=(15, 0))

        tk.Frame(self.win, height=2, bg=DIVIDER_COLOR).pack(fill="x", padx=20, pady=(0, 12))

        # Current paragraph text block
        self.current_box = tk.Frame(self.win, bg=PANEL_BG, padx=10, pady=5)
        self.current_box.pack(fill="x", padx=25)

        self.lbl_current = tk.Label(
            self.current_box,
            text="",
            font=("Helvetica", 15),
            wraplength=width - 80,
            justify="left",
            bg=PANEL_BG,
            fg=TEXT_COLOR
        )
        self.lbl_current.pack(anchor="w")

        # --- MISSED PARAGRAPHS SECTION ---
        header2 = tk.Label(
            self.win,
            text="MISSED PARAGRAPHS",
            font=("Helvetica", 15, "bold"),
            bg=PANEL_BG,
            fg=HEADER_COLOR,
            pady=6
        )
        header2.pack(fill="x", padx=20, pady=(20, 0))

        tk.Frame(self.win, height=2, bg=DIVIDER_COLOR).pack(fill="x", padx=20, pady=(0, 12))

        # Missed list
        self.lst_frame = tk.Frame(self.win, bg=PANEL_BG)
        self.lst_frame.pack(fill="both", expand=True, padx=25, pady=(0, 20))

        self.lst_missed = tk.Listbox(
            self.lst_frame,
            font=("Helvetica", 14),
            bg=PANEL_BG,
            fg=TEXT_COLOR,
            selectbackground=PANEL_BG,
            highlightthickness=0,
            borderwidth=0
        )
        self.lst_missed.pack(fill="both", expand=True)

        # Quit handlers
        self.win.bind("<Escape>", self._quit_all)
        self.root.bind("<Escape>", self._quit_all)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        # Start queue listener
        self.process_queue()


    # --- Drag window ---
    def start_move(self, event):
        self.x = event.x
        self.y = event.y

    def do_move(self, event):
        self.win.geometry(f"+{event.x_root - self.x}+{event.y_root - self.y}")


    # --- Public API ---
    def set_current(self, text):
        self.queue.put(("current", text))

    def display_missed(self, text):
        print("[UI] missed:", text[:70])
        self.queue.put(("missed", text))


    # --- Queue Processor ---
    def process_queue(self):
        while True:
            try:
                typ, payload = self.queue.get_nowait()
                if typ == "current":
                    self.lbl_current.config(text=payload)
                elif typ == "missed":
                    self.lst_missed.insert(tk.END, "• " + payload)
            except queue.Empty:
                break

        self.win.after(120, self.process_queue)


    # --- Close everything ---
    def _quit_all(self, event=None):
        print("ESC pressed — shutting down...")

        try:
            self.stop_event.set()
        except:
            pass

        try:
            self.win.destroy()
        except:
            pass

        try:
            self.root.after(50, self.root.destroy)
        except:
            pass

    def close(self):
        self._quit_all()

    def run(self):
        self.root.mainloop()
'''


# ffoverlay_tk.py
# Requires: pip install customtkinter
import customtkinter as ctk
import tkinter as tk
import queue
import textwrap

# -------- Theme / palette (from your screenshot + chosen palette) ----------
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")  # customtkinter built-in theme base

PANEL_BG = "#F7F8FA"     # left / outer background
CARD_BG = "#FFFFFF"      # white cards
ACCENT = "#4A70A9"       # primary accent (headers / dividers)
ACCENT_SOFT = "#8FABD4"  # secondary accent
TEXT = "#1B1B1B"         # primary text
MUTED = "#6F7175"        # muted text
ALERT = "#E95656"        # missed dot color

# ---------- Floating overlay implemented with CustomTkinter ----------
class FloatingOverlay:
    def __init__(self, root, stop_event, width=980, height=620):
        self.root = root
        self.stop_event = stop_event
        self.width = width
        self.height = height
        self.queue = queue.Queue()

        # Create frameless Toplevel window
        self.win = ctk.CTkToplevel(self.root)
        self.win.geometry(f"{width}x{height}+120+80")
        self.win.configure(fg_color=PANEL_BG)
        self.win.overrideredirect(True)  # frameless
        self.win.attributes("-topmost", True)
        # slight transparency (optional): self.win.wm_attributes("-alpha", 0.98)

        # Drag support
        self.win.bind("<ButtonPress-1>", self._start_move)
        self.win.bind("<B1-Motion>", self._do_move)

        # ESC handling
        self.win.bind("<Escape>", self._quit_all)
        self.root.bind("<Escape>", self._quit_all)

        # --- Layout: left transcript (narrow) | right missed content (wide) ---
        self._build_layout()

        # Start processing queue
        self._poll_queue()

    # -------------------------
    # Layout builders
    # -------------------------
    def _build_layout(self):
        # main container (padding)
        self.container = ctk.CTkFrame(self.win, fg_color=PANEL_BG, corner_radius=12)
        self.container.place(relx=0, rely=0, relwidth=1, relheight=1)

        # top bar (drag handle + title + close)
        top_bar = ctk.CTkFrame(self.container, fg_color=PANEL_BG, corner_radius=0)
        top_bar.pack(side="top", fill="x", padx=12, pady=(8, 6))

        title = ctk.CTkLabel(top_bar, text="•  AI ASSISTANT", fg_color=PANEL_BG,
                             text_color=MUTED, font=ctk.CTkFont(size=11, weight="bold"))
        title.pack(side="top", pady=2)

        # split pane
        split = ctk.CTkFrame(self.container, fg_color=PANEL_BG, corner_radius=0)
        split.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        # Left panel: Live Transcript / Current Paragraph
        left_w = int(self.width * 0.30)
        self.left_frame = ctk.CTkFrame(split, width=left_w, fg_color="#FFFFFF", corner_radius=10)
        self.left_frame.pack(side="left", fill="y", padx=(0, 12), pady=6)
        self.left_frame.pack_propagate(False)

        # Left header
        lh = ctk.CTkLabel(self.left_frame, text="LIVE TRANSCRIPT", font=ctk.CTkFont(size=11, weight="bold"),
                          text_color=ACCENT, fg_color="#FFFFFF")
        lh.pack(anchor="nw", padx=16, pady=(12, 6))

        # Current transcript text area (read-only)
        self.current_text = ctk.CTkLabel(self.left_frame, text="",
                                         wraplength=left_w-36,
                                         justify="left",
                                         fg_color="#FFFFFF",
                                         text_color=TEXT,
                                         font=ctk.CTkFont(size=13))
        self.current_text.pack(anchor="nw", padx=16, pady=(2, 10))

        # small muted subtext placeholder below
        self.current_sub = ctk.CTkLabel(self.left_frame, text="", wraplength=left_w-36,
                                       justify="left", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.current_sub.pack(anchor="nw", padx=16, pady=(0, 10))

        # filler skeleton / scroll area (visual affordance)
        self.left_skel = ctk.CTkFrame(self.left_frame, fg_color="#FFFFFF")
        self.left_skel.pack(fill="both", expand=True, padx=10, pady=10)

        # vertical divider (thin)
        divider = ctk.CTkFrame(split, width=1, fg_color="#E8E8EC")
        divider.pack(side="left", fill="y", pady=6)

        # Right panel: Missed Content (big area)
        right_w = self.width - left_w - 48
        self.right_frame = ctk.CTkFrame(split, fg_color=PANEL_BG, corner_radius=8)
        self.right_frame.pack(side="left", fill="both", expand=True, pady=6)

        # Header row: title + badge
        header_row = ctk.CTkFrame(self.right_frame, fg_color=PANEL_BG)
        header_row.pack(fill="x", padx=(6, 6), pady=(6, 6))

        header_icon = ctk.CTkLabel(header_row, text=" ", width=36, height=36,
                                   fg_color="#FDEDEE", text_color=TEXT, corner_radius=10)
        header_icon.pack(side="left", padx=(6, 8))
        header_title = ctk.CTkLabel(header_row, text="Missed Content", font=ctk.CTkFont(size=16, weight="bold"),
                                    text_color=TEXT, fg_color=PANEL_BG)
        header_title.pack(side="left", padx=(0, 6))
        header_sub = ctk.CTkLabel(header_row, text="High priority items for review", text_color=MUTED,
                                  fg_color=PANEL_BG, font=ctk.CTkFont(size=11))
        header_sub.pack(side="left", padx=(12, 6))

        # badge on right
        self.badge_var = tk.StringVar(value="0 Items")
        badge = ctk.CTkLabel(header_row, textvariable=self.badge_var, fg_color="#E95656", text_color="white",
                             corner_radius=20, width=90)
        badge.pack(side="right", padx=12)

        # cards area: scrollable
        self.cards_canvas = tk.Canvas(self.right_frame, bg=PANEL_BG, highlightthickness=0)
        self.cards_canvas.pack(side="left", fill="both", expand=True, padx=(6,0), pady=(0,6))

        self.cards_scrollbar = ctk.CTkScrollbar(self.right_frame, orientation="vertical", command=self._on_scroll)
        self.cards_scrollbar.pack(side="right", fill="y", padx=(0,6), pady=(0,6))

        self.cards_canvas.configure(yscrollcommand=self.cards_scrollbar.set)

        # create frame inside canvas
        self.cards_inner = ctk.CTkFrame(self.cards_canvas, fg_color=PANEL_BG)
        self.cards_window = self.cards_canvas.create_window((0, 0), window=self.cards_inner, anchor="nw")

        self.cards_inner.bind("<Configure>", self._on_frame_configure)
        self.cards_canvas.bind("<Configure>", self._on_canvas_configure)

        # list of cards (initially empty)
        self.missed_count = 0
        self.card_widgets = []

        # Microphone floating button (bottom center)
        self._build_mic_button()

    # -------------------------
    # Card creation API
    # -------------------------

    def _create_card(self, title, body, slide_label=None):
        card = ctk.CTkFrame(self.cards_inner, fg_color=CARD_BG, corner_radius=10)
        card.pack(fill="x", padx=12, pady=(6, 8))

        # top row
        top = ctk.CTkFrame(card, fg_color=CARD_BG)
        top.pack(fill="x", padx=12, pady=(0, 6))

        dot = ctk.CTkLabel(top, text="", width=12, height=12, fg_color=ALERT, corner_radius=6)
        dot.pack(side="left", padx=(0, 10))

        ttl = ctk.CTkLabel(top, text=title, text_color=TEXT,
                        fg_color=CARD_BG, font=ctk.CTkFont(size=14, weight="bold"))
        ttl.pack(side="left", anchor="w")

        if slide_label:
            badge = ctk.CTkLabel(top, text=f"Slide {slide_label}", fg_color="#F3F4F6",
                                text_color=MUTED, corner_radius=8, width=80)
            badge.pack(side="right", padx=(6, 0))

        # body text
        body_lbl = ctk.CTkLabel(card, text=body, wraplength=self.width - 420,
                                text_color=MUTED, fg_color=CARD_BG,
                                justify="left", font=ctk.CTkFont(size=12))
        body_lbl.pack(fill="x", padx=12, pady=(0, 10))

        # action buttons
        actions = ctk.CTkFrame(card, fg_color=CARD_BG)
        actions.pack(fill="x", padx=12)

        replay = ctk.CTkButton(actions, text="⟲ Replay Segment", width=140, height=28,
                            fg_color="#F3F4F6", text_color=ACCENT,
                            corner_radius=8, hover=False)
        replay.pack(side="left", padx=(0, 8))

        save = ctk.CTkButton(actions, text="⎁ Save Note", width=120, height=28,
                            fg_color="#F3F4F6", text_color=MUTED,
                            corner_radius=8, hover=False)
        save.pack(side="left", padx=(6, 0))

        return card

    # -------------------------
    # Public API (called from ffmain)
    # -------------------------
    def set_current(self, text):
        # Accept multi-line text; set main and optional subtext
        main, _, rest = text.partition("\n\n")
        main = main.strip()
        rest = rest.strip()
        # wrap main to fit
        wrapped = self._wrap_text(main, width_chars=60)
        self.current_text.configure(text=wrapped)
        if rest:
            self.current_sub.configure(text=self._wrap_text(rest, width_chars=50))
        else:
            self.current_sub.configure(text="")

    def display_missed(self, text):
        # Append a card for a missed paragraph
        # text can include a "title\n\nbody" structure; otherwise use first sentence as title
        title, _, body = text.partition("\n\n")
        title = title.strip()
        body = body.strip() if body.strip() else title
        # incremental slide label (optional heuristic)
        self.missed_count += 1
        slide_label = None

        # create card and append
        card = self._create_card(title=title, body=body, slide_label=slide_label)
        self.card_widgets.append(card)
        # update badge
        self.badge_var.set(f"{self.missed_count} Items")
        # refresh canvas scroll region (done automatically via bind)
        # log
        print("[UI] display_missed called for:", title[:80])

    # -------------------------
    # Helpers & events
    # -------------------------
    def _wrap_text(self, text, width_chars=70):
        # simple wrapper for readability in labels
        lines = textwrap.fill(text, width=width_chars)
        return lines

    def _on_scroll(self, *args):
        self.cards_canvas.yview(*args)

    def _on_frame_configure(self, event):
        # update scroll region
        self.cards_canvas.configure(scrollregion=self.cards_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        # ensure inner frame width matches canvas
        canvas_width = event.width
        self.cards_canvas.itemconfig(self.cards_window, width=canvas_width)

    # Simple polling for queue
    def _poll_queue(self):
        try:
            while True:
                typ, payload = self.queue.get_nowait()
                if typ == "current":
                    self.set_current(payload)
                elif typ == "missed":
                    self.display_missed(payload)
        except queue.Empty:
            pass
        self.win.after(120, self._poll_queue)

    def _build_mic_button(self):
        # bottom centered floating mic button
        btn_size = 64
        mic_frame = ctk.CTkFrame(self.container, fg_color=PANEL_BG, corner_radius=0)
        mic_frame.place(relx=0.5, rely=0.95, anchor="s")
        self.mic_btn = ctk.CTkButton(mic_frame, text="🔇", width=btn_size, height=btn_size,
                                     fg_color=ACCENT, text_color="white", corner_radius=36,
                                     hover=True, command=self._toggle_listen)
        self.mic_btn.pack()
        # state
        self.listening = True

    def _toggle_listen(self):
        # toggle icon and color
        self.listening = not self.listening
        if self.listening:
            self.mic_btn.configure(text="🎙", fg_color=ACCENT)
        else:
            self.mic_btn.configure(text="🔇", fg_color="#C4C4C4")
        # optionally inform main thread / STT to pause/resume via stop_event or a separate event

    # -------------------------
    # Drag helpers
    # -------------------------
    def _start_move(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_move(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.win.geometry(f"+{x}+{y}")

    # -------------------------
    # Queue interface (used instead of direct calls)
    # -------------------------
    def set_current_async(self, text):
        self.queue.put(("current", text))

    def display_missed_async(self, text):
        self.queue.put(("missed", text))

    # -------------------------
    # Quit / close
    # -------------------------
    def _quit_all(self, event=None):
        print("[UI] ESC pressed — shutting down cleanly...")
        try:
            self.stop_event.set()
        except:
            pass
        try:
            self.win.destroy()
        except:
            pass
        try:
            self.root.after(50, self.root.destroy)
        except:
            pass

    def close(self):
        self._quit_all()

    def run(self):
        self.root.mainloop()
