import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading, requests, io, random
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
import api_handler, data_manager

# 圖表顯示中文設定
plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei']
plt.rcParams['axes.unicode_minus'] = False

class ScrollableFrame(tk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        self.canvas = tk.Canvas(self, bg="#121212", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scroll_window = tk.Frame(self.canvas, bg="#121212")
        self.scroll_window.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_window, anchor="nw")
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

class CinemaManager:
    def __init__(self, root):
        self.root = root
        self.root.title("🎬 Cinemathèque Ultra Pro - 111534202 林政寬")
        self.root.geometry("1500x950")
        self.root.configure(bg="#0A0A0A")

        self.image_refs = {}
        self.full_collection = data_manager.load_data()
        if not self.full_collection:
            self.full_collection = api_handler.fetch_bulk_data(pages=2)
            data_manager.save_data(self.full_collection)
        
        # 配色與字體
        self.color_bg = "#0A0A0A"
        self.color_card = "#121212"
        self.color_accent = "#D4AF37" # 香檳金，報告時質感更好
        self.font_main = ("微軟正黑體", 14)
        self.font_title = ("微軟正黑體", 32, "bold")

        self.setup_ui()
        self.refresh_display()

    def setup_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        # 讓表格看起來像專業軟體
        style.configure("Treeview", background=self.color_card, foreground="white", fieldbackground=self.color_card, 
                        rowheight=45, font=("微軟正黑體", 13))
        style.map("Treeview", background=[('selected', '#2C2C2C')])
        style.configure("Treeview.Heading", font=("微軟正黑體", 15, "bold"), background="#333", foreground="white")

        self.root.columnconfigure(0, weight=1); self.root.rowconfigure(1, weight=1)

        # 頂部導航
        nav = tk.Frame(self.root, bg=self.color_bg, padx=20, pady=25)
        nav.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(nav, text="我的影視百科", font=self.font_title, fg=self.color_accent, bg=self.color_bg).pack(side=tk.LEFT)
        
        btn_box = tk.Frame(nav, bg=self.color_bg)
        btn_box.pack(side=tk.RIGHT)
        for t, c, b, f in [("📊 數據圖表", self.on_analysis, "#222", "white"), 
                          ("🎲 隨機推薦", self.on_lucky, "#222", "white"),
                          ("📥 匯出 CSV", self.on_export, "#222", "white"),
                          ("➕ 新增作品", self.on_add, self.color_accent, "black")]:
            tk.Button(btn_box, text=t, command=c, bg=b, fg=f, cursor="hand2",
                      font=("微軟正黑體", 12, "bold"), relief="flat", padx=18, pady=8).pack(side=tk.LEFT, padx=5)

        # 左側區
        left_panel = tk.Frame(self.root, bg=self.color_bg, padx=20)
        left_panel.grid(row=1, column=0, sticky="nsew")
        left_panel.columnconfigure(0, weight=1); left_panel.rowconfigure(1, weight=1)

        filter_bar = tk.Frame(left_panel, bg=self.color_bg)
        filter_bar.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        
        tk.Label(filter_bar, text="🔍 搜尋:", fg="#888", bg=self.color_bg, font=self.font_main).pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.refresh_display())
        tk.Entry(filter_bar, textvariable=self.search_var, bg="#222", fg="white", font=self.font_main, width=20, borderwidth=0).pack(side=tk.LEFT, padx=10)
        
        self.genre_combo = ttk.Combobox(filter_bar, state="readonly", width=12, font=self.font_main)
        self.genre_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_display())
        self.genre_combo.pack(side=tk.LEFT, padx=10)

        self.tree = ttk.Treeview(left_panel, columns=("fav", "title", "genre", "year", "rate"), show="headings")
        self.tree.heading("fav", text="❤️"); self.tree.column("fav", width=50, anchor="center")
        self.tree.heading("title", text="作品名稱"); self.tree.column("title", width=400)
        self.tree.heading("genre", text="類型"); self.tree.column("genre", width=120, anchor="center")
        self.tree.heading("year", text="年份"); self.tree.column("year", width=100, anchor="center")
        self.tree.heading("rate", text="評分 (官/我)"); self.tree.column("rate", width=150, anchor="center")
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # 右側詳情區
        self.detail_pane = ScrollableFrame(self.root, width=580)
        self.detail_pane.grid(row=1, column=1, sticky="nsew")
        ui = self.detail_pane.scroll_window

        self.poster_lab = tk.Label(ui, bg=self.color_card)
        self.poster_lab.pack(pady=30)
        self.title_lab = tk.Label(ui, text="請選取作品", font=("微軟正黑體", 26, "bold"), fg="white", bg=self.color_card, wraplength=480)
        self.title_lab.pack()
        self.meta_lab = tk.Label(ui, text="", fg=self.color_accent, bg=self.color_card, font=self.font_main)
        self.meta_lab.pack(pady=10)

        # 功能按鈕
        self.rate_btn = tk.Button(ui, text="⭐ 撰寫個人評分", command=self.on_rate, bg="#BB86FC", font=("微軟正黑體", 15, "bold"), pady=12)
        self.rate_btn.pack(fill=tk.X, padx=60, pady=5)
        self.fav_btn = tk.Button(ui, text="🤍 標記最愛", command=self.on_fav, bg="#333", fg="white", font=("微軟正黑體", 13, "bold"), pady=8)
        self.fav_btn.pack(fill=tk.X, padx=60)

        # 劇情簡介
        tk.Label(ui, text="STORYLINE / 劇情簡介", font=("微軟正黑體", 16, "bold"), fg="#666", bg=self.color_card).pack(anchor="w", padx=55, pady=(30, 5))
        self.desc_txt = tk.Text(ui, bg=self.color_card, fg="#BBB", font=("微軟正黑體", 13), wrap=tk.WORD, 
                                height=10, borderwidth=0, highlightthickness=0, padx=10, spacing1=5)
        self.desc_txt.pack(fill=tk.X, expand=True, padx=55, pady=10)
        self.desc_txt.config(state=tk.DISABLED)

        tk.Button(ui, text="移除此作品", command=self.on_delete, bg=self.color_card, fg="#444", relief="flat", font=("微軟正黑體", 10)).pack(pady=40)

        # 底部狀態列 (報告亮點：顯示目前載入數量)
        self.status_bar = tk.Label(self.root, text="就緒", bd=1, relief=tk.SUNKEN, anchor=tk.W, bg="#111", fg="#555", padx=10)
        self.status_bar.grid(row=2, column=0, columnspan=2, sticky="ew")

    def update_genre_filter_list(self):
        current_genres = sorted(list(set(m['genre'] for m in self.full_collection)))
        self.genre_combo['values'] = ["全部類型"] + current_genres
        if not self.genre_combo.get(): self.genre_combo.current(0)

    def refresh_display(self):
        self.update_genre_filter_list()
        q = self.search_var.get().lower()
        g_filter = self.genre_combo.get()
        self.display_data = [m for m in self.full_collection if (q in m['title'].lower()) and (g_filter == "全部類型" or m['genre'] == g_filter)]
        self.tree.delete(*self.tree.get_children())
        for m in self.display_data:
            f = "❤️" if m.get('favorite') else ""
            self.tree.insert("", "end", values=(f, m['title'], m['genre'], m['year'], f"{m['api_rating']} / {m['user_rating']}"))
        self.status_bar.config(text=f"📊 目前顯示: {len(self.display_data)} 筆作品 | 總收藏: {len(self.full_collection)} 筆")

    def on_select(self, event):
        sel = self.tree.selection()
        if not sel: return
        movie = self.display_data[self.tree.index(sel[0])]
        self.title_lab.config(text=movie['title'])
        self.meta_lab.config(text=f"{movie['genre']}  •  {movie['year']}  •  TMDB 🌟 {movie['api_rating']}")
        
        self.desc_txt.config(state=tk.NORMAL)
        self.desc_txt.delete(1.0, tk.END)
        self.desc_txt.insert(tk.END, movie['overview'] if movie['overview'] else "暫無劇情簡介。")
        self.desc_txt.config(state=tk.DISABLED)

        self.fav_btn.config(text="❤️ 已加入最愛" if movie.get('favorite') else "🤍 標記最愛", bg="#444" if movie.get('favorite') else "#333")
        if movie['poster_url']: threading.Thread(target=self.load_img, args=(movie['poster_url'],), daemon=True).start()

    def load_img(self, url):
        try:
            r = requests.get(url, timeout=5)
            img = Image.open(io.BytesIO(r.content)).resize((340, 480), Image.Resampling.LANCZOS)
            tk_img = ImageTk.PhotoImage(img)
            self.image_refs[url] = tk_img
            self.root.after(0, lambda: self.poster_lab.config(image=tk_img))
        except: pass

    def on_rate(self):
        sel = self.tree.selection()
        if not sel: return
        idx = self.tree.index(sel[0])
        movie = self.display_data[idx]
        s = simpledialog.askfloat("評分系統", f"為《{movie['title']}》評分 (0-10):", minvalue=0, maxvalue=10)
        if s is not None:
            for m in self.full_collection:
                if m['title'] == movie['title']: m['user_rating'] = round(s, 1)
            data_manager.save_data(self.full_collection)
            self.refresh_display()
            children = self.tree.get_children()
            if idx < len(children):
                self.tree.selection_set(children[idx])
                self.on_select(None)

    def on_fav(self):
        sel = self.tree.selection()
        if not sel: return
        idx = self.tree.index(sel[0])
        movie = self.display_data[idx]
        for m in self.full_collection:
            if m['title'] == movie['title']: m['favorite'] = not m.get('favorite')
        data_manager.save_data(self.full_collection)
        self.refresh_display()
        children = self.tree.get_children()
        if idx < len(children):
            self.tree.selection_set(children[idx])
            self.on_select(None)

    def on_add(self):
        t = simpledialog.askstring("新增作品", "請輸入完整的電影或影集名稱：")
        if not t: return
        self.status_bar.config(text="🔍 正在搜尋中，請稍候...")
        movie = api_handler.search_one(t)
        if movie:
            if any(m['title'] == movie['title'] for m in self.full_collection):
                messagebox.showinfo("提示", "此作品已在收藏中。")
            else:
                self.full_collection.insert(0, movie)
                data_manager.save_data(self.full_collection)
                self.refresh_display()
                messagebox.showinfo("成功", f"《{movie['title']}》已成功加入！")
        else:
            messagebox.showerror("失敗", "找不到該作品，請檢查名稱是否正確。")
        self.refresh_display()

    def on_analysis(self):
        if not self.display_data: return
        gs = [m['genre'] for m in self.display_data]
        counts = {g: gs.count(g) for g in set(gs)}
        plt.figure(figsize=(7, 6), facecolor="#161616")
        plt.pie(counts.values(), labels=counts.keys(), autopct='%1.1f%%', 
                textprops={'color':"w", 'fontsize': 12}, startangle=140)
        plt.title("我的收藏類型分佈統計", color=self.color_accent, fontsize=16, pad=20)
        plt.show()

    def on_lucky(self):
        if self.full_collection:
            m = random.choice(self.full_collection)
            messagebox.showinfo("🎲 隨機推薦", f"今天適合觀賞：\n\n《{m['title']}》\n類型：{m['genre']}")

    def on_export(self):
        if data_manager.export_csv(self.full_collection):
            messagebox.showinfo("匯出成功", "已成功導出全量資料至 CSV 檔案。")

    def on_delete(self):
        sel = self.tree.selection()
        if not sel: return
        movie = self.display_data[self.tree.index(sel[0])]
        if messagebox.askyesno("確認刪除", f"確定要從收藏中移除《{movie['title']}》嗎？"):
            self.full_collection = [i for i in self.full_collection if i['title'] != movie['title']]
            data_manager.save_data(self.full_collection)
            self.refresh_display()

if __name__ == "__main__":
    root = tk.Tk()
    app = CinemaManager(root)
    root.mainloop()