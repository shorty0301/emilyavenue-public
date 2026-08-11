#!/usr/bin/env python3
"""
メインウィンドウUI
"""

import tkinter as tk
from tkinter import ttk
from .menu import MenuPanel
from .panels.ebay_search import EbaySearchPanel
from .panels.bulk_search import BulkSearchPanel
from .panels.listing import ListingPanel
from .panels.inventory import InventoryPanel

class MainWindow:
    """メインウィンドウクラス"""
    
    def __init__(self, root):
        self.root = root
        self.current_panel = None
        
        # UI初期化
        self.setup_ui()
        
    def setup_ui(self):
        """UI設定"""
        # メインフレーム
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左側メニュー
        self.menu_panel = MenuPanel(main_frame, self.switch_panel)
        self.menu_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # 右側コンテンツエリア
        self.content_frame = ttk.Frame(main_frame)
        self.content_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # パネル辞書
        self.panels = {
            'ebay_search': EbaySearchPanel(self.content_frame),
            'bulk_search': BulkSearchPanel(self.content_frame),
            'listing': ListingPanel(self.content_frame),
            'inventory': InventoryPanel(self.content_frame)
        }
        
        # デフォルトで在庫管理パネルを表示
        self.switch_panel('inventory')
    
    def switch_panel(self, panel_name):
        """パネル切り替え"""
        # 現在のパネルを非表示
        if self.current_panel:
            self.current_panel.pack_forget()
        
        # 新しいパネルを表示
        if panel_name in self.panels:
            self.current_panel = self.panels[panel_name]
            self.current_panel.pack(fill=tk.BOTH, expand=True)


















