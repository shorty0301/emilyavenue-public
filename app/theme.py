#!/usr/bin/env python3
"""
ダークテーマ設定
"""

import tkinter as tk
from tkinter import ttk

class DarkTheme:
    """ダークテーマクラス"""
    
    # カラーパレット
    COLORS = {
        'bg_primary': '#2b2b2b',      # メイン背景色
        'bg_secondary': '#3c3f41',    # セカンダリ背景色
        'bg_tertiary': '#4c5052',     # テーブル背景色
        'fg_primary': '#ffffff',      # メインテキスト色
        'fg_secondary': '#cccccc',    # セカンダリテキスト色
        'accent': '#4a9eff',          # アクセント色（ボタンなど）
        'accent_hover': '#5aaeff',    # アクセントホバー色
        'border': '#555555',          # ボーダー色
        'success': '#4caf50',         # 成功色
        'warning': '#ff9800',         # 警告色
        'error': '#f44336',           # エラー色
        'tree_bg': '#3c3f41',         # ツリービュー背景色
        'tree_fg': '#ffffff',         # ツリービューテキスト色
        'tree_selected': '#4a9eff',   # ツリービュー選択色
    }
    
    @classmethod
    def apply(cls, root):
        """ダークテーマを適用"""
        style = ttk.Style()
        
        # テーマ設定
        style.theme_use('clam')
        
        # 基本設定
        style.configure('.',
            background=cls.COLORS['bg_primary'],
            foreground=cls.COLORS['fg_primary'],
            fieldbackground=cls.COLORS['bg_secondary'],
            troughcolor=cls.COLORS['bg_secondary'],
            selectbackground=cls.COLORS['accent'],
            selectforeground=cls.COLORS['fg_primary']
        )
        
        # フレーム
        style.configure('TFrame',
            background=cls.COLORS['bg_primary']
        )
        
        # ラベル
        style.configure('TLabel',
            background=cls.COLORS['bg_primary'],
            foreground=cls.COLORS['fg_primary']
        )
        
        # ボタン
        style.configure('TButton',
            background=cls.COLORS['accent'],
            foreground=cls.COLORS['fg_primary'],
            borderwidth=1,
            focuscolor='none'
        )
        
        style.map('TButton',
            background=[('active', cls.COLORS['accent_hover'])]
        )
        
        # エントリ
        style.configure('TEntry',
            fieldbackground=cls.COLORS['bg_secondary'],
            foreground=cls.COLORS['fg_primary'],
            borderwidth=1,
            insertcolor=cls.COLORS['fg_primary']
        )
        
        # ラベルフレーム
        style.configure('TLabelframe',
            background=cls.COLORS['bg_primary'],
            foreground=cls.COLORS['fg_primary'],
            bordercolor=cls.COLORS['border']
        )
        
        style.configure('TLabelframe.Label',
            background=cls.COLORS['bg_primary'],
            foreground=cls.COLORS['fg_primary']
        )
        
        # ツリービュー
        style.configure('Treeview',
            background=cls.COLORS['tree_bg'],
            foreground=cls.COLORS['tree_fg'],
            fieldbackground=cls.COLORS['tree_bg'],
            borderwidth=1,
            bordercolor=cls.COLORS['border']
        )
        
        style.configure('Treeview.Heading',
            background=cls.COLORS['bg_secondary'],
            foreground=cls.COLORS['fg_primary'],
            borderwidth=1,
            bordercolor=cls.COLORS['border']
        )
        
        style.map('Treeview',
            background=[('selected', cls.COLORS['tree_selected'])],
            foreground=[('selected', cls.COLORS['fg_primary'])]
        )
        
        # スクロールバー
        style.configure('Vertical.TScrollbar',
            background=cls.COLORS['bg_secondary'],
            bordercolor=cls.COLORS['border'],
            arrowcolor=cls.COLORS['fg_primary'],
            troughcolor=cls.COLORS['bg_primary']
        )
        
        # セパレータ
        style.configure('TSeparator',
            background=cls.COLORS['border']
        )
        
        # チェックボタン
        style.configure('TCheckbutton',
            background=cls.COLORS['bg_primary'],
            foreground=cls.COLORS['fg_primary']
        )
        
        # メニュー
        style.configure('TMenubutton',
            background=cls.COLORS['bg_secondary'],
            foreground=cls.COLORS['fg_primary'],
            borderwidth=1,
            bordercolor=cls.COLORS['border']
        )
        
        # ルートウィンドウの背景色
        root.configure(bg=cls.COLORS['bg_primary'])
        
        # メニューの色設定
        cls._configure_menu_colors(root)
    
    @classmethod
    def _configure_menu_colors(cls, root):
        """メニューの色設定"""
        try:
            # メニューの色設定（プラットフォーム依存）
            root.option_add('*Menu.background', cls.COLORS['bg_secondary'])
            root.option_add('*Menu.foreground', cls.COLORS['fg_primary'])
            root.option_add('*Menu.activeBackground', cls.COLORS['accent'])
            root.option_add('*Menu.activeForeground', cls.COLORS['fg_primary'])
        except:
            pass


















