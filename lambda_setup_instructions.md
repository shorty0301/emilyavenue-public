# AWS Lambda セットアップ手順（簡易版）

## 🚀 **今すぐ実行できる手順**

### **1. AWS Management Console での設定**

#### **Step 1: IAMロールの作成**
1. AWS Management Console にログイン
2. IAM サービスに移動
3. 「ロール」-> 「ロールを作成」
4. **信頼されたエンティティタイプ**: AWS のサービス
5. **サービス**: Lambda
6. **ロール名**: `lambda-s3-backup-role`
7. **権限ポリシー**: 以下の2つをアタッチ
   - `AWSLambdaBasicExecutionRole`
   - カスタムポリシー（S3アクセス用）

#### **Step 2: カスタムポリシーの作成**
```json
{
  "Version": "2012-10-17",
  "Statement": [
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

#### **Step 3: Lambda関数の作成**
1. Lambda サービスに移動
2. 「関数の作成」
3. **関数名**: `ebay-db-backup`
4. **ランタイム**: Python 3.9
5. **実行ロール**: 作成した `lambda-s3-backup-role`
6. **コード**: `lambda_backup.py` の内容をコピー&ペースト

#### **Step 4: 環境変数の設定**
- `S3_BUCKET_NAME`: 実際のS3バケット名
- `AWS_REGION`: `ap-northeast-1`

#### **Step 5: CloudWatch Events の設定**
1. CloudWatch サービスに移動
2. 「イベント」-> 「ルール」
3. 「ルールの作成」
4. **ルール名**: `ebay-db-backup-schedule`
5. **スケジュール式**: `cron(0 18 * * ? *)`
6. **ターゲット**: Lambda関数 `ebay-db-backup`

### **2. 設定ファイルの更新**

#### **`lambda_deploy.py` の修正**
```python
# 以下の行を修正
role_arn = 'arn:aws:iam::YOUR_ACCOUNT_ID:role/lambda-s3-backup-role'
S3_BUCKET_NAME = 'your-actual-bucket-name'
```

#### **アカウントIDの確認方法**
```bash
aws sts get-caller-identity --query Account --output text
```

### **3. テスト実行**

#### **手動テスト**
```bash
aws lambda invoke --function-name ebay-db-backup response.json
```

#### **ログ確認**
```bash
aws logs describe-log-streams --log-group-name "/aws/lambda/ebay-db-backup"
```

## 📋 **チェックリスト**

- [ ] IAMロール `lambda-s3-backup-role` を作成
- [ ] S3アクセス権限をロールにアタッチ
- [ ] Lambda関数 `ebay-db-backup` を作成
- [ ] 環境変数 `S3_BUCKET_NAME` を設定
- [ ] CloudWatch Events ルールを作成
- [ ] 手動テストを実行
- [ ] ログでエラーがないことを確認
- [ ] S3バケットにバックアップファイルが作成されることを確認

## 🎯 **完了後の確認**

### **1. 自動実行の確認**
- 翌日の午前3時に自動実行されることを確認
- CloudWatch Logs で実行ログを確認

### **2. バックアップファイルの確認**
- S3バケット内に `backups/` フォルダが作成されることを確認
- データベースファイルが正常にアップロードされることを確認

### **3. コストの確認**
- AWS Cost Explorer でLambda実行コストを確認
- 月額約100円程度の想定

## 🚨 **緊急時の対応**

### **バックアップが取れない場合**
1. 手動でS3バックアップを実行
2. CloudWatch Logs でエラーを確認
3. IAM権限を再確認
4. Lambda関数の設定を再確認

### **復元が必要な場合**
```bash
aws s3 cp s3://your-bucket/backups/20231201_030000/sales.db ./sales.db
```

## 💡 **ヒント**

- **スケジュール式**: `cron(0 18 * * ? *)` は毎日午前3時（JST）
- **タイムアウト**: Lambda関数のタイムアウトを300秒に設定
- **メモリ**: 256MBで十分
- **ログレベル**: INFOレベルでログを出力

これで、1ヶ月留守にしても確実にデータベースがバックアップされます！

