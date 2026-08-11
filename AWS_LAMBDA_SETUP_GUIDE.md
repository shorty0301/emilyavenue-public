# AWS Lambda データベース自動バックアップ セットアップガイド

このガイドでは、AWS Lambdaを使用してSQLiteデータベースファイルを自動的にS3にバックアップするシステムの設定手順を説明します。

## 🎯 **目的**

- **24時間365日稼働**: パソコンの電源に関係なく実行
- **完全自動化**: 手動操作不要
- **コスト効率**: 実行時のみ課金（月額約100円）
- **確実性**: AWSのインフラで実行

## 📋 **前提条件**

- AWSアカウントを持っていること
- AWS CLIがインストールされ、設定済みであること
- 既存のS3バケットがあること（または新規作成）

## 🚀 **セットアップ手順**

### **1. IAMロールの作成**

#### **1.1 AWS Management ConsoleでIAMにアクセス**
1. AWS Management Console にログイン
2. IAM サービスに移動
3. 「ロール」-> 「ロールを作成」をクリック

#### **1.2 信頼関係の設定**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

#### **1.3 権限ポリシーの設定**
`lambda_iam_role.json` の内容を使用：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:ListBucket",
        "s3:DeleteObject"
      ],
      "Resource": [
        "arn:aws:s3:::your-ebay-backup-bucket",
        "arn:aws:s3:::your-ebay-backup-bucket/*"
      ]
    }
  ]
}
```

#### **1.4 ロール名の設定**
- **ロール名**: `lambda-s3-backup-role`
- **説明**: `Lambda function for eBay database backup`

### **2. 設定ファイルの更新**

#### **2.1 `lambda_deploy.py` の設定**
```python
# 以下の値を実際の値に変更
role_arn = 'arn:aws:iam::YOUR_ACCOUNT_ID:role/lambda-s3-backup-role'
S3_BUCKET_NAME = 'your-actual-bucket-name'
```

#### **2.2 `lambda_iam_role.json` の設定**
```json
# S3バケット名を実際の名前に変更
"Resource": [
  "arn:aws:s3:::your-actual-bucket-name",
  "arn:aws:s3:::your-actual-bucket-name/*"
]
```

### **3. Lambda関数のデプロイ**

#### **3.1 デプロイメントスクリプトの実行**
```bash
python lambda_deploy.py
```

#### **3.2 デプロイメント確認**
- AWS Management Console -> Lambda サービス
- 関数 `ebay-db-backup` が作成されていることを確認

### **4. CloudWatch Events の設定**

#### **4.1 スケジュール設定**
- **ルール名**: `ebay-db-backup-schedule`
- **スケジュール**: `cron(0 18 * * ? *)` (毎日午前3時 JST)
- **ターゲット**: `ebay-db-backup` Lambda関数

#### **4.2 設定確認**
- AWS Management Console -> CloudWatch -> Events -> Rules
- ルール `ebay-db-backup-schedule` が有効になっていることを確認

## 🧪 **テスト実行**

### **1. 手動テスト**
```bash
# AWS CLIでLambda関数を手動実行
aws lambda invoke --function-name ebay-db-backup response.json
```

### **2. ログ確認**
- AWS Management Console -> CloudWatch -> Log Groups
- `/aws/lambda/ebay-db-backup` でログを確認

### **3. S3バックアップ確認**
- AWS Management Console -> S3
- バケット内に `backups/` フォルダが作成されていることを確認

## 📊 **監視とメンテナンス**

### **1. 実行状況の確認**
- CloudWatch Logs で実行ログを確認
- エラーが発生していないかチェック

### **2. バックアップファイルの確認**
- S3バケット内のバックアップファイルを定期確認
- ファイルサイズや作成日時をチェック

### **3. コスト監視**
- AWS Cost Explorer でLambda実行コストを確認
- 月額約100円程度の想定

## 🔧 **トラブルシューティング**

### **よくある問題**

#### **1. 権限エラー**
```
AccessDenied: User is not authorized to perform: lambda:CreateFunction
```
**解決策**: IAMユーザーにLambda作成権限を追加

#### **2. S3アクセスエラー**
```
AccessDenied: Access Denied
```
**解決策**: IAMロールのS3権限を確認

#### **3. タイムアウトエラー**
```
Task timed out after 300 seconds
```
**解決策**: Lambda関数のタイムアウト設定を調整

### **デバッグ手順**

#### **1. ログの確認**
```bash
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/ebay-db-backup"
```

#### **2. 関数のテスト**
```bash
aws lambda invoke --function-name ebay-db-backup --payload '{}' response.json
```

## 💰 **コスト見積もり**

### **Lambda実行コスト**
- **実行時間**: 約30秒/日
- **メモリ**: 256MB
- **月額**: 約50円

### **S3ストレージコスト**
- **データ量**: 約100MB/月
- **月額**: 約5円

### **CloudWatch Logsコスト**
- **ログ量**: 約1MB/月
- **月額**: 約5円

### **総コスト**
- **月額合計**: 約60円

## 🎉 **完了**

これで、パソコンの電源に関係なく、毎日自動的にデータベースがS3にバックアップされるようになります！

### **次のステップ**
1. 1ヶ月後に帰宅したら、バックアップファイルを確認
2. 必要に応じて復元作業を実行
3. システムの動作状況を確認

## 📞 **サポート**

問題が発生した場合：
1. CloudWatch Logs でエラーログを確認
2. AWS Support に問い合わせ
3. 必要に応じて手動バックアップを実行

