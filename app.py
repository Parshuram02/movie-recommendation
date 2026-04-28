"""
Movie Recommendation Desktop Application
Features: GUI with search, recommendations, TMDB API integration for posters and synopsis
"""

import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import requests
from PIL import Image, ImageTk, ImageDraw, ImageFilter
from io import BytesIO
import threading
import os


# ============================================================================
# RECOMMENDATION ENGINE
# ============================================================================

class RecommendationEngine:
    def __init__(self, csv_path="movie_dataset.csv"):
        self.df = pd.read_csv(csv_path)
        self.features = ['keywords', 'cast', 'genres', 'director']
        for feature in self.features:
            self.df[feature] = self.df[feature].fillna('')
        self.df["combined_features"] = self.df.apply(
            lambda row: " ".join([row[f] for f in self.features]), axis=1
        )
        cv = CountVectorizer()
        count_matrix = cv.fit_transform(self.df["combined_features"])
        self.cosine_sim = cosine_similarity(count_matrix)

    def get_recommendations(self, movie_title, num=10):
        df_l = self.df.copy()
        df_l['title_lower'] = df_l['title'].str.lower()
        matches = df_l[df_l['title_lower'] == movie_title.lower()]
        if matches.empty:
            matches = df_l[df_l['title_lower'].str.contains(movie_title.lower(), case=False, na=False)]
        if matches.empty:
            return None, None
        idx = matches.index[0]
        original_title = self.df.loc[idx, 'title']
        sorted_movies = sorted(enumerate(self.cosine_sim[idx]), key=lambda x: x[1], reverse=True)
        recs = []
        for i, score in sorted_movies:
            if self.df.loc[i, 'title'].lower() != original_title.lower():
                recs.append({
                    'title': self.df.loc[i, 'title'],
                    'overview': self.df.loc[i, 'overview'],
                    'id': int(self.df.loc[i, 'id']),
                    'score': score
                })
                if len(recs) >= num:
                    break
        return original_title, recs

    def search_movies(self, query):
        matches = self.df[self.df['title'].str.contains(query, case=False, na=False)]
        return matches['title'].tolist()


# ============================================================================
# TMDB API CLIENT
# ============================================================================

class TMDBClient:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv('TMDB_API_KEY', 'YOUR_API_KEY_HERE')
        self.base_url = "https://api.themoviedb.org/3"
        self.image_base_url = "https://image.tmdb.org/t/p/w500"

    def search_movie(self, title):
        try:
            r = requests.get(f"{self.base_url}/search/movie",
                             params={'api_key': self.api_key, 'query': title}, timeout=5)
            if r.status_code == 200 and r.json().get('results'):
                return r.json()['results'][0]['id']
        except:
            pass
        return None

    def get_movie_details(self, movie_id):
        try:
            r = requests.get(f"{self.base_url}/movie/{movie_id}",
                             params={'api_key': self.api_key}, timeout=5)
            if r.status_code == 200:
                d = r.json()
                return {'poster_path': d.get('poster_path'),
                        'overview': d.get('overview', 'No synopsis available'),
                        'title': d.get('title')}
        except:
            pass
        return None

    def fetch_poster(self, movie_title):
        try:
            movie_id = self.search_movie(movie_title)
            if not movie_id:
                return None
            details = self.get_movie_details(movie_id)
            if not details or not details.get('poster_path'):
                return None
            r = requests.get(f"{self.image_base_url}{details['poster_path']}", timeout=5)
            if r.status_code == 200:
                return Image.open(BytesIO(r.content))
        except:
            pass
        return None


# ============================================================================
# COLOUR PALETTE & FONTS
# ============================================================================

PALETTE = {
    "bg_deep":    "#080B14",
    "bg_panel":   "#0D1220",
    "bg_card":    "#111827",
    "bg_input":   "#0A0F1C",
    "accent":     "#E8B24A",      # warm gold
    "accent2":    "#5ECBF5",      # ice blue
    "accent3":    "#F05D7A",      # coral
    "text_hi":    "#F0EDE4",
    "text_mid":   "#9FA8B8",
    "text_lo":    "#4A5568",
    "border":     "#1E2A3A",
    "rank_colors": ["#E8B24A","#5ECBF5","#F05D7A","#A78BFA",
                    "#34D399","#FB923C","#60A5FA","#F472B6",
                    "#4ADE80","#FCD34D"],
}

FONT_TITLE  = ("Georgia", 22, "bold")
FONT_HEAD   = ("Georgia", 14, "bold")
FONT_SUB    = ("Helvetica", 11)
FONT_BODY   = ("Helvetica", 10)
FONT_MONO   = ("Courier", 10)
FONT_BADGE  = ("Helvetica", 9, "bold")


# ============================================================================
# PLACEHOLDER POSTER GENERATOR
# ============================================================================

def make_placeholder_poster(title: str, size=(140, 210)) -> ImageTk.PhotoImage:
    img = Image.new("RGB", size, color="#111827")
    draw = ImageDraw.Draw(img)
    # gradient bars
    for y in range(size[1]):
        ratio = y / size[1]
        r = int(20 + ratio * 10)
        g = int(24 + ratio * 12)
        b = int(40 + ratio * 20)
        draw.line([(0, y), (size[0], y)], fill=(r, g, b))
    # film-strip dots
    dot_r = 6
    for x in [dot_r + 4, size[0] - dot_r - 4]:
        for y in range(dot_r + 8, size[1] - dot_r - 8, 22):
            draw.ellipse([x - dot_r, y - dot_r, x + dot_r, y + dot_r], fill="#1E2A3A")
    # title text (simple word wrap)
    words = title.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) < 14:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    total_h = len(lines) * 16
    y_start = (size[1] - total_h) // 2
    for i, line in enumerate(lines):
        tw = len(line) * 7
        draw.text(((size[0] - tw) // 2, y_start + i * 16), line, fill="#E8B24A")
    return ImageTk.PhotoImage(img)


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class MovieRecommendationApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CineSage — Movie Recommendations")
        self.root.geometry("1400x860")
        self.root.configure(bg=PALETTE["bg_deep"])
        self.root.minsize(1100, 700)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.rec_engine = RecommendationEngine()
        self.tmdb_client = TMDBClient()
        self.recommendations = []
        self._poster_cache = {}
        self._search_after_id = None

        self._build_ui()

    # ------------------------------------------------------------------
    # UI BUILD
    # ------------------------------------------------------------------

    def _build_ui(self):
        # ── Top bar ──────────────────────────────────────────────────
        top = tk.Frame(self.root, bg=PALETTE["bg_deep"], height=56)
        top.pack(fill="x", padx=0, pady=0)
        top.pack_propagate(False)

        tk.Label(top, text="CINESAGE", font=("Georgia", 20, "bold"),
                 bg=PALETTE["bg_deep"], fg=PALETTE["accent"]).pack(side="left", padx=20, pady=10)
        tk.Label(top, text="intelligent movie recommendations",
                 font=("Helvetica", 10), bg=PALETTE["bg_deep"], fg=PALETTE["text_lo"]).pack(side="left", pady=14)

        # divider
        tk.Frame(self.root, bg=PALETTE["border"], height=1).pack(fill="x")

        # ── Body ──────────────────────────────────────────────────────
        body = tk.Frame(self.root, bg=PALETTE["bg_deep"])
        body.pack(fill="both", expand=True, padx=14, pady=14)

        # Left sidebar
        left = tk.Frame(body, bg=PALETTE["bg_panel"], width=310)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)
        self._build_left(left)

        # Right content
        right = tk.Frame(body, bg=PALETTE["bg_deep"])
        right.pack(side="left", fill="both", expand=True)
        self._build_right(right)

    # ── LEFT PANEL ────────────────────────────────────────────────────

    def _build_left(self, parent):
        pad = dict(padx=14)

        # Search label
        tk.Label(parent, text="SEARCH", font=("Helvetica", 9, "bold"),
                 bg=PALETTE["bg_panel"], fg=PALETTE["text_lo"]).pack(anchor="w", pady=(16, 4), **pad)

        # Search entry
        entry_frame = tk.Frame(parent, bg=PALETTE["bg_input"],
                               highlightthickness=1, highlightbackground=PALETTE["border"])
        entry_frame.pack(fill="x", **pad)
        tk.Label(entry_frame, text="⌕", bg=PALETTE["bg_input"],
                 fg=PALETTE["accent"], font=("Helvetica", 14)).pack(side="left", padx=(8, 2))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._on_search_change)
        self.search_entry = tk.Entry(entry_frame, textvariable=self.search_var,
                                     bg=PALETTE["bg_input"], fg=PALETTE["text_hi"],
                                     insertbackground=PALETTE["accent"], relief="flat",
                                     font=("Helvetica", 12), bd=0)
        self.search_entry.pack(fill="x", ipady=10, padx=(2, 8))
        self.search_entry.bind("<Return>", lambda e: self._use_top_suggestion())

        # Suggestions label
        tk.Label(parent, text="SUGGESTIONS", font=("Helvetica", 9, "bold"),
                 bg=PALETTE["bg_panel"], fg=PALETTE["text_lo"]).pack(anchor="w", pady=(14, 4), **pad)

        # Suggestions listbox
        lb_frame = tk.Frame(parent, bg=PALETTE["bg_card"],
                            highlightthickness=1, highlightbackground=PALETTE["border"])
        lb_frame.pack(fill="x", **pad)
        self.suggestions_lb = tk.Listbox(
            lb_frame, height=7, bg=PALETTE["bg_card"], fg=PALETTE["text_mid"],
            selectbackground=PALETTE["border"], selectforeground=PALETTE["accent"],
            activestyle="none", relief="flat", bd=0, font=("Helvetica", 11),
            highlightthickness=0
        )
        self.suggestions_lb.pack(fill="x")
        self.suggestions_lb.bind("<<ListboxSelect>>", self._on_suggestion_select)
        self.suggestions_lb.bind("<Motion>", self._on_lb_hover)

        # Divider
        tk.Frame(parent, bg=PALETTE["border"], height=1).pack(fill="x", pady=(18, 0), **pad)

        # Selected movie section
        tk.Label(parent, text="NOW VIEWING", font=("Helvetica", 9, "bold"),
                 bg=PALETTE["bg_panel"], fg=PALETTE["text_lo"]).pack(anchor="w", pady=(14, 8), **pad)

        # Poster + title row
        poster_row = tk.Frame(parent, bg=PALETTE["bg_panel"])
        poster_row.pack(fill="x", **pad)

        self.poster_label = tk.Label(poster_row, bg=PALETTE["bg_card"],
                                     width=140, height=210, relief="flat",
                                     text="No movie\nselected", fg=PALETTE["text_lo"],
                                     font=("Helvetica", 10))
        self.poster_label.pack(side="left")

        meta_frame = tk.Frame(poster_row, bg=PALETTE["bg_panel"])
        meta_frame.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self.title_label = tk.Label(meta_frame, text="—", font=("Georgia", 13, "bold"),
                                    bg=PALETTE["bg_panel"], fg=PALETTE["text_hi"],
                                    wraplength=148, justify="left")
        self.title_label.pack(anchor="w")

        self.match_badge = tk.Label(meta_frame, text="", font=FONT_BADGE,
                                    bg=PALETTE["bg_panel"], fg=PALETTE["accent"])
        self.match_badge.pack(anchor="w", pady=(6, 0))

        # Synopsis
        tk.Label(parent, text="SYNOPSIS", font=("Helvetica", 9, "bold"),
                 bg=PALETTE["bg_panel"], fg=PALETTE["text_lo"]).pack(anchor="w", pady=(14, 4), **pad)

        syn_frame = tk.Frame(parent, bg=PALETTE["bg_card"],
                             highlightthickness=1, highlightbackground=PALETTE["border"])
        syn_frame.pack(fill="both", expand=True, **pad, pady=(0, 14))

        self.synopsis_text = tk.Text(syn_frame, wrap="word", bg=PALETTE["bg_card"],
                                      fg=PALETTE["text_mid"], relief="flat", bd=6,
                                      font=("Helvetica", 10), state="disabled",
                                      highlightthickness=0, spacing1=3, spacing3=3)
        self.synopsis_text.pack(fill="both", expand=True)

    # ── RIGHT PANEL ───────────────────────────────────────────────────

    def _build_right(self, parent):
        # Header row
        hdr = tk.Frame(parent, bg=PALETTE["bg_deep"])
        hdr.pack(fill="x", pady=(0, 12))
        tk.Label(hdr, text="RECOMMENDATIONS", font=("Georgia", 16, "bold"),
                 bg=PALETTE["bg_deep"], fg=PALETTE["text_hi"]).pack(side="left")
        self.rec_count_label = tk.Label(hdr, text="", font=FONT_BODY,
                                         bg=PALETTE["bg_deep"], fg=PALETTE["text_lo"])
        self.rec_count_label.pack(side="left", padx=12, pady=4)

        # Scrollable canvas
        canvas_frame = tk.Frame(parent, bg=PALETTE["bg_deep"])
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg=PALETTE["bg_deep"],
                                highlightthickness=0, bd=0)
        vscroll = ttk.Scrollbar(canvas_frame, orient="vertical",
                                command=self.canvas.yview)
        vscroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=vscroll.set)

        self.cards_frame = tk.Frame(self.canvas, bg=PALETTE["bg_deep"])
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.cards_frame, anchor="nw"
        )
        self.cards_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Empty state label
        self.empty_label = tk.Label(
            self.cards_frame,
            text="← Search for a movie to get recommendations",
            font=("Georgia", 14), bg=PALETTE["bg_deep"], fg=PALETTE["text_lo"]
        )
        self.empty_label.pack(pady=80)

    # ------------------------------------------------------------------
    # EVENTS
    # ------------------------------------------------------------------

    def _on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_search_change(self, *_):
        if self._search_after_id:
            self.root.after_cancel(self._search_after_id)
        self._search_after_id = self.root.after(120, self._update_suggestions)

    def _update_suggestions(self):
        query = self.search_var.get().strip()
        self.suggestions_lb.delete(0, tk.END)
        if len(query) >= 2:
            for s in self.rec_engine.search_movies(query)[:10]:
                self.suggestions_lb.insert(tk.END, f"  {s}")

    def _on_lb_hover(self, event):
        idx = self.suggestions_lb.nearest(event.y)
        self.suggestions_lb.selection_clear(0, tk.END)
        self.suggestions_lb.selection_set(idx)

    def _on_suggestion_select(self, event):
        sel = self.suggestions_lb.curselection()
        if sel:
            title = self.suggestions_lb.get(sel[0]).strip()
            self._load_movie(title)

    def _use_top_suggestion(self):
        if self.suggestions_lb.size() > 0:
            title = self.suggestions_lb.get(0).strip()
            self._load_movie(title)

    # ------------------------------------------------------------------
    # CORE LOGIC
    # ------------------------------------------------------------------

    def _load_movie(self, movie_title: str):
        original, recs = self.rec_engine.get_recommendations(movie_title)
        if not original:
            messagebox.showerror("Not Found", f"'{movie_title}' not found.")
            return

        self.recommendations = recs
        self.title_label.configure(text=original)
        self.match_badge.configure(text="")

        # Synopsis from dataset
        row = self.rec_engine.df[self.rec_engine.df['title'].str.lower() == original.lower()]
        overview = row['overview'].values[0] if not row.empty else "No synopsis available."
        self._set_synopsis(overview)

        # Poster (threaded)
        self._set_poster(None)
        threading.Thread(target=self._fetch_and_set_poster, args=(original,), daemon=True).start()

        self._render_cards()

    def _set_synopsis(self, text: str):
        self.synopsis_text.configure(state="normal")
        self.synopsis_text.delete("1.0", "end")
        self.synopsis_text.insert("1.0", text or "No synopsis available.")
        self.synopsis_text.configure(state="disabled")

    def _set_poster(self, pil_img):
        if pil_img is None:
            # placeholder
            ph = make_placeholder_poster("Loading…")
            self.poster_label.configure(image=ph, text="")
            self.poster_label._img_ref = ph
            return
        pil_img = pil_img.resize((140, 210), Image.LANCZOS)
        tk_img = ImageTk.PhotoImage(pil_img)
        self.poster_label.configure(image=tk_img, text="")
        self.poster_label._img_ref = tk_img

    def _fetch_and_set_poster(self, title: str):
        if title in self._poster_cache:
            img = self._poster_cache[title]
        else:
            img = self.tmdb_client.fetch_poster(title)
            self._poster_cache[title] = img
        self.root.after(0, lambda: self._set_poster(img))

    # ------------------------------------------------------------------
    # CARDS RENDER
    # ------------------------------------------------------------------

    def _render_cards(self):
        for w in self.cards_frame.winfo_children():
            w.destroy()

        if not self.recommendations:
            tk.Label(self.cards_frame, text="No recommendations found.",
                     bg=PALETTE["bg_deep"], fg=PALETTE["text_lo"],
                     font=FONT_SUB).pack(pady=40)
            return

        self.rec_count_label.configure(
            text=f"{len(self.recommendations)} movies found"
        )

        # 2-column grid of cards
        grid = tk.Frame(self.cards_frame, bg=PALETTE["bg_deep"])
        grid.pack(fill="both", expand=True, padx=4, pady=4)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        for i, rec in enumerate(self.recommendations):
            row, col = divmod(i, 2)
            card = self._make_card(grid, rec, i + 1)
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)

    def _make_card(self, parent, rec: dict, rank: int) -> tk.Frame:
        color = PALETTE["rank_colors"][(rank - 1) % len(PALETTE["rank_colors"])]

        card = tk.Frame(parent, bg=PALETTE["bg_card"],
                        highlightthickness=1, highlightbackground=PALETTE["border"])
        card.bind("<Enter>", lambda e, c=card: c.configure(highlightbackground=color))
        card.bind("<Leave>", lambda e, c=card: c.configure(highlightbackground=PALETTE["border"]))

        # Top accent strip
        strip = tk.Frame(card, bg=color, height=3)
        strip.pack(fill="x")

        inner = tk.Frame(card, bg=PALETTE["bg_card"])
        inner.pack(fill="both", expand=True, padx=14, pady=10)

        # Rank badge + title row
        top_row = tk.Frame(inner, bg=PALETTE["bg_card"])
        top_row.pack(fill="x")

        tk.Label(top_row, text=f"#{rank:02d}", font=("Courier", 11, "bold"),
                 bg=PALETTE["bg_card"], fg=color).pack(side="left")

        tk.Label(top_row, text=rec['title'], font=("Georgia", 12, "bold"),
                 bg=PALETTE["bg_card"], fg=PALETTE["text_hi"],
                 wraplength=260, justify="left").pack(side="left", padx=(10, 0))

        # Score bar
        bar_frame = tk.Frame(inner, bg=PALETTE["bg_card"])
        bar_frame.pack(fill="x", pady=(8, 0))

        pct = int(rec['score'] * 100)
        tk.Label(bar_frame, text=f"Match  {pct}%", font=FONT_BADGE,
                 bg=PALETTE["bg_card"], fg=color).pack(side="left")

        # Canvas bar
        bar_canvas = tk.Canvas(bar_frame, height=6, bg=PALETTE["bg_input"],
                               highlightthickness=0, bd=0)
        bar_canvas.pack(side="left", fill="x", expand=True, padx=(10, 0), pady=4)
        bar_canvas.update_idletasks()
        bar_canvas.bind("<Configure>",
                        lambda e, bc=bar_canvas, s=rec['score'], c=color:
                        self._draw_bar(bc, s, c))

        # Synopsis
        overview = (rec['overview'] or "")[:180] + ("…" if len(rec['overview'] or "") > 180 else "")
        tk.Label(inner, text=overview, font=FONT_BODY, bg=PALETTE["bg_card"],
                 fg=PALETTE["text_mid"], wraplength=320, justify="left").pack(
            anchor="w", pady=(8, 0))

        return card

    @staticmethod
    def _draw_bar(canvas: tk.Canvas, score: float, color: str):
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        canvas.delete("all")
        canvas.create_rectangle(0, 0, w, h, fill=PALETTE["bg_input"], outline="")
        canvas.create_rectangle(0, 0, int(w * score), h, fill=color, outline="")


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = MovieRecommendationApp(root)
    root.mainloop()