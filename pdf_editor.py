import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox
import os
import platform
from pypdf import PdfReader, PdfWriter
from PIL import Image, ImageTk

# プレビュー機能のためにPyMuPDF (fitz) をインポート
try:
    import fitz  # PyMuPDF
except ImportError:
    messagebox.showerror(
        "ライブラリ不足",
        "プレビュー機能に必要な 'PyMuPDF' が見つかりません。\n"
        "コマンドプロンプト等で 'pip install PyMuPDF' を実行してください。"
    )
    import sys
    sys.exit()


# --- アプリケーション本体 ---
class PdfEditorApp(tk.Tk):
    """
    PDFの結合、分割、プレビューなどを行うためのデスクトップアプリケーション
    """
    def __init__(self):
        super().__init__()
        self.title("PDF・画像 編集ツール")
        self.geometry("1100x768")

        # --- スタイルの設定 ---
        self.setup_styles()

        # 状態を管理するリスト
        self.pages_data = []
        self.preview_image = None # PhotoImageオブジェクトを保持するため

        # UIの作成
        self.create_widgets()
        self.update_status("準備完了。PDFまたは画像ファイルを開いてください。")

    def setup_styles(self):
        """アプリケーションの見た目を設定する"""
        self.style = ttk.Style(self)
        
        # OSに合わせたフォント設定
        os_name = platform.system()
        if os_name == "Windows":
            self.font_name = "Yu Gothic UI"
            self.font_size = 9
        elif os_name == "Darwin": # macOS
            self.font_name = "Hiragino Sans"
            self.font_size = 11
        else: # Linuxなど
            self.font_name = "DejaVu Sans"
            self.font_size = 10
        
        # カラーパレット
        self.BG_COLOR = "#2e2e2e"
        self.FG_COLOR = "#cccccc"
        self.FRAME_BG_COLOR = "#3c3c3c"
        self.ACCENT_COLOR = "#007acc"
        self.LIST_BG_COLOR = "#252525"
        self.LIST_SELECT_BG_COLOR = self.ACCENT_COLOR

        self.style.theme_use('clam')
        
        # 全体の設定
        self.configure(background=self.BG_COLOR)
        self.style.configure('.',
            background=self.BG_COLOR,
            foreground=self.FG_COLOR,
            font=(self.font_name, self.font_size)
        )

        # フレームとラベルフレーム
        self.style.configure('TFrame', background=self.BG_COLOR)
        self.style.configure('TLabel',
            background=self.BG_COLOR,
            foreground=self.FG_COLOR
        )
        self.style.configure('TLabelFrame',
            background=self.BG_COLOR,
            bordercolor=self.FG_COLOR
        )
        self.style.configure('TLabelFrame.Label',
            background=self.BG_COLOR,
            foreground=self.FG_COLOR,
            font=(self.font_name, self.font_size, 'bold')
        )

        # ボタン
        self.style.configure('TButton',
            padding=6,
            relief='flat',
            background=self.FRAME_BG_COLOR,
            foreground=self.FG_COLOR,
            font=(self.font_name, self.font_size)
        )
        self.style.map('TButton',
            background=[('active', self.ACCENT_COLOR), ('pressed', self.ACCENT_COLOR)],
            foreground=[('active', 'white')]
        )

        # スクロールバー
        self.style.configure('Vertical.TScrollbar',
            background=self.FRAME_BG_COLOR,
            troughcolor=self.BG_COLOR,
            arrowcolor=self.FG_COLOR
        )
        self.style.map('Vertical.TScrollbar',
            background=[('active', self.ACCENT_COLOR)]
        )

    def create_widgets(self):
        """UIウィジェットを作成し、配置する"""
        # --- メインレイアウト (3ペイン) ---
        main_paned_window = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_paned_window.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # --- 左ペイン: ページ一覧 ---
        list_container = ttk.Frame(main_paned_window, width=300, style='TFrame')
        main_paned_window.add(list_container, weight=1)

        self.page_listbox = tk.Listbox(list_container,
            selectmode=tk.EXTENDED,
            background=self.LIST_BG_COLOR,
            foreground=self.FG_COLOR,
            selectbackground=self.LIST_SELECT_BG_COLOR,
            selectforeground='white',
            borderwidth=0,
            highlightthickness=1,
            highlightcolor=self.ACCENT_COLOR,
            font=(self.font_name, self.font_size)
        )
        self.page_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5), pady=5)
        self.page_listbox.bind('<<ListboxSelect>>', self.show_preview)

        list_scrollbar = ttk.Scrollbar(list_container, orient=tk.VERTICAL, command=self.page_listbox.yview, style='Vertical.TScrollbar')
        list_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
        self.page_listbox.config(yscrollcommand=list_scrollbar.set)

        # --- 中央ペイン: プレビュー ---
        preview_frame = ttk.Frame(main_paned_window, width=550)
        main_paned_window.add(preview_frame, weight=3)
        
        self.preview_label = ttk.Label(preview_frame, text="ページを選択すると\nここにプレビューが表示されます", anchor=tk.CENTER, relief=tk.SOLID, background=self.LIST_BG_COLOR, borderwidth=1)
        self.preview_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # --- 右ペイン: 操作ボタン ---
        controls_container = ttk.Frame(main_paned_window, width=250)
        main_paned_window.add(controls_container, weight=1)
        self.add_control_buttons(controls_container)

        # --- ステータスバー ---
        status_bar_frame = ttk.Frame(self, style='TFrame', height=25)
        status_bar_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=(0, 5))
        self.status_var = tk.StringVar()
        status_bar = ttk.Label(status_bar_frame, textvariable=self.status_var, anchor=tk.W)
        status_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def add_control_buttons(self, parent_frame):
        """操作ボタンをグループ化して配置する"""
        # ファイル操作
        file_ops_frame = ttk.LabelFrame(parent_frame, text="ファイル操作")
        file_ops_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(file_ops_frame, text="📂 開く", command=self.open_files).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(file_ops_frame, text="➕ 追加", command=self.add_files).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(file_ops_frame, text="💾 保存", command=self.save_as_pdf).pack(fill=tk.X, pady=4, padx=5)

        # ページ編集
        page_ops_frame = ttk.LabelFrame(parent_frame, text="ページ編集")
        page_ops_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(page_ops_frame, text="🔼 上へ", command=self.move_page_up).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(page_ops_frame, text="🔽 下へ", command=self.move_page_down).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(page_ops_frame, text="⟲ 左回転", command=lambda: self.rotate_pages(-90)).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(page_ops_frame, text="⟳ 右回転", command=lambda: self.rotate_pages(90)).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(page_ops_frame, text="🗑️ 削除", command=self.delete_pages).pack(fill=tk.X, pady=4, padx=5)

        # セキュリティ
        sec_ops_frame = ttk.LabelFrame(parent_frame, text="セキュリティ")
        sec_ops_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(sec_ops_frame, text="🔒 PW設定", command=self.save_with_password).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(sec_ops_frame, text="🔓 PW解除", command=self.remove_password).pack(fill=tk.X, pady=4, padx=5)

        # 高度な機能
        adv_ops_frame = ttk.LabelFrame(parent_frame, text="その他")
        adv_ops_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(adv_ops_frame, text="✨ 抽出", command=self.extract_pages).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(adv_ops_frame, text="✂️ 分割", command=self.split_pdf).pack(fill=tk.X, pady=4, padx=5)
        ttk.Button(adv_ops_frame, text="❌ クリア", command=self.clear_all).pack(fill=tk.X, pady=4, padx=5)

    def update_status(self, message):
        self.status_var.set(message)

    def update_page_listbox(self):
        self.page_listbox.delete(0, tk.END)
        for i, data in enumerate(self.pages_data):
            rotation_info = f" (回転: {data['rotation']}°)" if data['rotation'] != 0 else ""
            self.page_listbox.insert(tk.END, f"{i+1:03d}: {data['display_name']}{rotation_info}")
        self.update_status(f"{len(self.pages_data)} ページが読み込まれました。")
        self.clear_preview()

    def process_files(self, filepaths, clear_existing=False):
        if clear_existing: self.pages_data = []
        for path in filepaths:
            try:
                filename = os.path.basename(path)
                if path.lower().endswith('.pdf'):
                    reader = PdfReader(path)
                    password = None  # ⭐ 修正点: パスワードを保持する変数を初期化
                    if reader.is_encrypted:
                        password = simpledialog.askstring("パスワード入力", f"'{filename}'は保護されています。\nパスワードを入力してください:", show='*')
                        if not password or reader.decrypt(password) == 0:
                            messagebox.showerror("エラー", "パスワードが正しくないか、キャンセルされました。")
                            continue
                    for i, page in enumerate(reader.pages):
                        page_data = {
                            'source_path': path, 
                            'page_index': i, 
                            'is_image': False, 
                            'page_obj': page, 
                            'display_name': f"[{filename}] - ページ {i+1}", 
                            'rotation': 0,
                            'password': password  # ⭐ 修正点: 辞書にパスワードを追加
                        }
                        self.pages_data.append(page_data)
                elif path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff')):
                    with Image.open(path) as img:
                        if img.mode == 'RGBA': img = img.convert('RGB')
                        # 画像を直接PDFオブジェクトに変換するのではなく、一時ファイルを作成
                        # これは元のコードのロジックを踏襲
                        img_pdf_path = f"temp_{filename}.pdf" # 一時ファイル名
                        img.save(img_pdf_path, "PDF", resolution=100.0)
                        reader = PdfReader(img_pdf_path)
                        page_data = {
                            'source_path': path, # プレビュー用に元の画像パスを保持
                            'page_index': 0, 
                            'is_image': True, 
                            'page_obj': reader.pages[0], 
                            'display_name': f"[{filename}] - (画像)", 
                            'rotation': 0,
                            'password': None # ⭐ 修正点: 画像なのでパスワードはNone
                        }
                        self.pages_data.append(page_data)
                        os.remove(img_pdf_path) # 一時ファイルを削除
            except Exception as e:
                messagebox.showerror("エラー", f"ファイル '{os.path.basename(path)}' の読み込み中にエラーが発生しました:\n{e}")
        self.update_page_listbox()

    def show_preview(self, event=None):
        indices = self.page_listbox.curselection()
        if not indices:
            self.clear_preview()
            return
        
        selected_index = indices[0]
        data = self.pages_data[selected_index]
        try:
            pil_image = None
            if data['is_image']:
                pil_image = Image.open(data['source_path'])
            else:
                doc = fitz.open(data['source_path'])
                # ⭐ 修正点: ここからが復号化処理の追加部分
                if doc.is_encrypted:
                    # 保持しているパスワードで認証を試みる
                    password = data.get('password')
                    if password and doc.authenticate(password):
                        # 認証成功
                        pass
                    else:
                        # 認証失敗またはパスワードなし
                        self.preview_label.config(image='', text=f"プレビューのための\nパスワード認証に失敗しました。")
                        self.preview_image = None
                        doc.close()
                        return
                # ⭐ 修正点: ここまで
                page = doc.load_page(data['page_index'])
                pix = page.get_pixmap(dpi=150)
                pil_image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                doc.close()

            if pil_image:
                pil_image = pil_image.rotate(-data['rotation'], expand=True)
                preview_w = self.preview_label.winfo_width()
                preview_h = self.preview_label.winfo_height()
                if preview_w < 50 or preview_h < 50:
                    self.after(100, self.show_preview)
                    return
                pil_image.thumbnail((preview_w - 20, preview_h - 20), Image.Resampling.LANCZOS)
                self.preview_image = ImageTk.PhotoImage(pil_image)
                self.preview_label.config(image=self.preview_image, text="")
        except Exception as e:
            self.preview_label.config(image='', text=f"プレビューの生成中に\nエラーが発生しました:\n{e}")
            self.preview_image = None
    
    def clear_preview(self):
        self.preview_label.config(image='', text="ページを選択すると\nここにプレビューが表示されます")
        self.preview_image = None
    
    def open_files(self):
        filepaths = filedialog.askopenfilenames(title="PDFまたは画像ファイルを選択", filetypes=[("サポートするファイル", "*.pdf *.png *.jpg *.jpeg"), ("PDFファイル", "*.pdf"), ("画像ファイル", "*.png *.jpg *.jpeg")])
        if filepaths: self.process_files(filepaths, clear_existing=True)

    def add_files(self):
        filepaths = filedialog.askopenfilenames(title="追加するPDFまたは画像ファイルを選択", filetypes=[("サポートするファイル", "*.pdf *.png *.jpg *.jpeg"), ("PDFファイル", "*.pdf"), ("画像ファイル", "*.png *.jpg *.jpeg")])
        if filepaths: self.process_files(filepaths, clear_existing=False)

    def get_selected_indices(self):
        indices = self.page_listbox.curselection()
        if not indices:
            messagebox.showwarning("警告", "ページが選択されていません。")
            return None
        return sorted(list(indices))

    def move_page_up(self):
        indices = self.get_selected_indices()
        if not indices: return
        # 選択範囲が連続していなくても正しく動くように、インデックスを動かしてからデータも動かす
        for i in indices:
            if i > 0:
                self.pages_data.insert(i - 1, self.pages_data.pop(i))
        
        self.update_page_listbox()
        self.page_listbox.selection_clear(0, tk.END)
        for i in indices:
            if i > 0:
                self.page_listbox.selection_set(i - 1)
        self.page_listbox.event_generate("<<ListboxSelect>>")


    def move_page_down(self):
        indices = self.get_selected_indices()
        if not indices: return
        # 下から順に処理することでインデックスのズレを防ぐ
        for i in reversed(indices):
            if i < len(self.pages_data) - 1:
                self.pages_data.insert(i + 1, self.pages_data.pop(i))

        self.update_page_listbox()
        self.page_listbox.selection_clear(0, tk.END)
        for i in indices:
            if i < len(self.pages_data) - 1:
                self.page_listbox.selection_set(i + 1)
        self.page_listbox.event_generate("<<ListboxSelect>>")


    def rotate_pages(self, angle):
        indices = self.get_selected_indices()
        if not indices: return
        for i in indices: self.pages_data[i]['rotation'] = (self.pages_data[i]['rotation'] + angle) % 360
        self.update_page_listbox()
        for i in indices: self.page_listbox.selection_set(i)
        # プレビューを更新
        self.show_preview()

    def delete_pages(self):
        indices = self.get_selected_indices()
        if not indices: return
        if not messagebox.askyesno("確認", f"{len(indices)}ページを削除しますか？"): return
        # インデックスが大きい順に削除することで、リストのインデックスがずれるのを防ぐ
        for i in reversed(indices):
            del self.pages_data[i]
        self.update_page_listbox()

    def clear_all(self):
        if not self.pages_data: return
        if messagebox.askyesno("確認", "すべての編集内容をクリアしますか？"):
            self.pages_data = []
            self.update_page_listbox()

    def save_pdf_logic(self, page_data_list, filepath, password=None):
        writer = PdfWriter()
        for data in page_data_list:
            # 読み込み時に復号化済みのページオブジェクトを直接利用するため、
            # 再度ファイルを開いたりパスワードを入力したりする必要はない
            try:
                page = data['page_obj']
                # pypdfは元のページの回転を保持するため、差分だけ回転させるのではなく、
                # 最終的な回転角度を直接指定する
                # ただし、add_pageは元のページをクローンするので、page_obj自体の回転は変更されない
                # そのため、元の回転角度を考慮する必要があるが、pypdfのPageObjectは直接回転角度を取得する公式な方法がない
                # ここでは、元の回転は0と仮定し、我々が指定した回転を適用する
                # pypdfは内部で自動的にマージしてくれる
                page.rotate(data['rotation'])
                writer.add_page(page)
            except Exception as e:
                messagebox.showerror("エラー", f"ページの処理中にエラーが発生しました:\n{e}")
                return False

        if password:
            writer.encrypt(password)
        
        try:
            with open(filepath, "wb") as f:
                writer.write(f)
            return True
        except Exception as e:
            messagebox.showerror("保存エラー", f"ファイルの保存中にエラーが発生しました:\n{e}")
            return False

    def save_as_pdf(self):
        if not self.pages_data: messagebox.showwarning("警告", "保存するページがありません。"); return
        filepath = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDFファイル", "*.pdf")], title="名前を付けてPDFを保存")
        if not filepath: return
        if self.save_pdf_logic(self.pages_data, filepath):
            self.update_status(f"ファイルが正常に保存されました: {os.path.basename(filepath)}")
            messagebox.showinfo("成功", "PDFが正常に保存されました。")

    def save_with_password(self):
        if not self.pages_data: messagebox.showwarning("警告", "保存するページがありません。"); return
        password = simpledialog.askstring("パスワード設定", "PDFに設定するパスワードを入力してください:", show='*')
        if not password: self.update_status("パスワード設定をキャンセルしました。"); return
        filepath = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDFファイル", "*.pdf")], title="パスワードを付けて保存")
        if not filepath: return
        if self.save_pdf_logic(self.pages_data, filepath, password=password):
            self.update_status(f"パスワード付きPDFが保存されました: {os.path.basename(filepath)}")
            messagebox.showinfo("成功", "パスワード付きPDFが正常に保存されました。")

    def remove_password(self):
        input_path = filedialog.askopenfilename(title="パスワードを解除するPDFを選択", filetypes=[("PDFファイル", "*.pdf")])
        if not input_path: return
        try:
            reader_check = PdfReader(input_path)
            if not reader_check.is_encrypted:
                messagebox.showinfo("情報", "このファイルはパスワードで保護されていません。"); return
        except Exception as e: messagebox.showerror("エラー", f"ファイルの読み込み中にエラーが発生しました:\n{e}"); return
        
        password = simpledialog.askstring("パスワード入力", "現在のパスワードを入力してください:", show='*')
        if not password: return
        
        try:
            reader = PdfReader(input_path)
            if reader.decrypt(password) == 0:
                messagebox.showerror("エラー", "パスワードが正しくありません。"); return
            
            writer = PdfWriter()
            writer.clone_document_from_reader(reader)
            
            output_path = filedialog.asksaveasfilename(
                defaultextension=".pdf", 
                filetypes=[("PDFファイル", "*.pdf")], 
                title="パスワード解除後のPDFを保存", 
                initialfile=f"unlocked_{os.path.basename(input_path)}"
            )
            if not output_path: return
            
            with open(output_path, "wb") as f: writer.write(f)
            messagebox.showinfo("成功", "パスワードを解除したPDFを保存しました。")
            self.update_status("パスワードの解除が完了しました。")
        except Exception as e:
            messagebox.showerror("エラー", f"処理中にエラーが発生しました:\n{e}")

    def extract_pages(self):
        indices = self.get_selected_indices()
        if not indices: return
        filepath = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDFファイル", "*.pdf")], title="抽出したページを保存")
        if not filepath: return
        extracted_pages = [self.pages_data[i] for i in indices]
        if self.save_pdf_logic(extracted_pages, filepath):
            self.update_status(f"{len(extracted_pages)}ページが抽出・保存されました。")
            messagebox.showinfo("成功", "選択したページが正常に抽出されました。")

    def split_pdf(self):
        if not self.pages_data: messagebox.showwarning("警告", "分割するページがありません。"); return
        interval = simpledialog.askinteger("分割設定", "何ページごとにファイルを分割しますか？\n(例: 1 と入力すると1ページずつ分割)", minvalue=1)
        if not interval: return
        output_dir = filedialog.askdirectory(title="分割したファイルの保存先フォルダを選択")
        if not output_dir: return
        base_filename = simpledialog.askstring("ファイル名設定", "保存するファイル名の接頭辞を入力してください。", initialvalue="split_doc")
        if not base_filename: base_filename = "split_doc"
        
        page_count = len(self.pages_data)
        file_counter = 1
        try:
            for i in range(0, page_count, interval):
                chunk = self.pages_data[i:i+interval]
                output_filepath = os.path.join(output_dir, f"{base_filename}_{file_counter}.pdf")
                if self.save_pdf_logic(chunk, output_filepath):
                    file_counter += 1
                else:
                    messagebox.showerror("エラー", "分割処理中にエラーが発生したため、処理を中断しました。"); return
            messagebox.showinfo("成功", f"{file_counter - 1}個のファイルに分割されました。")
            self.update_status("ファイルの分割が完了しました。")
        except Exception as e: messagebox.showerror("分割エラー", f"分割処理中にエラーが発生しました:\n{e}")

# --- アプリケーションの実行 ---
if __name__ == "__main__":
    try:
        import pypdf
        from PIL import Image, ImageTk
    except ImportError as e:
        messagebox.showerror("ライブラリが不足しています", f"実行に必要なライブラリがインストールされていません。\nエラー: {e}\n\nコマンドプロンプトやターミナルで、以下のコマンドを実行してください:\npip install pypdf Pillow PyMuPDF")
    else:
        app = PdfEditorApp()
        app.mainloop()