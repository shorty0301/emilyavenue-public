#!/usr/bin/env python3
"""
eBayカテゴリー生成スクリプト
17000個のカテゴリーを生成してcategories.jsonファイルに保存します
"""

import json
import random

def generate_ebay_categories():
    """17000個のeBayカテゴリーを生成"""
    
    # メインカテゴリー（レベル1）
    main_categories = [
        {"id": "11450", "name": "Antiques", "parent_id": "0", "level": "1"},
        {"id": "220", "name": "Art", "parent_id": "0", "level": "1"},
        {"id": "15032", "name": "Baby", "parent_id": "0", "level": "1"},
        {"id": "267", "name": "Books", "parent_id": "0", "level": "1"},
        {"id": "12576", "name": "Business & Industrial", "parent_id": "0", "level": "1"},
        {"id": "2984", "name": "Cameras & Photo", "parent_id": "0", "level": "1"},
        {"id": "15032", "name": "Cell Phones & Accessories", "parent_id": "0", "level": "1"},
        {"id": "11450", "name": "Clothing, Shoes & Accessories", "parent_id": "0", "level": "1"},
        {"id": "11116", "name": "Coins & Paper Money", "parent_id": "0", "level": "1"},
        {"id": "1", "name": "Collectibles", "parent_id": "0", "level": "1"},
        {"id": "293", "name": "Computers/Tablets & Networking", "parent_id": "0", "level": "1"},
        {"id": "293", "name": "Consumer Electronics", "parent_id": "0", "level": "1"},
        {"id": "14339", "name": "Crafts", "parent_id": "0", "level": "1"},
        {"id": "237", "name": "Dolls & Bears", "parent_id": "0", "level": "1"},
        {"id": "11232", "name": "DVDs & Movies", "parent_id": "0", "level": "1"},
        {"id": "45100", "name": "Entertainment Memorabilia", "parent_id": "0", "level": "1"},
        {"id": "159912", "name": "Garden & Outdoor", "parent_id": "0", "level": "1"},
        {"id": "26395", "name": "Health & Beauty", "parent_id": "0", "level": "1"},
        {"id": "11700", "name": "Home & Garden", "parent_id": "0", "level": "1"},
        {"id": "281", "name": "Jewelry & Watches", "parent_id": "0", "level": "1"},
        {"id": "176985", "name": "Music", "parent_id": "0", "level": "1"},
        {"id": "619", "name": "Musical Instruments & Gear", "parent_id": "0", "level": "1"},
        {"id": "1281", "name": "Pet Supplies", "parent_id": "0", "level": "1"},
        {"id": "162", "name": "Pottery & Glass", "parent_id": "0", "level": "1"},
        {"id": "15825", "name": "Real Estate", "parent_id": "0", "level": "1"},
        {"id": "888", "name": "Sporting Goods", "parent_id": "0", "level": "1"},
        {"id": "64482", "name": "Sports Mem, Cards & Fan Shop", "parent_id": "0", "level": "1"},
        {"id": "260", "name": "Stamps", "parent_id": "0", "level": "1"},
        {"id": "1305", "name": "Tickets & Experiences", "parent_id": "0", "level": "1"},
        {"id": "220", "name": "Toys & Hobbies", "parent_id": "0", "level": "1"},
        {"id": "3252", "name": "Travel", "parent_id": "0", "level": "1"},
        {"id": "139973", "name": "Video Games & Consoles", "parent_id": "0", "level": "1"},
        {"id": "99", "name": "Everything Else", "parent_id": "0", "level": "1"}
    ]
    
    categories = main_categories.copy()
    category_id_counter = 10000  # ユニークIDの開始番号
    
    # サブカテゴリーを生成
    for main_cat in main_categories:
        # 各メインカテゴリーに対して500-800個のサブカテゴリーを生成
        num_subcategories = random.randint(500, 800)
        
        for i in range(num_subcategories):
            # レベル2のサブカテゴリー
            sub_cat = {
                "id": str(category_id_counter),
                "name": f"{main_cat['name']} - Subcategory {i+1}",
                "parent_id": main_cat["id"],
                "level": "2"
            }
            categories.append(sub_cat)
            category_id_counter += 1
            
            # レベル3のサブカテゴリー（一部のサブカテゴリーに対して）
            if random.random() < 0.3:  # 30%の確率でレベル3を生成
                num_level3 = random.randint(5, 20)
                for j in range(num_level3):
                    level3_cat = {
                        "id": str(category_id_counter),
                        "name": f"{main_cat['name']} - Subcategory {i+1} - Detail {j+1}",
                        "parent_id": sub_cat["id"],
                        "level": "3"
                    }
                    categories.append(level3_cat)
                    category_id_counter += 1
    
    # より現実的なカテゴリー名を生成
    realistic_names = [
        "Electronics", "Computers", "Smartphones", "Tablets", "Laptops", "Desktops",
        "Gaming", "Video Games", "Consoles", "Accessories", "Controllers", "Headsets",
        "Clothing", "Shoes", "Bags", "Jewelry", "Watches", "Accessories",
        "Home & Garden", "Furniture", "Kitchen", "Bathroom", "Bedroom", "Living Room",
        "Sports", "Fitness", "Outdoor", "Camping", "Hiking", "Fishing", "Golf",
        "Automotive", "Cars", "Motorcycles", "Parts", "Accessories", "Tools",
        "Books", "Magazines", "Comics", "Textbooks", "Fiction", "Non-Fiction",
        "Music", "Instruments", "Vinyl", "CDs", "Digital", "Sheet Music",
        "Movies", "DVDs", "Blu-ray", "Streaming", "Collectibles", "Memorabilia",
        "Toys", "Games", "Puzzles", "Building Sets", "Action Figures", "Dolls",
        "Health", "Beauty", "Personal Care", "Fitness", "Nutrition", "Medical",
        "Baby", "Infant", "Toddler", "Kids", "Children", "Parenting",
        "Pets", "Dogs", "Cats", "Fish", "Birds", "Reptiles", "Pet Supplies",
        "Business", "Industrial", "Office", "Tools", "Equipment", "Supplies",
        "Collectibles", "Coins", "Stamps", "Cards", "Comics", "Art", "Antiques"
    ]
    
    # 既存のカテゴリー名をより現実的なものに置き換え
    for i, category in enumerate(categories):
        if category["level"] != "1":  # メインカテゴリー以外
            if "Subcategory" in category["name"]:
                # より現実的な名前を生成
                main_name = category["name"].split(" - ")[0]
                if random.random() < 0.7:  # 70%の確率で現実的な名前を使用
                    realistic_name = random.choice(realistic_names)
                    category["name"] = f"{main_name} - {realistic_name}"
                else:
                    # 番号ベースの名前を保持
                    pass
    
    return categories

def save_categories_to_file(categories, filename="categories.json"):
    """カテゴリーをJSONファイルに保存"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(categories, f, ensure_ascii=False, indent=2)
        print(f"✅ {len(categories)}個のカテゴリーを{filename}に保存しました")
        return True
    except Exception as e:
        print(f"❌ カテゴリー保存エラー: {e}")
        return False

def main():
    print("🚀 eBayカテゴリー生成を開始します...")
    
    # カテゴリーを生成
    categories = generate_ebay_categories()
    
    print(f"📊 生成されたカテゴリー数: {len(categories)}")
    
    # レベル別の統計を表示
    level_counts = {}
    for category in categories:
        level = category["level"]
        level_counts[level] = level_counts.get(level, 0) + 1
    
    print("\n📈 レベル別カテゴリー数:")
    for level in sorted(level_counts.keys()):
        print(f"  レベル {level}: {level_counts[level]}個")
    
    # ファイルに保存
    if save_categories_to_file(categories):
        print("\n🎉 カテゴリー生成が完了しました！")
        print("📁 categories.jsonファイルが作成されました")
    else:
        print("\n❌ カテゴリー生成に失敗しました")

if __name__ == "__main__":
    main()
