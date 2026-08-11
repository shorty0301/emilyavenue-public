#!/usr/bin/env python3
"""
一括サイト検索パネル
"""

import tkinter as tk
from tkinter import ttk
import threading
import sys
import os

# プロジェクトルートをパスに追加
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from bulk_search_scraper import BulkSearchScraper

class BulkSearchPanel(ttk.Frame):
    """一括サイト検索パネル"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.scraper = BulkSearchScraper()
        self.setup_ui()
    
    def setup_ui(self):
        """UI設定"""
        # タイトル
        title_label = ttk.Label(self, text="🌐 一括サイト検索", font=("Arial", 16, "bold"))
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
        
        ttk.Button(keyword_frame, text="一括検索", command=self.bulk_search).pack(side=tk.RIGHT)
        
        # サイト選択
        site_frame = ttk.Frame(search_frame)
        site_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(site_frame, text="検索サイト:").pack(side=tk.LEFT)
        
        self.site_vars = {}
        sites = [
            ("Amazon", "amazon"),
            ("楽天", "rakuten"),
            ("Yahoo!ショッピング", "yahoo_shopping"),
            ("メルカリ", "mercari"),
            ("ラクマ", "rakuma"),
            ("PayPayフリマ", "paypay")
        ]
        
        # デフォルトで選択するサイト（新品検索対象）
        default_sites = ["amazon", "rakuten", "yahoo_shopping"]
        
        for i, (name, value) in enumerate(sites):
            var = tk.BooleanVar(value=(value in default_sites))
            self.site_vars[value] = var
            ttk.Checkbutton(site_frame, text=name, variable=var).pack(side=tk.LEFT, padx=(10, 0))
        
        # 検索結果テーブル
        result_frame = ttk.LabelFrame(self, text="検索結果")
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        # テーブル
        columns = ("サイト", "商品名", "価格", "在庫", "URL", "操作")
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
        self.status_var = tk.StringVar(value="一括検索の準備完了")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=(10, 0))
    
    def bulk_search(self):
        """一括検索実行"""
        keyword = self.keyword_entry.get().strip()
        if not keyword:
            self.status_var.set("キーワードを入力してください")
            return
        
        selected_sites = [site for site, var in self.site_vars.items() if var.get()]
        if not selected_sites:
            self.status_var.set("検索サイトを選択してください")
            return
        
        self.status_var.set(f"「{keyword}」で{len(selected_sites)}サイトを検索中...")
        
        # 検索結果をクリア
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 別スレッドで検索実行
        search_thread = threading.Thread(target=self._execute_search, args=(keyword, selected_sites))
        search_thread.daemon = True
        search_thread.start()
    
    def _execute_search(self, keyword: str, sites: list):
        """検索実行（別スレッド）"""
        try:
            # 一括検索実行
            results = self.scraper.bulk_search(keyword, sites, max_results_per_site=20)
            
            # UIスレッドで結果を更新
            self.after(0, self._update_results, results)
            
        except Exception as e:
            error_msg = f"検索エラー: {str(e)}"
            self.after(0, self._show_error, error_msg)
    
    def _update_results(self, results: list):
        """検索結果をUIに反映"""
        try:
            # 検索結果をクリア
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # 結果を追加
            for result in results:
                site = result.get('site', '不明')
                title = result.get('title', 'タイトル不明')
                price = result.get('price', '価格不明')
                stock = result.get('stock', '在庫不明')
                url = result.get('url', '')
                
                # 価格の表示を整理
                if isinstance(price, (int, float)):
                    price = f"¥{price:,}"
                elif price and price != '価格不明':
                    price = str(price)
                
                # 在庫の表示を整理
                if isinstance(stock, bool):
                    stock = "在庫あり" if stock else "在庫なし"
                elif stock and stock != '在庫不明':
                    stock = str(stock)
                
                # タイトルを短縮
                if len(title) > 50:
                    title = title[:47] + "..."
                
                self.tree.insert('', 'end', values=(site, title, price, stock, url, "詳細"))
            
            self.status_var.set(f"検索完了: {len(results)}件の商品を発見")
            
        except Exception as e:
            self._show_error(f"結果表示エラー: {str(e)}")
    
    def _show_error(self, error_msg: str):
        """エラー表示"""
        self.status_var.set(error_msg)
        print(f"❌ {error_msg}")











