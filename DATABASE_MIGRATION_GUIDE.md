# 🗄️ SQLite → AWS RDS PostgreSQL 移行ガイド

## 📋 移行の必要性

### 現在の問題点
- **SQLiteファイル**: `inventory.db`, `y.db`, `sales.db`
- **データ損失リスク**: サーバークラッシュ時にデータが失われる可能性
- **同時アクセス問題**: 複数ユーザーが同時にアクセスできない
- **バックアップの複雑さ**: ファイルベースのため自動バックアップが困難

### AWS RDS PostgreSQL の利点
- **高可用性**: 自動バックアップとリカバリ
- **スケーラビリティ**: 必要に応じて容量を拡張
- **セキュリティ**: IAM認証で安全なアクセス
- **監視**: CloudWatchでの詳細な監視

## 🚀 移行手順

### ステップ1: AWS環境の準備

```bash
# 1. AWS認証情報を設定
python setup_aws_credentials.py

# 2. IAM認証対応データベース環境を作成
python setup_aws_iam_database.py
```

### ステップ2: データの移行

```bash
# 3. 既存データをPostgreSQLに移行
python migrate_sqlite_to_postgresql.py
```

### ステップ3: アプリケーションの更新

```bash
# 4. 環境変数を更新
cp aws_iam_env_template.txt .env
# .envファイルを編集してRDSエンドポイントを設定

# 5. 接続テスト
python database_manager.py
```

## 📊 移行前後の比較

| 項目 | SQLite (現在) | AWS RDS PostgreSQL (移行後) |
|------|---------------|---------------------------|
| **データ保存** | ローカルファイル | クラウドデータベース |
| **可用性** | サーバー依存 | 99.95% SLA |
| **バックアップ** | 手動 | 自動 (7日間保持) |
| **同時アクセス** | 制限あり | 無制限 |
| **スケーラビリティ** | 制限あり | 自動拡張 |
| **セキュリティ** | ファイル権限 | IAM認証 + 暗号化 |
| **監視** | なし | CloudWatch監視 |

## 🔧 移行後の設定

### 環境変数の更新
```env
# 新しいPostgreSQL設定
RDS_HOST=your-rds-endpoint.region.rds.amazonaws.com
RDS_PORT=5432
DATABASE_NAME=ebay_db
DB_USERNAME=ebay-app-user
USE_IAM_AUTH=true
IAM_ROLE_ARN=arn:aws:iam::YOUR_ACCOUNT_ID:role/ebay-app-role

# 従来のSQLite設定は削除
# DATABASE_URL=sqlite:///inventory.db  # ← この行を削除
```

### アプリケーションの変更点
- `inventory_database.py` → `database_manager.py` に置き換え
- IAM認証による安全なデータベースアクセス
- 自動バックアップとリカバリ機能

## 💰 コスト予想

### AWS RDS PostgreSQL (db.t3.micro)
- **月額料金**: 約$15-20 (約2,000-3,000円)
- **ストレージ**: 20GB 無料、追加分は$0.115/GB
- **バックアップ**: 7日間無料

### メリット
- データ損失リスクの大幅削減
- 24/7の可用性
- 自動スケーリング
- セキュリティの向上

## ⚠️ 注意事項

1. **移行前のバックアップ**: 必ずSQLiteファイルをバックアップ
2. **テスト環境での確認**: 本番移行前にテスト環境で動作確認
3. **ダウンタイム**: 移行中はサービス停止が必要（約30分）
4. **コスト管理**: 不要な場合はRDSインスタンスを停止

## 🆘 トラブルシューティング

### よくある問題

1. **接続エラー**
   ```bash
   # IAM認証トークンの確認
   aws rds generate-db-auth-token --hostname your-endpoint --port 5432 --username ebay-app-user
   ```

2. **権限エラー**
   ```bash
   # IAMロールの確認
   aws iam get-role --role-name ebay-app-role
   ```

3. **データベース接続テスト**
   ```bash
   python database_manager.py
   ```

## 📞 サポート

移行で問題が発生した場合：
1. ログファイルを確認
2. AWS CloudWatchでエラーを確認
3. 必要に応じてサポートに連絡
