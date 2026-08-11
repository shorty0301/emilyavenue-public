#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
簡単なスクレイピングクラス（テスト用）
"""

import logging
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class FastScraper:
    """簡単なスクレイピングクラス（テスト用）"""
    
    def __init__(self):
        """初期化"""
        logger.info("FastScraper 初期化完了")
    
    def scrape_mercari(self, search_term: str, max_pages: int = 3) -> List[Dict[str, Any]]:
        """メルカリスクレイピング（テスト用）"""
        logger.info(f"メルカリスクレイピング: {search_term}")
        
        # テスト用のダミーデータ
        return [
            {
                'title': f'{search_term} - テスト商品1',
                'price': 1000,
                'condition': '新品',
                'image_url': 'https://example.com/test1.jpg',
                'url': 'https://example.com/product1'
            },
            {
                'title': f'{search_term} - テスト商品2',
                'price': 2000,
                'condition': '中古',
                'image_url': 'https://example.com/test2.jpg',
                'url': 'https://example.com/product2'
            }
        ]
    
    def scrape_rakuma(self, search_term: str, max_pages: int = 3) -> List[Dict[str, Any]]:
        """ラクマスクレイピング（テスト用）"""
        logger.info(f"ラクマスクレイピング: {search_term}")
        
        # テスト用のダミーデータ
        return [
            {
                'title': f'{search_term} - ラクマ商品1',
                'price': 1500,
                'condition': '新品',
                'image_url': 'https://example.com/rakuma1.jpg',
                'url': 'https://example.com/rakuma1'
            }
        ]
    
    def scrape_yahoo_auction(self, search_term: str, max_pages: int = 3) -> List[Dict[str, Any]]:
        """ヤフオクスクレイピング（テスト用）"""
        logger.info(f"ヤフオクスクレイピング: {search_term}")
        
        # テスト用のダミーデータ
        return [
            {
                'title': f'{search_term} - ヤフオク商品1',
                'price': 3000,
                'condition': '中古',
                'image_url': 'https://example.com/yahoo1.jpg',
                'url': 'https://example.com/yahoo1'
            }
        ]
    
    def scrape_paypay(self, search_term: str, max_pages: int = 3) -> List[Dict[str, Any]]:
        """PayPayフリマスクレイピング（テスト用）"""
        logger.info(f"PayPayフリマスクレイピング: {search_term}")
        
        # テスト用のダミーデータ
        return [
            {
                'title': f'{search_term} - PayPay商品1',
                'price': 2500,
                'condition': '新品',
                'image_url': 'https://example.com/paypay1.jpg',
                'url': 'https://example.com/paypay1'
            }
        ]
