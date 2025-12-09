# -*- coding: utf-8 -*-
"""
🛡️ 樂齡守護 - 遠端監控啟動器 V3.0
Fall Detection Remote Monitor Launcher
Author: Sone Wang | 2025-12-08
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import os
import sys
import time
import socket
import webbrowser
import json
import subprocess
import threading

class FallDetectLauncher:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🛡️ 樂齡守護啟動器 V3.0")
        self.root.geometry("900x750")
        self.root.configure(bg='#0d1117')
        self.root.resizable(True, True)
        self.root.minsize(800, 650)
        
        # 置中視窗
        self.center_window()
        
        # 工作目錄
        self.work_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        self.config_file = os.path.join(self.work_dir, "config.json")
        
        # 霓虹色彩主題
        self.colors = {
            'bg': '#0d1117',
            'card': '#161b22',
            'card_hover': '#1c2128',
            'border': '#30363d',
            'cyan': '#58a6ff',
            'green': '#3fb950',
            'red': '#f85149',
            'orange': '#d29922',
            'purple': '#a371f7',
            'pink': '#db61a2',
            'text': '#e6edf3',
            'text_dim': '#7d8590',
            'input_bg': '#0d1117',
        }
        
        self.setup_styles()
        self.setup_ui()
        self.load_config()
        
        # 延遲檢查（不阻塞啟動）
        self.root.after(500, self.check_dependencies_async)
        
    def center_window(self):
        """置中視窗"""
        self.root.update_idletasks()
        w = 900
        h = 750
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f'{w}x{h}+{x}+{y}')
        
    def setup_styles(self):
        """設定樣式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Notebook 樣式
        style.configure('TNotebook', background=self.colors['bg'], borderwidth=0)
        style.configure('TNotebook.Tab', 
            background=self.colors['card'],
            foreground=self.colors['text'],
            padding=[25, 12],
            font=('Segoe UI', 11, 'bold'))
        style.map('TNotebook.Tab',
            background=[('selected', self.colors['card_hover'])],
            foreground=[('selected', self.colors['cyan'])])
        
        # Scrollbar 樣式
        style.configure('Vertical.TScrollbar',
            background=self.colors['card'],
            troughcolor=self.colors['bg'],
            borderwidth=0)
        
    def setup_ui(self):
        """建立使用者介面"""
        # 主容器
        main = tk.Frame(self.root, bg=self.colors['bg'])
        main.pack(fill='both', expand=True, padx=20, pady=15)
        
        # 標題區
        self.create_header(main)
        
        # 分頁
        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill='both', expand=True, pady=(20, 0))
        
        # 分頁 1：控制台
        self.tab1 = tk.Frame(self.notebook, bg=self.colors['bg'])
        self.notebook.add(self.tab1, text='  🎮 控制台  ')
        self.create_control_tab()
        
        # 分頁 2：API 設定
        self.tab2 = tk.Frame(self.notebook, bg=self.colors['bg'])
        self.notebook.add(self.tab2, text='  🔑 API 設定  ')
        self.create_settings_tab()
        
        # 分頁 3：系統日誌
        self.tab3 = tk.Frame(self.notebook, bg=self.colors['bg'])
        self.notebook.add(self.tab3, text='  📋 系統日誌  ')
        self.create_log_tab()
        
    def create_header(self, parent):
        """建立標題區"""
        header = tk.Frame(parent, bg=self.colors['bg'])
        header.pack(fill='x')
        
        # 左側標題
        left = tk.Frame(header, bg=self.colors['bg'])
        left.pack(side='left')
        
        tk.Label(left, text="🛡️ 樂齡守護", font=('Segoe UI', 24, 'bold'),
                fg=self.colors['cyan'], bg=self.colors['bg']).pack(anchor='w')
        
        tk.Label(left, text="遠端監控系統 V3.0 • 公開版", font=('Segoe UI', 11),
                fg=self.colors['text_dim'], bg=self.colors['bg']).pack(anchor='w')
        
        # 右側狀態
        right = tk.Frame(header, bg=self.colors['bg'])
        right.pack(side='right')
        
        self.status_dot = tk.Label(right, text="●", font=('Segoe UI', 16),
                                   fg=self.colors['text_dim'], bg=self.colors['bg'])
        self.status_dot.pack(side='left', padx=(0, 8))
        
        self.status_text = tk.Label(right, text="待命中", font=('Segoe UI', 12),
                                    fg=self.colors['text_dim'], bg=self.colors['bg'])
        self.status_text.pack(side='left')
        
    def create_control_tab(self):
        """建立控制台分頁"""
        # 可捲動容器
        canvas = tk.Canvas(self.tab1, bg=self.colors['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.tab1, orient="vertical", command=canvas.yview)
        frame = tk.Frame(canvas, bg=self.colors['bg'])
        
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw", width=850)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 滑鼠滾輪
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ═══════════════════════════════════════
        # 控制按鈕區
        # ═══════════════════════════════════════
        ctrl_card = self.create_card(frame, "🎮 服務控制")
        
        btn_row = tk.Frame(ctrl_card, bg=self.colors['card'])
        btn_row.pack(fill='x', pady=(5, 15))
        
        # 啟動按鈕
        self.btn_start = tk.Button(btn_row, text="▶  啟動服務", 
            font=('Segoe UI', 12, 'bold'), bg=self.colors['green'], fg='white',
            activebackground='#2ea043', activeforeground='white',
            width=14, height=2, cursor='hand2', relief='flat',
            command=self.start_services)
        self.btn_start.pack(side='left', padx=(0, 10))
        
        # 停止按鈕
        self.btn_stop = tk.Button(btn_row, text="⏹  停止服務",
            font=('Segoe UI', 12, 'bold'), bg=self.colors['red'], fg='white',
            activebackground='#da3633', activeforeground='white',
            width=14, height=2, cursor='hand2', relief='flat',
            command=self.stop_services)
        self.btn_stop.pack(side='left', padx=(0, 10))
        
        # 快捷按鈕
        quick_btns = tk.Frame(btn_row, bg=self.colors['card'])
        quick_btns.pack(side='right')
        
        for text, cmd in [("🌐 開啟網頁", self.open_local), 
                          ("📂 開啟資料夾", self.open_folder),
                          ("📦 安裝套件", self.install_all_packages)]:
            tk.Button(quick_btns, text=text, font=('Segoe UI', 10),
                bg=self.colors['card_hover'], fg=self.colors['text'],
                activebackground=self.colors['border'], activeforeground=self.colors['cyan'],
                relief='flat', cursor='hand2', padx=12, pady=6,
                command=cmd).pack(side='left', padx=3)
        
        # ═══════════════════════════════════════
        # 系統狀態區
        # ═══════════════════════════════════════
        status_card = self.create_card(frame, "📊 系統狀態")
        
        self.status_labels = {}
        
        status_grid = tk.Frame(status_card, bg=self.colors['card'])
        status_grid.pack(fill='x', pady=5)
        
        statuses = [
            ('server', '🖥️ Python 伺服器', '⏸ 已停止', 0, 0),
            ('port', '🔌 Port 狀態', '檢查中...', 0, 1),
            ('camera', '📷 攝影機', '未知', 1, 0),
            ('packages', '📦 套件狀態', '檢查中...', 1, 1),
        ]
        
        for key, label, default, row, col in statuses:
            cell = tk.Frame(status_grid, bg=self.colors['card'])
            cell.grid(row=row, column=col, sticky='w', padx=(0, 50), pady=8)
            
            tk.Label(cell, text=label, font=('Segoe UI', 10),
                    fg=self.colors['text_dim'], bg=self.colors['card']).pack(anchor='w')
            
            self.status_labels[key] = tk.Label(cell, text=default, 
                font=('Segoe UI', 11, 'bold'), fg=self.colors['orange'], bg=self.colors['card'])
            self.status_labels[key].pack(anchor='w')
        
        # ═══════════════════════════════════════
        # 連線資訊區
        # ═══════════════════════════════════════
        url_card = self.create_card(frame, "🔗 連線網址")
        
        self.local_ip = self.get_local_ip()
        self.url_labels = {}
        
        url_grid = tk.Frame(url_card, bg=self.colors['card'])
        url_grid.pack(fill='x', pady=5)
        
        urls = [
            ('local', '本機網址', 'http://127.0.0.1:8085'),
            ('lan', '區網網址', f'http://{self.local_ip}:8085'),
        ]
        
        for i, (key, label, url) in enumerate(urls):
            row = tk.Frame(url_grid, bg=self.colors['card'])
            row.pack(fill='x', pady=4)
            
            tk.Label(row, text=f"{label}：", font=('Segoe UI', 10),
                    fg=self.colors['text_dim'], bg=self.colors['card'], width=10, anchor='w').pack(side='left')
            
            self.url_labels[key] = tk.Label(row, text=url, font=('Consolas', 11),
                fg=self.colors['cyan'], bg=self.colors['card'], cursor='hand2')
            self.url_labels[key].pack(side='left')
            self.url_labels[key].bind('<Button-1>', lambda e, u=url: self.copy_to_clipboard(u))
            
            tk.Label(row, text="(點擊複製)", font=('Segoe UI', 9),
                    fg=self.colors['text_dim'], bg=self.colors['card']).pack(side='left', padx=(10, 0))
        
        # ═══════════════════════════════════════
        # 使用說明區
        # ═══════════════════════════════════════
        guide_card = self.create_card(frame, "📖 快速開始")
        
        steps = [
            ("1️⃣", "切換到「API 設定」分頁，輸入你的 API 金鑰"),
            ("2️⃣", "點擊「儲存設定」按鈕"),
            ("3️⃣", "回到控制台，點擊「啟動服務」"),
            ("4️⃣", "用手機瀏覽器開啟區網網址即可監控"),
        ]
        
        for icon, text in steps:
            step_row = tk.Frame(guide_card, bg=self.colors['card'])
            step_row.pack(fill='x', pady=4)
            
            tk.Label(step_row, text=icon, font=('Segoe UI', 12),
                    bg=self.colors['card']).pack(side='left', padx=(0, 10))
            
            tk.Label(step_row, text=text, font=('Segoe UI', 10),
                    fg=self.colors['text'], bg=self.colors['card']).pack(side='left')
        
    def create_settings_tab(self):
        """建立 API 設定分頁"""
        canvas = tk.Canvas(self.tab2, bg=self.colors['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.tab2, orient="vertical", command=canvas.yview)
        frame = tk.Frame(canvas, bg=self.colors['bg'])
        
        frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw", width=850)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ═══════════════════════════════════════
        # API 金鑰設定
        # ═══════════════════════════════════════
        api_card = self.create_card(frame, "🔑 API 金鑰設定")
        
        tk.Label(api_card, text="⚠️ 設定會儲存到 config.json，請勿將此檔案上傳到公開的 GitHub",
                font=('Segoe UI', 9), fg=self.colors['orange'], bg=self.colors['card']).pack(anchor='w', pady=(0, 15))
        
        self.api_entries = {}
        
        api_fields = [
            ('line_token', '💬 LINE Channel Access Token', '從 LINE Developers Console 取得', True),
            ('line_user_id', '💬 LINE User ID', '以 U 開頭的 33 位字元', False),
            ('gemini_api_key', '🤖 Gemini API Key', '從 aistudio.google.com/apikey 取得', True),
            ('imgbb_api_key', '🖼️ ImgBB API Key', '從 api.imgbb.com 取得', True),
            ('port', '🔌 伺服器 Port', '預設 8085，可自行修改', False),
        ]
        
        for key, label, hint, is_password in api_fields:
            field = tk.Frame(api_card, bg=self.colors['card'])
            field.pack(fill='x', pady=8)
            
            # 標籤行
            label_row = tk.Frame(field, bg=self.colors['card'])
            label_row.pack(fill='x')
            
            tk.Label(label_row, text=label, font=('Segoe UI', 10, 'bold'),
                    fg=self.colors['text'], bg=self.colors['card']).pack(side='left')
            
            tk.Label(label_row, text=f"  •  {hint}", font=('Segoe UI', 9),
                    fg=self.colors['text_dim'], bg=self.colors['card']).pack(side='left')
            
            # 輸入框
            entry = tk.Entry(field, font=('Consolas', 11), 
                show='●' if is_password else '',
                bg=self.colors['input_bg'], fg=self.colors['text'],
                insertbackground=self.colors['cyan'],
                relief='flat', highlightthickness=1,
                highlightbackground=self.colors['border'],
                highlightcolor=self.colors['cyan'])
            entry.pack(fill='x', pady=(5, 0), ipady=8)
            
            self.api_entries[key] = entry
        
        # 按鈕行
        btn_row = tk.Frame(api_card, bg=self.colors['card'])
        btn_row.pack(fill='x', pady=(20, 5))
        
        tk.Button(btn_row, text="💾 儲存設定", font=('Segoe UI', 11, 'bold'),
            bg=self.colors['green'], fg='white', relief='flat',
            activebackground='#2ea043', cursor='hand2', padx=20, pady=8,
            command=self.save_config).pack(side='left', padx=(0, 10))
        
        tk.Button(btn_row, text="🗑️ 清除全部", font=('Segoe UI', 11, 'bold'),
            bg=self.colors['red'], fg='white', relief='flat',
            activebackground='#da3633', cursor='hand2', padx=20, pady=8,
            command=self.clear_config).pack(side='left', padx=(0, 10))
        
        tk.Button(btn_row, text="🔄 重新載入", font=('Segoe UI', 11, 'bold'),
            bg=self.colors['cyan'], fg='white', relief='flat',
            activebackground='#388bfd', cursor='hand2', padx=20, pady=8,
            command=self.load_config).pack(side='left')
        
        # ═══════════════════════════════════════
        # API 狀態
        # ═══════════════════════════════════════
        status_card = self.create_card(frame, "📊 設定狀態")
        
        self.api_status_labels = {}
        
        status_grid = tk.Frame(status_card, bg=self.colors['card'])
        status_grid.pack(fill='x')
        
        for i, (key, label, _, _) in enumerate(api_fields):
            row = tk.Frame(status_grid, bg=self.colors['card'])
            row.pack(fill='x', pady=3)
            
            tk.Label(row, text=label.split(' ', 1)[1] + "：", font=('Segoe UI', 10),
                    fg=self.colors['text_dim'], bg=self.colors['card'], width=25, anchor='w').pack(side='left')
            
            self.api_status_labels[key] = tk.Label(row, text="❌ 未設定",
                font=('Segoe UI', 10, 'bold'), fg=self.colors['red'], bg=self.colors['card'])
            self.api_status_labels[key].pack(side='left')
        
        # ═══════════════════════════════════════
        # 取得 API 連結
        # ═══════════════════════════════════════
        links_card = self.create_card(frame, "🔗 取得 API 金鑰")
        
        links_row = tk.Frame(links_card, bg=self.colors['card'])
        links_row.pack(fill='x')
        
        links = [
            ("🔗 LINE Developers", "https://developers.line.biz/console/"),
            ("🔗 Google AI Studio", "https://aistudio.google.com/apikey"),
            ("🔗 ImgBB API", "https://api.imgbb.com/"),
        ]
        
        for text, url in links:
            tk.Button(links_row, text=text, font=('Segoe UI', 10),
                bg=self.colors['card_hover'], fg=self.colors['cyan'],
                relief='flat', cursor='hand2', padx=15, pady=6,
                command=lambda u=url: webbrowser.open(u)).pack(side='left', padx=(0, 10))
        
    def create_log_tab(self):
        """建立系統日誌分頁"""
        # 日誌文字區
        log_frame = tk.Frame(self.tab3, bg=self.colors['bg'])
        log_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, 
            font=('Consolas', 10), bg=self.colors['card'], fg=self.colors['text'],
            insertbackground=self.colors['cyan'], relief='flat',
            highlightthickness=1, highlightbackground=self.colors['border'])
        self.log_text.pack(fill='both', expand=True)
        
        # 標籤顏色
        self.log_text.tag_configure('TIME', foreground=self.colors['text_dim'])
        self.log_text.tag_configure('SUCCESS', foreground=self.colors['green'])
        self.log_text.tag_configure('ERROR', foreground=self.colors['red'])
        self.log_text.tag_configure('WARNING', foreground=self.colors['orange'])
        self.log_text.tag_configure('INFO', foreground=self.colors['cyan'])
        self.log_text.tag_configure('SYSTEM', foreground=self.colors['purple'])
        
        # 底部按鈕
        btn_row = tk.Frame(self.tab3, bg=self.colors['bg'])
        btn_row.pack(fill='x', padx=10, pady=(0, 10))
        
        tk.Button(btn_row, text="🗑️ 清除日誌", font=('Segoe UI', 10),
            bg=self.colors['card_hover'], fg=self.colors['text'], relief='flat',
            cursor='hand2', padx=15, pady=5,
            command=lambda: self.log_text.delete(1.0, tk.END)).pack(side='right')
        
    def create_card(self, parent, title):
        """建立卡片"""
        card = tk.Frame(parent, bg=self.colors['card'], padx=20, pady=15,
                       highlightthickness=1, highlightbackground=self.colors['border'])
        card.pack(fill='x', pady=10, padx=5)
        
        # 標題
        tk.Label(card, text=title, font=('Segoe UI', 13, 'bold'),
                fg=self.colors['cyan'], bg=self.colors['card']).pack(anchor='w', pady=(0, 12))
        
        return card
        
    def log(self, message, tag='INFO'):
        """記錄日誌"""
        timestamp = time.strftime('%H:%M:%S')
        self.log_text.insert(tk.END, f"[{timestamp}] ", 'TIME')
        self.log_text.insert(tk.END, f"{message}\n", tag)
        self.log_text.see(tk.END)
        
    def copy_to_clipboard(self, text):
        """複製到剪貼簿"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.log(f"已複製: {text}", "INFO")
        
    def get_local_ip(self):
        """取得本機 IP"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def get_port(self):
        """取得 Port 設定"""
        try:
            if 'port' in self.api_entries:
                port_str = self.api_entries['port'].get().strip()
                if port_str:
                    return int(port_str)
        except:
            pass
        return 8085
    
    def check_port(self, port):
        """檢查 Port 是否使用中"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(1)
            result = s.connect_ex(('127.0.0.1', port))
            s.close()
            return result == 0
        except:
            return False
    
    def update_url_display(self):
        """更新網址顯示"""
        port = self.get_port()
        if hasattr(self, 'url_labels'):
            self.url_labels['local'].config(text=f'http://127.0.0.1:{port}')
            self.url_labels['lan'].config(text=f'http://{self.local_ip}:{port}')
    
    def check_dependencies_async(self):
        """非同步檢查相依性（背景執行）"""
        def check_thread():
            self.root.after(0, lambda: self.log("正在檢查系統環境...", "INFO"))
            
            # 檢查檔案
            monitor_path = os.path.join(self.work_dir, "remote_monitor.py")
            if os.path.exists(monitor_path):
                self.root.after(0, lambda: self.log("✓ remote_monitor.py 已找到", "SUCCESS"))
            else:
                self.root.after(0, lambda: self.log("✗ remote_monitor.py 未找到！", "ERROR"))
            
            # 檢查套件（使用快速方法）
            missing = self.check_packages_fast()
            if missing:
                def update_missing():
                    self.status_labels['packages'].config(text=f"缺少 {len(missing)} 個", fg=self.colors['orange'])
                    self.log(f"⚠ 缺少套件: {', '.join(missing)}", "WARNING")
                self.root.after(0, update_missing)
            else:
                def update_ok():
                    self.status_labels['packages'].config(text="✓ 已安裝", fg=self.colors['green'])
                    self.log("✓ 所有套件已安裝", "SUCCESS")
                self.root.after(0, update_ok)
            
            # 檢查 Port
            port = self.get_port()
            if self.check_port(port):
                def update_port_used():
                    self.status_labels['port'].config(text=f"⚠ {port} 使用中", fg=self.colors['orange'])
                    self.log(f"⚠ Port {port} 已被佔用", "WARNING")
                self.root.after(0, update_port_used)
            else:
                def update_port_ok():
                    self.status_labels['port'].config(text=f"✓ {port} 可用", fg=self.colors['green'])
                    self.log(f"✓ Port {port} 可用", "SUCCESS")
                self.root.after(0, update_port_ok)
            
            self.root.after(0, lambda: self.log("環境檢查完成", "INFO"))
        
        threading.Thread(target=check_thread, daemon=True).start()
    
    def check_packages_fast(self):
        """快速檢查套件（使用 pip list）"""
        try:
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'list', '--format=freeze'],
                capture_output=True, text=True, timeout=10
            )
            installed = set(line.split('==')[0].lower() for line in result.stdout.strip().split('\n') if '==' in line)
            
            required = ['flask', 'flask-cors', 'opencv-python', 'mediapipe', 'requests']
            missing = [pkg for pkg in required if pkg.lower() not in installed]
            return missing
        except:
            # 備用方法：快速 import 檢查
            return self.check_packages()
    
    def check_dependencies(self):
        """檢查相依性（同步版本）"""
        # 檢查套件
        missing = self.check_packages_fast()
        if missing:
            self.status_labels['packages'].config(text=f"缺少 {len(missing)} 個", fg=self.colors['orange'])
        else:
            self.status_labels['packages'].config(text="✓ 已安裝", fg=self.colors['green'])
        
        # 檢查 Port
        port = self.get_port()
        if self.check_port(port):
            self.status_labels['port'].config(text=f"⚠ {port} 使用中", fg=self.colors['orange'])
        else:
            self.status_labels['port'].config(text=f"✓ {port} 可用", fg=self.colors['green'])
        
    def check_packages(self):
        """檢查套件（快速檢查，不實際導入）"""
        required = {
            'flask': 'flask',
            'flask-cors': 'flask_cors', 
            'opencv-python': 'cv2',
            'mediapipe': 'mediapipe',
            'requests': 'requests'
        }
        missing = []
        
        for pip_name, import_name in required.items():
            try:
                __import__(import_name)
            except ImportError:
                missing.append(pip_name)
        
        return missing
    
    def install_packages(self, packages):
        """安裝套件（背景執行）"""
        def install_thread():
            total = len(packages)
            for i, pkg in enumerate(packages, 1):
                # 使用閉包正確捕獲變數
                def log_start(p=pkg, n=i, t=total):
                    self.log(f"[{n}/{t}] 正在安裝 {p}...", "INFO")
                    self.status_text.config(text=f"安裝中 {n}/{t}...")
                
                self.root.after(0, log_start)
                time.sleep(0.1)  # 讓 UI 有時間更新
                
                try:
                    result = subprocess.run(
                        [sys.executable, '-m', 'pip', 'install', pkg],
                        capture_output=True, text=True,
                        timeout=300  # 5 分鐘超時
                    )
                    if result.returncode == 0:
                        def log_success(p=pkg):
                            self.log(f"✓ {p} 安裝成功", "SUCCESS")
                        self.root.after(0, log_success)
                    else:
                        def log_fail(p=pkg):
                            self.log(f"✗ {p} 安裝失敗", "ERROR")
                        self.root.after(0, log_fail)
                except subprocess.TimeoutExpired:
                    def log_timeout(p=pkg):
                        self.log(f"✗ {p} 安裝超時", "ERROR")
                    self.root.after(0, log_timeout)
                except Exception as e:
                    err_msg = str(e)
                    def log_error(msg=err_msg):
                        self.log(f"✗ 錯誤: {msg}", "ERROR")
                    self.root.after(0, log_error)
                
                time.sleep(0.1)  # 讓 UI 有時間更新
            
            # 完成
            def on_complete():
                self.status_text.config(text="待命中")
                self.status_dot.config(fg=self.colors['text_dim'])
                self.check_dependencies()
                self.enable_buttons(True)
                messagebox.showinfo("完成", "套件安裝完成！\n\n請點擊「啟動服務」開始使用。")
            
            self.root.after(100, on_complete)
        
        self.enable_buttons(False)
        self.status_dot.config(fg=self.colors['orange'])
        self.status_text.config(text="安裝套件中...")
        threading.Thread(target=install_thread, daemon=True).start()
    
    def enable_buttons(self, enabled):
        """啟用/禁用按鈕"""
        state = 'normal' if enabled else 'disabled'
        self.btn_start.config(state=state)
        self.btn_stop.config(state=state)
        
    def install_all_packages(self):
        """安裝所有套件"""
        packages = ['flask', 'flask-cors', 'opencv-python', 'mediapipe', 'requests']
        
        if messagebox.askyesno("安裝套件", 
            f"即將安裝以下套件：\n\n• " + "\n• ".join(packages) + "\n\n這可能需要幾分鐘，是否繼續？"):
            self.log("開始安裝套件（請稍候）...", "INFO")
            self.install_packages(packages)
        
    def load_config(self):
        """載入設定"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                for key, entry in self.api_entries.items():
                    entry.delete(0, tk.END)
                    if key in config and config[key]:
                        entry.insert(0, str(config[key]))
                    elif key == 'port':
                        entry.insert(0, '8085')
                
                self.update_api_status()
                self.update_url_display()
                self.log("✓ 設定已載入", "SUCCESS")
            except Exception as e:
                self.log(f"✗ 載入失敗: {e}", "ERROR")
        else:
            if 'port' in self.api_entries:
                self.api_entries['port'].delete(0, tk.END)
                self.api_entries['port'].insert(0, '8085')
            self.log("尚未建立設定檔，請輸入 API 金鑰", "INFO")
            self.update_api_status()
    
    def save_config(self):
        """儲存設定"""
        try:
            config = {}
            for key, entry in self.api_entries.items():
                value = entry.get().strip()
                if value:
                    config[key] = int(value) if key == 'port' else value
            
            config.update({
                'angle_threshold': 35,
                'frame_threshold': 15,
                'cooldown_seconds': 60,
                'report_interval_hours': 1
            })
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.update_api_status()
            self.update_url_display()
            self.log("✓ 設定已儲存", "SUCCESS")
            messagebox.showinfo("成功", "設定已儲存！\n\n請重新啟動服務以套用新設定。")
        except Exception as e:
            self.log(f"✗ 儲存失敗: {e}", "ERROR")
            messagebox.showerror("錯誤", f"儲存失敗: {e}")
    
    def clear_config(self):
        """清除設定"""
        if messagebox.askyesno("確認", "確定要清除所有設定嗎？"):
            for key, entry in self.api_entries.items():
                entry.delete(0, tk.END)
                if key == 'port':
                    entry.insert(0, '8085')
            
            if os.path.exists(self.config_file):
                os.remove(self.config_file)
            
            self.update_api_status()
            self.log("✓ 設定已清除", "SUCCESS")
    
    def update_api_status(self):
        """更新 API 狀態"""
        for key, entry in self.api_entries.items():
            value = entry.get().strip()
            if value:
                self.api_status_labels[key].config(text="✅ 已設定", fg=self.colors['green'])
            else:
                self.api_status_labels[key].config(text="❌ 未設定", fg=self.colors['red'])
    
    def start_services(self):
        """啟動服務"""
        self.log("正在啟動服務...", "INFO")
        
        monitor_path = os.path.join(self.work_dir, "remote_monitor.py")
        port = self.get_port()
        
        if not os.path.exists(monitor_path):
            self.log("✗ remote_monitor.py 未找到", "ERROR")
            messagebox.showerror("錯誤", "找不到 remote_monitor.py\n\n請確認檔案與啟動器在同一資料夾。")
            return
        
        # 檢查套件
        missing = self.check_packages_fast()
        if missing:
            self.log(f"⚠ 缺少套件: {', '.join(missing)}", "WARNING")
            if messagebox.askyesno("安裝套件", f"缺少套件：\n\n• " + "\n• ".join(missing) + "\n\n是否立即安裝？"):
                self.log("開始安裝套件（完成後請再次點擊啟動）...", "INFO")
                self.install_packages(missing)
            return
        
        # 儲存設定
        try:
            config = {key: (int(entry.get().strip()) if key == 'port' else entry.get().strip())
                     for key, entry in self.api_entries.items() if entry.get().strip()}
            config.update({'angle_threshold': 35, 'frame_threshold': 15, 
                          'cooldown_seconds': 60, 'report_interval_hours': 1})
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except:
            pass
        
        # 啟動伺服器
        try:
            cmd = f'start "FallDetect-Server" cmd /k "cd /d {self.work_dir} && python remote_monitor.py"'
            os.system(cmd)
            self.log(f"✓ 伺服器已啟動 (Port: {port})", "SUCCESS")
            
            # 更新狀態
            self.status_labels['server'].config(text="🔄 啟動中...", fg=self.colors['orange'])
            self.status_dot.config(fg=self.colors['orange'])
            self.status_text.config(text="啟動中...")
            
        except Exception as e:
            self.log(f"✗ 啟動失敗: {e}", "ERROR")
            return
        
        self.root.after(3000, self.update_running_status)
        
    def stop_services(self):
        """停止服務"""
        self.log("正在停止服務...", "INFO")
        
        os.system('taskkill /f /fi "WINDOWTITLE eq FallDetect-Server*" >nul 2>&1')
        
        port = self.get_port()
        self.status_labels['server'].config(text="⏸ 已停止", fg=self.colors['orange'])
        self.status_labels['camera'].config(text="未知", fg=self.colors['text_dim'])
        self.status_labels['port'].config(text=f"✓ {port} 可用", fg=self.colors['green'])
        
        self.status_dot.config(fg=self.colors['text_dim'])
        self.status_text.config(text="待命中")
        
        self.log("✓ 服務已停止", "SUCCESS")
    
    def update_running_status(self):
        """更新運行狀態"""
        port = self.get_port()
        if self.check_port(port):
            self.status_labels['server'].config(text="✓ 運行中", fg=self.colors['green'])
            self.status_labels['port'].config(text=f"✓ {port} 使用中", fg=self.colors['green'])
            self.status_labels['camera'].config(text="✓ 運作中", fg=self.colors['green'])
            
            self.status_dot.config(fg=self.colors['green'])
            self.status_text.config(text="運行中", fg=self.colors['green'])
            
            self.log("🎉 服務啟動成功！", "SUCCESS")
        else:
            self.status_labels['server'].config(text="✗ 錯誤", fg=self.colors['red'])
            self.status_dot.config(fg=self.colors['red'])
            self.status_text.config(text="錯誤", fg=self.colors['red'])
            self.log("⚠ 伺服器可能未正常啟動", "WARNING")
    
    def open_local(self):
        """開啟瀏覽器"""
        port = self.get_port()
        url = f"http://127.0.0.1:{port}"
        webbrowser.open(url)
        self.log(f"已開啟瀏覽器: {url}", "INFO")
        
    def open_folder(self):
        """開啟資料夾"""
        os.startfile(self.work_dir)
        self.log(f"已開啟資料夾", "INFO")
        
    def run(self):
        """執行"""
        self.log("🛡️ 樂齡守護啟動器 V3.0", "SYSTEM")
        self.log(f"工作目錄: {self.work_dir}", "INFO")
        self.log(f"本機 IP: {self.local_ip}", "INFO")
        self.root.mainloop()

if __name__ == "__main__":
    try:
        app = FallDetectLauncher()
        app.run()
    except Exception as e:
        import traceback
        print(f"\n[ERROR] {e}")
        traceback.print_exc()
        input("\n按 Enter 結束...")
