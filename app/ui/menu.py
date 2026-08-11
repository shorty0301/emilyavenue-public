#!/usr/bin/env python3
"""
左側メニューパネル
"""

import tkinter as tk
from tkinter import ttk

class MenuPanel(ttk.Frame):
    """左側メニューパネル"""
    
    def __init__(self, parent, switch_callback):
        super().__init__(parent)
        self.switch_callback = switch_callback
        
        self.setup_ui()
    
    def setup_ui(self):
        """UI設定"""
        # タイトル
        title_label = ttk.Label(self, text="eBay管理システム", font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # メニューボタン
        menu_items = [
            ("🔍 eBay検索", "ebay_search"),
            ("🌐 一括サイト検索", "bulk_search"),
            ("📦 出品", "listing"),
            ("📊 在庫管理", "inventory")
        ]
        
        for text, panel_name in menu_items:
            btn = ttk.Button(
                self, 
                text=text, 
                command=lambda p=panel_name: self.switch_callback(p),
                width=20
            )
            btn.pack(pady=5, padx=10)
        
        # 区切り線
        separator = ttk.Separator(self, orient='horizontal')
        separator.pack(fill=tk.X, pady=20)
        
        # ステータス表示
        self.status_label = ttk.Label(self, text="システム準備完了", foreground="green")
        self.status_label.pack(pady=10)


















