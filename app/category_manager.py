import json
import os
from typing import List, Dict, Optional

class CategoryManager:
    def __init__(self):
        self.categories_file = "categories.json"
        self.categories = self.load_categories()
    
    def load_categories(self) -> List[Dict]:
        """カテゴリーファイルからデータを読み込み"""
        if os.path.exists(self.categories_file):
            try:
                with open(self.categories_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"カテゴリーファイル読み込みエラー: {e}")
                return self.get_default_categories()
        else:
            # デフォルトカテゴリーを作成
            default_categories = self.get_default_categories()
            self.save_categories(default_categories)
            return default_categories
    
    def save_categories(self, categories: List[Dict]):
        """カテゴリーデータをファイルに保存"""
        try:
            with open(self.categories_file, 'w', encoding='utf-8') as f:
                json.dump(categories, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"カテゴリーファイル保存エラー: {e}")
    
    def get_default_categories(self) -> List[Dict]:
        """デフォルトのeBayカテゴリーリストを返す"""
        return [
            {"id": "11450", "name": "Antiques", "parent_id": "0", "level": "1"},
            {"id": "220", "name": "Art", "parent_id": "0", "level": "1"},
            {"id": "15032", "name": "Baby", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Books", "parent_id": "0", "level": "1"},
            {"id": "12576", "name": "Business & Industrial", "parent_id": "0", "level": "1"},
            {"id": "2984", "name": "Cameras & Photo", "parent_id": "0", "level": "1"},
            {"id": "15032", "name": "Cell Phones & Accessories", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Clothing, Shoes & Accessories", "parent_id": "0", "level": "1"},
            {"id": "11116", "name": "Coins & Paper Money", "parent_id": "0", "level": "1"},
            {"id": "1", "name": "Collectibles", "parent_id": "0", "level": "1"},
            {"id": "293", "name": "Computers/Tablets & Networking", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Consumer Electronics", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Crafts", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Dolls & Bears", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "DVDs & Movies", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Entertainment Memorabilia", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Garden & Outdoor", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Health & Beauty", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Home & Garden", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Jewelry & Watches", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Music", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Musical Instruments & Gear", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Pet Supplies", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Pottery & Glass", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Real Estate", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Sporting Goods", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Sports Mem, Cards & Fan Shop", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Stamps", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Tickets & Experiences", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Toys & Hobbies", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Travel", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Video Games & Consoles", "parent_id": "0", "level": "1"},
            {"id": "11450", "name": "Everything Else", "parent_id": "0", "level": "1"}
        ]
    
    def search_categories(self, query: str, limit: int = 50) -> List[Dict]:
        """カテゴリー名で検索"""
        if not query:
            return self.categories[:limit]
        
        query_lower = query.lower()
        results = []
        
        for category in self.categories:
            if query_lower in category["name"].lower():
                results.append(category)
                if len(results) >= limit:
                    break
        
        return results
    
    def get_category_by_id(self, category_id: str) -> Optional[Dict]:
        """カテゴリーIDでカテゴリーを取得"""
        for category in self.categories:
            if category["id"] == category_id:
                return category
        return None
    
    def get_category_by_name(self, name: str) -> Optional[Dict]:
        """カテゴリー名でカテゴリーを取得"""
        for category in self.categories:
            if category["name"].lower() == name.lower():
                return category
        return None
    
    def add_category(self, category_data: Dict):
        """新しいカテゴリーを追加"""
        # IDの重複チェック
        if not any(cat["id"] == category_data["id"] for cat in self.categories):
            self.categories.append(category_data)
            self.save_categories(self.categories)
            return True
        return False
    
    def update_category(self, category_id: str, category_data: Dict):
        """カテゴリーを更新"""
        for i, category in enumerate(self.categories):
            if category["id"] == category_id:
                self.categories[i] = category_data
                self.save_categories(self.categories)
                return True
        return False
    
    def delete_category(self, category_id: str):
        """カテゴリーを削除"""
        self.categories = [cat for cat in self.categories if cat["id"] != category_id]
        self.save_categories(self.categories)
    
    def get_all_categories(self) -> List[Dict]:
        """全カテゴリーを取得"""
        return self.categories
    
    def get_categories_by_level(self, level: int) -> List[Dict]:
        """指定されたレベル（階層）のカテゴリーを取得"""
        return [cat for cat in self.categories if cat["level"] == str(level)]
    
    def get_child_categories(self, parent_id: str) -> List[Dict]:
        """指定された親カテゴリーの子カテゴリーを取得"""
        return [cat for cat in self.categories if cat["parent_id"] == parent_id]
    
    def get_category_tree(self) -> Dict:
        """カテゴリーの階層構造を取得"""
        tree = {}
        for category in self.categories:
            if category["parent_id"] == "0":
                tree[category["id"]] = {
                    "id": category["id"],
                    "name": category["name"],
                    "level": category["level"],
                    "children": self.get_child_categories(category["id"])
                }
        return tree
