# 🚀 AWS RDS PostgreSQL 手動設定ガイド

## 📋 必要な作業

### 1. AWSコンソールでRDSインスタンスを作成

1. **AWSコンソールにログイン**
   - https://console.aws.amazon.com/rds/
   - リージョン: ap-northeast-1 (東京)

2. **RDSインスタンスを作成**
   - 「データベースの作成」をクリック
   - **エンジンの種類**: PostgreSQL
   - **バージョン**: PostgreSQL 14.9
   - **テンプレート**: 無料利用枠
   - **DB インスタンス識別子**: `ebay-database`
   - **マスターユーザー名**: `ebay_admin`
   - **マスターパスワード**: 強力なパスワードを設定（記録してください）
   - **DB インスタンスクラス**: db.t3.micro
   - **ストレージ**: 20 GiB
   - **VPC**: デフォルトVPC
   - **サブネットグループ**: デフォルト
   - **セキュリティグループ**: 新規作成
     - インバウンドルール: PostgreSQL (5432) - あなたのIP
   - **データベース名**: `ebay_db`
   - **ポート**: 5432

3. **作成完了まで待機** (約10-15分)

### 2. データベースユーザーを作成

RDSインスタンス作成後、以下のSQLを実行：

```sql
-- RDSインスタンスに接続して実行
CREATE USER "ebay-app-user" WITH LOGIN;
GRANT rds_iam TO "ebay-app-user";
GRANT CONNECT ON DATABASE ebay_db TO "ebay-app-user";
GRANT USAGE ON SCHEMA public TO "ebay-app-user";
GRANT CREATE ON SCHEMA public TO "ebay-app-user";
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO "ebay-app-user";
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO "ebay-app-user";
```

### 3. 環境変数を設定

RDSエンドポイントを取得後、以下の環境変数を設定：

```env
RDS_HOST=your-rds-endpoint.region.rds.amazonaws.com
RDS_PORT=5432
DATABASE_NAME=ebay_db
DB_USERNAME=ebay-app-user
DB_PASSWORD=your_password_here
USE_IAM_AUTH=false
```

## 🎯 次のステップ

1. RDSインスタンス作成完了
2. エンドポイントをコピー
3. 環境変数を設定
4. データ移行スクリプトを実行
