#!/usr/bin/env python3
"""
eBay検索パネル
"""

import tkinter as tk
from tkinter import ttk

class EbaySearchPanel(ttk.Frame):
    """eBay検索パネル"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """UI設定"""
        # タイトル
        title_label = ttk.Label(self, text="🔍 eBay検索", font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 検索エリア
        search_frame = ttk.LabelFrame(self, text="検索条件")
        search_frame.pack(fill=tk.X, pady=(0, 20))
        
        # キーワード入力
        keyword_frame = ttk.Frame(search_frame)
        keyword_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(keyword_frame, text="キーワード:").pack(side=tk.LEFT)
        self.keyword_entry = ttk.Entry(keyword_frame, width=40)
        self.keyword_entry.pack(side=tk.LEFT, padx=(10, 10), fill=tk.X, expand=True)
        
        ttk.Button(keyword_frame, text="検索", command=self.search_ebay).pack(side=tk.RIGHT)
        
        # 検索結果テーブル
        result_frame = ttk.LabelFrame(self, text="検索結果")
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        # テーブル
        columns = ("商品名", "価格", "在庫", "出品者", "評価", "操作")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=15)
        
        # カラム設定
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        
        # スクロールバー
        scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # ステータスバー
        self.status_var = tk.StringVar(value="eBay検索の準備完了")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=(10, 0))
    
    def search_ebay(self):
        """eBay検索実行"""
        keyword = self.keyword_entry.get().strip()
        if not keyword:
            self.status_var.set("キーワードを入力してください")
            return
        
        self.status_var.set(f"「{keyword}」で検索中...")
        # TODO: 実際のeBay API検索を実装


















