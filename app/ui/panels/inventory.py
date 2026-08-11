#!/usr/bin/env python3
"""
在庫管理パネル
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
from datetime import datetime
import sys
import os

# プロジェクトルートをパスに追加
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from inventory_database import InventoryDatabase

class InventoryPanel(ttk.Frame):
    """在庫管理パネル"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.monitoring = False
        self.monitor_thread = None
        
        # SQLiteデータベースを初期化
        self.db = InventoryDatabase()
        
        self.setup_ui()
        self.load_data()
    
    def setup_ui(self):
        """UI設定"""
        # タイトル
        title_frame = ttk.Frame(self)
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_label = ttk.Label(title_frame, text="📊 在庫管理", font=("Arial", 16, "bold"))
        title_label.pack(side=tk.LEFT)
        
        # 制御ボタン
        button_frame = ttk.Frame(title_frame)
        button_frame.pack(side=tk.RIGHT)
        
        self.start_btn = ttk.Button(button_frame, text="監視開始", command=self.start_monitoring)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="監視停止", command=self.stop_monitoring, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # データ管理ボタン
        ttk.Button(button_frame, text="エクスポート", command=self.export_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="インポート", command=self.import_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="eBay出品のみ", command=self.show_ebay_only).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="全商品表示", command=self.show_all_products).pack(side=tk.LEFT, padx=5)
        
        # 商品追加エリア
        add_frame = ttk.LabelFrame(self, text="商品追加")
        add_frame.pack(fill=tk.X, pady=(0, 20))
        
        # URL入力
        url_frame = ttk.Frame(add_frame)
        url_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(url_frame, text="商品URL:").pack(side=tk.LEFT)
        self.url_entry = ttk.Entry(url_frame, width=60)
        self.url_entry.pack(side=tk.LEFT, padx=(10, 10), fill=tk.X, expand=True)
        
        ttk.Button(url_frame, text="追加", command=self.add_product).pack(side=tk.RIGHT)
        
        # 商品一覧テーブル
        table_frame = ttk.LabelFrame(self, text="商品一覧")
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # テーブル
        columns = ("ID", "商品名", "SKU", "eBay番号", "サイト", "現在価格", "前回価格", "在庫状況", "最終確認", "カテゴリ", "操作")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        # カラム設定
        column_widths = [50, 150, 100, 100, 80, 100, 100, 100, 120, 100, 80]
        for i, col in enumerate(columns):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=column_widths[i])
        
        # スクロールバー
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 右クリックメニュー
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="編集", command=self.edit_product)
        self.context_menu.add_command(label="削除", command=self.delete_product)
        self.context_menu.add_command(label="手動更新", command=self.manual_update)
        self.context_menu.add_command(label="価格履歴", command=self.show_price_history)
        
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Double-1>", self.edit_product)
        
        # ステータスバー
        self.status_var = tk.StringVar(value="準備完了")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=(10, 0))
    
    def add_product(self):
        """商品追加"""
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("警告", "URLを入力してください")
            return
        
        # 商品情報を取得（簡易版）
        try:
            from multi_site_scraper import FastScraper
            scraper = FastScraper()
            result = scraper.get_product_info(url)
            
            if result['error']:
                messagebox.showerror("エラー", f"商品情報の取得に失敗しました: {result['error']}")
                return
            
            # データベースに商品を追加
            product_data = {
                'product_name': result.get('title', '商品名未取得'),
                'sku': '',  # SKUは後で編集可能
                'ebay_item_id': '',  # eBay番号は後で設定
                'url': url,
                'site': result.get('site', ''),
                'current_price': result.get('price'),
                'current_stock': result.get('stock', ''),
                'category': '',
                'note': ''
            }
            
            product_id = self.db.add_product(product_data)
            
            if product_id > 0:
                # テーブルに追加
                self.tree.insert("", tk.END, values=(
                    product_id,
                    product_data['product_name'],
                    '',  # SKU
                    '',  # eBay番号
                    product_data['site'],
                    f"¥{product_data['current_price']}" if product_data['current_price'] else "N/A",
                    "N/A",  # 前回価格
                    product_data['current_stock'],
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    '',  # カテゴリ
                    "編集"
                ))
                
                # URLをクリア
                self.url_entry.delete(0, tk.END)
                self.status_var.set(f"商品を追加しました: {product_data['site']}")
                
                # データを再読み込み
                self.load_data()
            else:
                messagebox.showerror("エラー", "商品の追加に失敗しました")
            
        except Exception as e:
            messagebox.showerror("エラー", f"商品追加に失敗しました: {str(e)}")
    
    def delete_product(self):
        """商品削除"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "削除する商品を選択してください")
            return
        
        if messagebox.askyesno("確認", "選択した商品を削除しますか？"):
            for item in selected:
                # データベースから削除
                item_values = self.tree.item(item)['values']
                product_id = item_values[0]
                
                if self.db.delete_product(product_id):
                    self.tree.delete(item)
                    self.status_var.set(f"商品ID {product_id} を削除しました")
                else:
                    messagebox.showerror("エラー", f"商品ID {product_id} の削除に失敗しました")
    
    def manual_update(self):
        """手動更新"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "更新する商品を選択してください")
            return
        
        # 更新処理（簡易版）
        self.status_var.set("手動更新を実行中...")
        # TODO: 実際の更新処理を実装
    
    def show_context_menu(self, event):
        """右クリックメニュー表示"""
        self.context_menu.post(event.x_root, event.y_root)
    
    def start_monitoring(self):
        """監視開始"""
        self.monitoring = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set("監視を開始しました（4時間間隔）")
        
        # 監視スレッド開始
        self.monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        """監視停止"""
        self.monitoring = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_var.set("監視を停止しました")
    
    def monitor_loop(self):
        """監視ループ"""
        while self.monitoring:
            try:
                # 4時間待機
                time.sleep(4 * 60 * 60)  # 4時間
                
                if not self.monitoring:
                    break
                
                # 全商品を更新
                self.update_all_products()
                
            except Exception as e:
                print(f"監視エラー: {e}")
    
    def update_all_products(self):
        """全商品更新"""
        # TODO: 実際の更新処理を実装
        self.status_var.set(f"全商品を更新しました: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    def load_data(self):
        """データ読み込み"""
        try:
            # 既存のデータをクリア
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # データベースから全商品を取得
            products = self.db.get_all_products()
            
            for product in products:
                self.tree.insert("", tk.END, values=(
                    product['id'],
                    product['product_name'],
                    product['sku'] or '',
                    product['ebay_item_id'] or '',
                    product['site'] or '',
                    f"¥{product['current_price']}" if product['current_price'] else "N/A",
                    f"¥{product['last_price']}" if product['last_price'] else "N/A",
                    product['current_stock'] or '',
                    product['last_check'] or '',
                    product['category'] or '',
                    "編集"
                ))
            
            self.status_var.set(f"{len(products)}件の商品を読み込みました")
            
        except Exception as e:
            self.status_var.set(f"データ読み込みエラー: {str(e)}")
            messagebox.showerror("エラー", f"データの読み込みに失敗しました: {str(e)}")
    
    def edit_product(self):
        """商品編集"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "編集する商品を選択してください")
            return
        
        item = selected[0]
        item_values = self.tree.item(item)['values']
        product_id = item_values[0]
        
        # 編集ダイアログを表示（簡易版）
        self.show_edit_dialog(product_id)
    
    def show_edit_dialog(self, product_id):
        """編集ダイアログ表示"""
        # 簡易版の編集ダイアログ
        product = self.db.get_product(product_id)
        if not product:
            messagebox.showerror("エラー", "商品が見つかりません")
            return
        
        # 編集用のトップレベルウィンドウ
        edit_window = tk.Toplevel(self)
        edit_window.title(f"商品編集 - ID: {product_id}")
        edit_window.geometry("400x300")
        edit_window.transient(self)
        edit_window.grab_set()
        
        # 編集フォーム
        ttk.Label(edit_window, text="商品名:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        name_entry = ttk.Entry(edit_window, width=30)
        name_entry.insert(0, product['product_name'])
        name_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(edit_window, text="SKU:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        sku_entry = ttk.Entry(edit_window, width=30)
        sku_entry.insert(0, product['sku'] or '')
        sku_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(edit_window, text="eBay番号:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        ebay_entry = ttk.Entry(edit_window, width=30)
        ebay_entry.insert(0, product['ebay_item_id'] or '')
        ebay_entry.grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(edit_window, text="カテゴリ:").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        category_entry = ttk.Entry(edit_window, width=30)
        category_entry.insert(0, product['category'] or '')
        category_entry.grid(row=3, column=1, padx=5, pady=5)
        
        ttk.Label(edit_window, text="メモ:").grid(row=4, column=0, padx=5, pady=5, sticky="w")
        note_entry = ttk.Entry(edit_window, width=30)
        note_entry.insert(0, product['note'] or '')
        note_entry.grid(row=4, column=1, padx=5, pady=5)
        
        def save_changes():
            update_data = {
                'product_name': name_entry.get(),
                'sku': sku_entry.get(),
                'ebay_item_id': ebay_entry.get(),
                'category': category_entry.get(),
                'note': note_entry.get()
            }
            
            if self.db.update_product(product_id, update_data):
                messagebox.showinfo("成功", "商品を更新しました")
                edit_window.destroy()
                self.load_data()  # テーブルを再読み込み
            else:
                messagebox.showerror("エラー", "商品の更新に失敗しました")
        
        # 保存ボタン
        ttk.Button(edit_window, text="保存", command=save_changes).grid(row=5, column=0, columnspan=2, pady=20)
    
    def show_price_history(self):
        """価格履歴表示"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "価格履歴を表示する商品を選択してください")
            return
        
        item = selected[0]
        item_values = self.tree.item(item)['values']
        product_id = item_values[0]
        product_name = item_values[1]
        
        # 価格履歴を取得
        history = self.db.get_price_history(product_id, 20)
        
        if not history:
            messagebox.showinfo("情報", "価格履歴がありません")
            return
        
        # 履歴表示ウィンドウ
        history_window = tk.Toplevel(self)
        history_window.title(f"価格履歴 - {product_name}")
        history_window.geometry("500x400")
        history_window.transient(self)
        
        # 履歴テーブル
        columns = ("日時", "価格", "在庫")
        tree = ttk.Treeview(history_window, columns=columns, show="headings", height=15)
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=150)
        
        for record in history:
            tree.insert("", tk.END, values=(
                record['recorded_at'],
                f"¥{record['price']}" if record['price'] else "N/A",
                record['stock'] or ''
            ))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def export_data(self):
        """データエクスポート"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            if self.db.export_to_json(file_path):
                messagebox.showinfo("成功", f"データをエクスポートしました: {file_path}")
            else:
                messagebox.showerror("エラー", "データのエクスポートに失敗しました")
    
    def import_data(self):
        """データインポート"""
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            if messagebox.askyesno("確認", "既存のデータを上書きしますか？"):
                if self.db.import_from_json(file_path):
                    messagebox.showinfo("成功", f"データをインポートしました: {file_path}")
                    self.load_data()  # テーブルを再読み込み
                else:
                    messagebox.showerror("エラー", "データのインポートに失敗しました")
    
    def show_ebay_only(self):
        """eBay出品商品のみ表示"""
        try:
            # 既存のデータをクリア
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # eBay商品のみを取得
            products = self.db.get_all_products()
            ebay_products = [p for p in products if p.get('site') == 'eBay']
            
            for product in ebay_products:
                self.tree.insert("", tk.END, values=(
                    product['id'],
                    product['product_name'],
                    product['sku'] or '',
                    product['ebay_item_id'] or '',
                    product['site'] or '',
                    f"¥{product['current_price']}" if product['current_price'] else "N/A",
                    f"¥{product['last_price']}" if product['last_price'] else "N/A",
                    product['current_stock'] or '',
                    product['last_check'] or '',
                    product['category'] or '',
                    "編集"
                ))
            
            self.status_var.set(f"eBay出品商品: {len(ebay_products)}件")
            
        except Exception as e:
            self.status_var.set(f"eBay商品表示エラー: {str(e)}")
            messagebox.showerror("エラー", f"eBay商品の表示に失敗しました: {str(e)}")
    
    def show_all_products(self):
        """全商品を表示"""
        self.load_data()


