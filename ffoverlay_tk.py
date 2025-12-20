import customtkinter as ctk
import tkinter as tk
import queue
import textwrap

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

PANEL_BG = "#F7F8FA"
CARD_BG = "#FFFFFF"
ACCENT = "#4A70A9"
ACCENT_SOFT = "#8FABD4"
TEXT = "#1B1B1B"
MUTED = "#6F7175"
ALERT = "#E95656"


class FloatingOverlay:
    def __init__(self, root, stop_event, width=980, height=620):
        self.root = root
        self.stop_event = stop_event
        self.width = width
        self.height = height
        self.queue = queue.Queue()
        self.slide_controller = None

        self.win = ctk.CTkToplevel(self.root)
        self.win.geometry(f"{width}x{height}+120+80")
        self.win.configure(fg_color=PANEL_BG)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)

        self.win.bind("<ButtonPress-1>", self._start_move)
        self.win.bind("<B1-Motion>", self._do_move)
        self.win.bind("<Escape>", self._quit_all)
        self.root.bind("<Escape>", self._quit_all)

        self._build_layout()
        self._poll_queue()


    def _build_layout(self):
        self.container = ctk.CTkFrame(self.win, fg_color=PANEL_BG, corner_radius=12)
        self.container.place(relx=0, rely=0, relwidth=1, relheight=1)

        # Top bar
        top_bar = ctk.CTkFrame(self.container, fg_color=PANEL_BG)
        top_bar.pack(fill="x", padx=12, pady=(8, 6))

        title = ctk.CTkLabel(
            top_bar,
            text="•  AI ASSISTANT",
            text_color=MUTED,
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        title.pack()

        self.lbl_current = ctk.CTkLabel(
            top_bar,
            text="Slide — / —",
            text_color=MUTED,
            font=ctk.CTkFont(size=11),
        )
        self.lbl_current.pack(pady=(2, 0))

        split = ctk.CTkFrame(self.container, fg_color=PANEL_BG)
        split.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        # Left panel
        left_w = int(self.width * 0.30)
        self.left_frame = ctk.CTkFrame(split, width=left_w, fg_color=CARD_BG, corner_radius=10)
        self.left_frame.pack(side="left", fill="y", padx=(0, 12), pady=6)
        self.left_frame.pack_propagate(False)

        ctk.CTkLabel(
            self.left_frame,
            text="LIVE TRANSCRIPT",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=ACCENT,
        ).pack(anchor="nw", padx=16, pady=(12, 6))

        self.current_text = ctk.CTkLabel(
            self.left_frame,
            text="",
            wraplength=left_w - 36,
            justify="left",
            text_color=TEXT,
            font=ctk.CTkFont(size=13),
        )
        self.current_text.pack(anchor="nw", padx=16, pady=(2, 10))

        self.current_sub = ctk.CTkLabel(
            self.left_frame,
            text="",
            wraplength=left_w - 36,
            justify="left",
            text_color=MUTED,
            font=ctk.CTkFont(size=11),
        )
        self.current_sub.pack(anchor="nw", padx=16, pady=(0, 10))

        divider = ctk.CTkFrame(split, width=1, fg_color="#E8E8EC")
        divider.pack(side="left", fill="y", pady=6)

        # Right panel
        self.right_frame = ctk.CTkFrame(split, fg_color=PANEL_BG)
        self.right_frame.pack(side="left", fill="both", expand=True, pady=6)

        header_row = ctk.CTkFrame(self.right_frame, fg_color=PANEL_BG)
        header_row.pack(fill="x", padx=6, pady=6)

        ctk.CTkLabel(
            header_row,
            text="Missed Content",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT,
        ).pack(side="left", padx=6)

        self.badge_var = tk.StringVar(value="0 Items")
        ctk.CTkLabel(
            header_row,
            textvariable=self.badge_var,
            fg_color=ALERT,
            text_color="white",
            corner_radius=20,
            width=90,
        ).pack(side="right", padx=12)

        self.cards_canvas = tk.Canvas(self.right_frame, bg=PANEL_BG, highlightthickness=0)
        self.cards_canvas.pack(side="left", fill="both", expand=True, padx=(6, 0))

        self.cards_scrollbar = ctk.CTkScrollbar(
            self.right_frame, orientation="vertical", command=self.cards_canvas.yview
        )
        self.cards_scrollbar.pack(side="right", fill="y", padx=(0, 6))

        self.cards_canvas.configure(yscrollcommand=self.cards_scrollbar.set)

        self.cards_inner = ctk.CTkFrame(self.cards_canvas, fg_color=PANEL_BG)
        self.cards_window = self.cards_canvas.create_window(
            (0, 0), window=self.cards_inner, anchor="nw"
        )

        self.cards_inner.bind("<Configure>", self._on_frame_configure)
        self.cards_canvas.bind("<Configure>", self._on_canvas_configure)

        self.missed_count = 0
        self.card_widgets = []

        self._build_controls()


    def _build_controls(self):
        ctrl = ctk.CTkFrame(self.container, fg_color=PANEL_BG)
        ctrl.place(relx=0.5, rely=0.92, anchor="s")

        self.btn_prev = ctk.CTkButton(ctrl, text="◀ Prev", width=90, command=self.on_prev_slide)
        self.btn_prev.pack(side="left", padx=6)

        self.mic_btn = ctk.CTkButton(
            ctrl, text="🎙", width=64, height=64, fg_color=ACCENT, corner_radius=36
        )
        self.mic_btn.pack(side="left", padx=8)

        self.btn_next = ctk.CTkButton(ctrl, text="Next ▶", width=90, command=self.on_next_slide)
        self.btn_next.pack(side="left", padx=6)


    def set_slide_controller(self, slide_controller):
        self.slide_controller = slide_controller
        self.update_slide_label()

    def on_next_slide(self):
        if self.slide_controller:
            self.slide_controller.next_slide()
            self.update_slide_label()

    def on_prev_slide(self):
        if self.slide_controller:
            self.slide_controller.prev_slide()
            self.update_slide_label()

    def update_slide_label(self):
        if not self.slide_controller:
            return
        self.lbl_current.configure(
            text=f"Slide {self.slide_controller.current_slide + 1} / "
                 f"{self.slide_controller.total_slides}"
        )

    def set_current(self, text):
        main, _, rest = text.partition("\n\n")
        self.current_text.configure(text=textwrap.fill(main.strip(), 60))
        self.current_sub.configure(
            text=textwrap.fill(rest.strip(), 50) if rest.strip() else ""
        )

    def display_missed(self, text):
        title, _, body = text.partition("\n\n")
        self.missed_count += 1

        card = ctk.CTkFrame(self.cards_inner, fg_color=CARD_BG, corner_radius=10)
        card.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(
            card, text=title.strip(), font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=12, pady=(8, 4))

        ctk.CTkLabel(
            card,
            text=body.strip() or title.strip(),
            wraplength=self.width - 420,
            justify="left",
            text_color=MUTED,
        ).pack(anchor="w", padx=12, pady=(0, 10))

        self.badge_var.set(f"{self.missed_count} Items")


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

    

    def _on_frame_configure(self, _):
        self.cards_canvas.configure(scrollregion=self.cards_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.cards_canvas.itemconfig(self.cards_window, width=event.width)

    def _start_move(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_move(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.win.geometry(f"+{x}+{y}")

    def set_current_async(self, text):
        self.queue.put(("current", text))

    def display_missed_async(self, text):
        self.queue.put(("missed", text))

    def _quit_all(self, event=None):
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

    def run(self):
        self.root.mainloop()
