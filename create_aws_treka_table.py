#!/usr/bin/env python3
"""
AWS環境でのトレカカードテーブル作成スクリプト
"""

import os
import sys
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
import logging

# 環境変数を読み込み
load_dotenv()

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_treka_table_aws():
    """AWS環境でトレカカードテーブルを作成"""
    
    # データベース接続情報
    db_config = {
        'host': os.getenv('RDS_HOST'),
        'port': int(os.getenv('RDS_PORT', 5432)),
        'database': os.getenv('DATABASE_NAME', 'ebay_db'),
        'user': os.getenv('DB_USERNAME'),
        'password': os.getenv('DB_PASSWORD')
    }
    
    # IAM認証を使用するかどうか
    use_iam_auth = os.getenv('USE_IAM_AUTH', 'false').lower() == 'true'
    iam_role_arn = os.getenv('IAM_ROLE_ARN')
    
    try:
        # データベース接続
        if use_iam_auth and iam_role_arn:
            # IAM認証を使用
            import boto3
            session = boto3.Session()
            rds_client = session.client('rds')
            
            password = rds_client.generate_db_auth_token(
                DBHostname=db_config['host'],
                Port=db_config['port'],
                DBUsername=db_config['user']
            )
            
            conn = psycopg2.connect(
                host=db_config['host'],
                port=db_config['port'],
                database=db_config['database'],
                user=db_config['user'],
                password=password,
                sslmode='require',
                cursor_factory=RealDictCursor
            )
        else:
            # 従来の認証情報を使用
            conn = psycopg2.connect(
                host=db_config['host'],
                port=db_config['port'],
                database=db_config['database'],
                user=db_config['user'],
                password=db_config['password'],
                sslmode='require',
                cursor_factory=RealDictCursor
            )
        
        cursor = conn.cursor()
        
        # トレカカードテーブルを作成
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS treka_cards (
            id SERIAL PRIMARY KEY,
            card_name VARCHAR(255) NOT NULL,
            card_number VARCHAR(100),
            character VARCHAR(255),
            series VARCHAR(255),
            rarity VARCHAR(100),
            image_url TEXT,
            quantity INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor.execute(create_table_sql)
        logger.info("✅ トレカカードテーブルを作成しました")
        
        # インデックスを作成
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_treka_cards_card_name ON treka_cards(card_name);",
            "CREATE INDEX IF NOT EXISTS idx_treka_cards_series ON treka_cards(series);",
            "CREATE INDEX IF NOT EXISTS idx_treka_cards_rarity ON treka_cards(rarity);",
            "CREATE INDEX IF NOT EXISTS idx_treka_cards_card_number ON treka_cards(card_number);"
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        logger.info("✅ インデックスを作成しました")
        
        # 変更をコミット
        conn.commit()
        
        # テーブル構造を確認
        cursor.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = 'treka_cards'
            ORDER BY ordinal_position;
        """)
        
        columns = cursor.fetchall()
        logger.info("📋 テーブル構造:")
        for col in columns:
            logger.info(f"   {col['column_name']}: {col['data_type']} (nullable: {col['is_nullable']})")
        
        # 既存データの確認
        cursor.execute("SELECT COUNT(*) as count FROM treka_cards;")
        count_result = cursor.fetchone()
        logger.info(f"📊 現在のカード数: {count_result['count']}枚")
        
        logger.info("✅ AWS環境でのトレカカードテーブル作成が完了しました")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ エラーが発生しました: {e}")
        if 'conn' in locals():
            conn.rollback()
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def test_treka_manager():
    """トレカマネージャーのテスト"""
    try:
        from treka_cards_manager_aws import TrekaCardsManagerAWS
        
        manager = TrekaCardsManagerAWS()
        
        # 接続テスト
        if manager.test_connection():
            logger.info("✅ データベース接続テスト成功")
            
            # テストカードの追加
            test_card = {
                'card_name': 'AWSテストカード',
                'card_number': 'ST01-001',
                'character': 'テストキャラクター',
                'series': '受け継がれる意志',
                'rarity': 'SEC',
                'image_url': 'https://via.placeholder.com/200x280/FFD700/000000?text=AWS+Test',
                'quantity': 1
            }
            
            result = manager.add_card(test_card)
            if result['success']:
                logger.info(f"✅ テストカード追加成功: ID {result['card_id']}")
                
                # 追加したカードを取得
                all_cards = manager.get_all_cards()
                if all_cards['success']:
                    logger.info(f"✅ 全カード取得成功: {len(all_cards['data'])}枚")
                    
                    # テストカードを削除
                    delete_result = manager.delete_card(result['card_id'])
                    if delete_result['success']:
                        logger.info("✅ テストカード削除成功")
                    else:
                        logger.error(f"❌ テストカード削除失敗: {delete_result['error']}")
                else:
                    logger.error(f"❌ 全カード取得失敗: {all_cards['error']}")
            else:
                logger.error(f"❌ テストカード追加失敗: {result['error']}")
        else:
            logger.error("❌ データベース接続テスト失敗")
            
    except Exception as e:
        logger.error(f"❌ トレカマネージャーテストエラー: {e}")

def main():
    """メイン処理"""
    logger.info("🚀 AWS環境でのトレカカードテーブル作成開始...")
    
    # 必要な環境変数の確認
    required_vars = ['RDS_HOST', 'DB_USERNAME']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"❌ 必要な環境変数が設定されていません: {missing_vars}")
        return False
    
    # 1. テーブル作成
    if not create_treka_table_aws():
        logger.error("❌ テーブル作成に失敗しました")
        return False
    
    # 2. トレカマネージャーのテスト
    test_treka_manager()
    
    logger.info("✅ AWS環境でのトレカカードテーブル作成完了！")
    logger.info("🌐 アプリケーションを再起動してください")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
