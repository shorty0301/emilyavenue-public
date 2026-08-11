#!/usr/bin/env python3
"""
SQLite → AWS RDS PostgreSQL データ移行スクリプト
"""

import sqlite3
import os
import logging
from datetime import datetime
from typing import List, Dict, Any
from database_manager import DatabaseManager

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SQLiteToPostgreSQLMigrator:
    """SQLiteからPostgreSQLへのデータ移行クラス"""
    
    def __init__(self):
        self.sqlite_files = ['inventory.db', 'y.db', 'sales.db']
        self.postgres_manager = None
        
        # PostgreSQLデータベース管理クラスを初期化
        try:
            self.postgres_manager = DatabaseManager()
            logger.info("✅ PostgreSQLデータベース管理クラスを初期化しました")
        except Exception as e:
            logger.error(f"❌ PostgreSQLデータベース管理クラスの初期化に失敗: {e}")
            raise
    
    def check_sqlite_files(self) -> Dict[str, bool]:
        """SQLiteファイルの存在確認"""
        logger.info("🔍 SQLiteファイルの存在確認中...")
        
        file_status = {}
        for db_file in self.sqlite_files:
            exists = os.path.exists(db_file)
            file_status[db_file] = exists
            
            if exists:
                size = os.path.getsize(db_file)
                logger.info(f"✅ {db_file}: 存在 ({size:,} bytes)")
            else:
                logger.warning(f"⚠️ {db_file}: 存在しません")
        
        return file_status
    
    def get_sqlite_schema(self, db_file: str) -> Dict[str, List[str]]:
        """SQLiteデータベースのスキーマを取得"""
        logger.info(f"📋 {db_file} のスキーマを取得中...")
        
        schema = {}
        try:
            with sqlite3.connect(db_file) as conn:
                cursor = conn.cursor()
                
                # テーブル一覧を取得
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = cursor.fetchall()
                
                for table in tables:
                    table_name = table[0]
                    
                    # テーブル構造を取得
                    cursor.execute(f"PRAGMA table_info({table_name});")
                    columns = cursor.fetchall()
                    
                    schema[table_name] = [col[1] for col in columns]  # カラム名のみ取得
                    
                    logger.info(f"   📊 {table_name}: {len(columns)} columns")
        
        except Exception as e:
            logger.error(f"❌ スキーマ取得エラー ({db_file}): {e}")
        
        return schema
    
    def migrate_inventory_data(self) -> int:
        """在庫データを移行"""
        logger.info("📦 在庫データの移行を開始...")
        
        migrated_count = 0
        
        for db_file in ['inventory.db', 'y.db']:
            if not os.path.exists(db_file):
                logger.warning(f"⚠️ {db_file} が存在しないためスキップ")
                continue
            
            try:
                with sqlite3.connect(db_file) as sqlite_conn:
                    sqlite_cursor = sqlite_conn.cursor()
                    
                    # inventoryテーブルからデータを取得
                    try:
                        sqlite_cursor.execute("SELECT * FROM inventory;")
                        rows = sqlite_cursor.fetchall()
                        
                        # カラム名を取得
                        column_names = [description[0] for description in sqlite_cursor.description]
                        logger.info(f"📊 {db_file}: {len(rows)} 件の在庫データを発見")
                        
                        # PostgreSQLに移行
                        for row in rows:
                            try:
                                # データを辞書に変換
                                row_data = dict(zip(column_names, row))
                                
                                # PostgreSQLの形式に合わせて調整
                                product_data = {
                                    'product_name': row_data.get('product_name', ''),
                                    'sku': row_data.get('sku', ''),
                                    'ebay_item_id': row_data.get('ebay_item_id', ''),
                                    'url': row_data.get('url', ''),
                                    'site': row_data.get('site', ''),
                                    'current_price': row_data.get('current_price'),
                                    'current_stock': row_data.get('current_stock', ''),
                                    'category': row_data.get('category', ''),
                                    'note': row_data.get('note', '')
                                }
                                
                                # PostgreSQLに挿入
                                with self.postgres_manager.get_connection() as pg_conn:
                                    with pg_conn.cursor() as pg_cursor:
                                        pg_cursor.execute("""
                                            INSERT INTO inventory (
                                                product_name, sku, ebay_item_id, url, site, 
                                                current_price, current_stock, category, note,
                                                created_at, updated_at
                                            ) VALUES (
                                                %(product_name)s, %(sku)s, %(ebay_item_id)s, %(url)s, %(site)s,
                                                %(current_price)s, %(current_stock)s, %(category)s, %(note)s,
                                                COALESCE(%(created_at)s, CURRENT_TIMESTAMP), CURRENT_TIMESTAMP
                                            ) ON CONFLICT (sku) DO UPDATE SET
                                                current_price = EXCLUDED.current_price,
                                                current_stock = EXCLUDED.current_stock,
                                                updated_at = CURRENT_TIMESTAMP
                                        """, product_data)
                                        
                                        pg_conn.commit()
                                        migrated_count += 1
                                        
                            except Exception as e:
                                logger.error(f"❌ データ移行エラー: {e}")
                                continue
                    
                    except sqlite3.OperationalError as e:
                        if "no such table: inventory" in str(e):
                            logger.warning(f"⚠️ {db_file} にinventoryテーブルが存在しません")
                        else:
                            logger.error(f"❌ SQLiteエラー ({db_file}): {e}")
                        continue
            
            except Exception as e:
                logger.error(f"❌ ファイル処理エラー ({db_file}): {e}")
                continue
        
        logger.info(f"✅ 在庫データ移行完了: {migrated_count} 件")
        return migrated_count
    
    def migrate_sales_data(self) -> int:
        """売上データを移行"""
        logger.info("💰 売上データの移行を開始...")
        
        migrated_count = 0
        
        if not os.path.exists('sales.db'):
            logger.warning("⚠️ sales.db が存在しないためスキップ")
            return 0
        
        try:
            with sqlite3.connect('sales.db') as sqlite_conn:
                sqlite_cursor = sqlite_conn.cursor()
                
                # テーブル一覧を確認
                sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = sqlite_cursor.fetchall()
                
                logger.info(f"📊 sales.db のテーブル: {[t[0] for t in tables]}")
                
                # 各テーブルからデータを取得
                for table in tables:
                    table_name = table[0]
                    
                    try:
                        sqlite_cursor.execute(f"SELECT * FROM {table_name};")
                        rows = sqlite_cursor.fetchall()
                        
                        if not rows:
                            continue
                        
                        # カラム名を取得
                        column_names = [description[0] for description in sqlite_cursor.description]
                        logger.info(f"📊 {table_name}: {len(rows)} 件のデータを発見")
                        
                        # PostgreSQLに売上テーブルを作成（必要に応じて）
                        with self.postgres_manager.get_connection() as pg_conn:
                            with pg_conn.cursor() as pg_cursor:
                                # 売上テーブルを作成
                                pg_cursor.execute(f"""
                                    CREATE TABLE IF NOT EXISTS {table_name} (
                                        id SERIAL PRIMARY KEY,
                                        data JSONB,
                                        migrated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                                    );
                                """)
                                
                                # データを移行（JSONBとして保存）
                                for row in rows:
                                    row_data = dict(zip(column_names, row))
                                    
                                    pg_cursor.execute(f"""
                                        INSERT INTO {table_name} (data) VALUES (%s);
                                    """, (json.dumps(row_data),))
                                    
                                    migrated_count += 1
                                
                                pg_conn.commit()
                    
                    except Exception as e:
                        logger.error(f"❌ テーブル移行エラー ({table_name}): {e}")
                        continue
        
        except Exception as e:
            logger.error(f"❌ sales.db 処理エラー: {e}")
        
        logger.info(f"✅ 売上データ移行完了: {migrated_count} 件")
        return migrated_count
    
    def create_backup(self) -> str:
        """SQLiteファイルのバックアップを作成"""
        logger.info("💾 SQLiteファイルのバックアップを作成中...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = f"sqlite_backup_{timestamp}"
        
        try:
            os.makedirs(backup_dir, exist_ok=True)
            
            for db_file in self.sqlite_files:
                if os.path.exists(db_file):
                    backup_file = os.path.join(backup_dir, db_file)
                    
                    # ファイルをコピー
                    import shutil
                    shutil.copy2(db_file, backup_file)
                    logger.info(f"✅ {db_file} → {backup_file}")
            
            logger.info(f"✅ バックアップ完了: {backup_dir}")
            return backup_dir
            
        except Exception as e:
            logger.error(f"❌ バックアップ作成エラー: {e}")
            return ""
    
    def verify_migration(self) -> Dict[str, int]:
        """移行結果を検証"""
        logger.info("🔍 移行結果を検証中...")
        
        verification_results = {}
        
        try:
            with self.postgres_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 在庫データ数を確認
                    cursor.execute("SELECT COUNT(*) FROM inventory;")
                    inventory_count = cursor.fetchone()['count']
                    verification_results['inventory'] = inventory_count
                    
                    # 価格履歴数を確認
                    cursor.execute("SELECT COUNT(*) FROM price_history;")
                    price_history_count = cursor.fetchone()['count']
                    verification_results['price_history'] = price_history_count
                    
                    # 売上テーブル数を確認
                    cursor.execute("""
                        SELECT COUNT(*) FROM information_schema.tables 
                        WHERE table_schema = 'public' AND table_name LIKE '%sales%';
                    """)
                    sales_tables_count = cursor.fetchone()['count']
                    verification_results['sales_tables'] = sales_tables_count
                    
                    logger.info(f"✅ 検証結果:")
                    logger.info(f"   📦 在庫データ: {inventory_count} 件")
                    logger.info(f"   📈 価格履歴: {price_history_count} 件")
                    logger.info(f"   💰 売上テーブル: {sales_tables_count} 個")
        
        except Exception as e:
            logger.error(f"❌ 検証エラー: {e}")
        
        return verification_results
    
    def run_migration(self) -> bool:
        """完全な移行プロセスを実行"""
        try:
            logger.info("🚀 SQLite → PostgreSQL 移行を開始...")
            
            # 1. SQLiteファイルの確認
            file_status = self.check_sqlite_files()
            
            # 2. バックアップの作成
            backup_dir = self.create_backup()
            if not backup_dir:
                logger.error("❌ バックアップ作成に失敗したため移行を中止")
                return False
            
            # 3. PostgreSQL接続テスト
            if not self.postgres_manager.test_connection():
                logger.error("❌ PostgreSQL接続テストに失敗")
                return False
            
            # 4. テーブルの作成
            self.postgres_manager.create_tables()
            
            # 5. データの移行
            inventory_count = self.migrate_inventory_data()
            sales_count = self.migrate_sales_data()
            
            # 6. 移行結果の検証
            verification_results = self.verify_migration()
            
            # 7. 移行完了レポート
            logger.info("\n" + "="*60)
            logger.info("🎉 移行完了レポート")
            logger.info("="*60)
            logger.info(f"📦 移行された在庫データ: {inventory_count} 件")
            logger.info(f"💰 移行された売上データ: {sales_count} 件")
            logger.info(f"💾 バックアップディレクトリ: {backup_dir}")
            logger.info(f"✅ 検証結果: {verification_results}")
            logger.info("\n📋 次のステップ:")
            logger.info("1. .envファイルを更新してRDSエンドポイントを設定")
            logger.info("2. アプリケーションでPostgreSQL接続をテスト")
            logger.info("3. 問題がなければSQLiteファイルを削除")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 移行プロセスエラー: {e}")
            return False

def main():
    """メイン実行関数"""
    try:
        print("🗄️ SQLite → AWS RDS PostgreSQL 移行ツール")
        print("="*60)
        
        # 環境変数の確認
        required_vars = ['RDS_HOST', 'DB_USERNAME', 'DB_PASSWORD', 'DATABASE_NAME']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            print(f"❌ 必要な環境変数が設定されていません: {missing_vars}")
            print("\n📋 設定手順:")
            print("1. RDSエンドポイントを設定")
            print("2. データベース認証情報を設定")
            return
        
        # 移行クラスの初期化
        migrator = SQLiteToPostgreSQLMigrator()
        
        # 移行の実行
        success = migrator.run_migration()
        
        if success:
            print("\n🎉 移行が正常に完了しました！")
            print("✅ これで安全なAWS RDS PostgreSQLデータベースを使用できます")
        else:
            print("\n❌ 移行に失敗しました")
            print("🔧 エラーログを確認して問題を解決してください")
    
    except Exception as e:
        logger.error(f"移行ツール実行エラー: {e}")

if __name__ == "__main__":
    main()
