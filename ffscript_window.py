# script_window.py
import customtkinter as ctk

PANEL_BG = "#F7F8FA"
CARD_BG = "#FFFFFF"
ACCENT = "#4A70A9"
TEXT = "#1B1B1B"
MUTED = "#6F7175"


class ScriptWindow:
    def __init__(self, root):
        self.root = root
        self.script_text = None

        # Window
        self.win = ctk.CTkToplevel(self.root)
        self.win.geometry("800x600+200+100")
        self.win.configure(fg_color=PANEL_BG)
        self.win.overrideredirect(True)

        # Drag support
        self.win.bind("<ButtonPress-1>", self._start_move)
        self.win.bind("<B1-Motion>", self._do_move)

        # ESC closes
        self.win.bind("<Escape>", lambda e: self.win.destroy())

        # Container
        container = ctk.CTkFrame(self.win, fg_color=PANEL_BG, corner_radius=0)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        title = ctk.CTkLabel(
            container,
            text="📄  Enter Your Presentation Script",
            text_color=ACCENT,
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title.pack(anchor="w", padx=6, pady=(0, 6))

        subtitle = ctk.CTkLabel(
            container,
            text="Paste or type your script below.",
            text_color=MUTED,
            font=ctk.CTkFont(size=13)
        )
        subtitle.pack(anchor="w", padx=6, pady=(0, 10))

        # Card
        card = ctk.CTkFrame(container, fg_color=CARD_BG, corner_radius=12)
        card.pack(fill="both", expand=True, padx=4, pady=(0, 10))

        # Textbox
        self.textbox = ctk.CTkTextbox(
            master=card,
            fg_color=CARD_BG,
            text_color=TEXT,
            font=ctk.CTkFont(size=14),
            wrap="word"
        )
        self.textbox.pack(fill="both", expand=True, padx=16, pady=16)

        # Button
        btn = ctk.CTkButton(
            container,
            text="Start Presentation",
            fg_color=ACCENT,
            hover_color="#3a5e90",
            text_color="white",
            height=48,
            corner_radius=12,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self._finish
        )
        btn.pack(fill="x", padx=6, pady=(10, 0))

    def _finish(self):
        text = self.textbox.get("1.0", "end").strip()
        if not text:
            return
        self.script_text = text
        self.win.destroy()


    def _start_move(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def _do_move(self, event):
        x = event.x_root - self._drag_start_x
        y = event.y_root - self._drag_start_y
        self.win.geometry(f"+{x}+{y}")
        

