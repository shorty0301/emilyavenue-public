#!/usr/bin/env python3
"""
eBay自動出品・在庫管理アプリケーション
"""

import tkinter as tk
from tkinter import ttk
import sys
import os

# プロジェクトルートをパスに追加
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ui.main_window import MainWindow
from app.theme import DarkTheme

def main():
    """アプリケーション起動"""
    root = tk.Tk()
    root.title("eBay自動出品・在庫管理システム")
    root.geometry("1200x800")
    
    # ダークテーマを適用
    DarkTheme.apply(root)
    
    # メインウィンドウを作成
    app = MainWindow(root)
    
    # アプリケーション開始
    root.mainloop()

if __name__ == "__main__":
    main()
