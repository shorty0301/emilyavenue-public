# AWS認証情報設定ガイド

## 🚀 **AWS認証情報の設定**

### **方法1: AWS CLIを使用（推奨）**

#### **1. AWS CLIのインストール**
```bash
# Windows (PowerShell)
winget install Amazon.AWSCLI

# または Chocolatey
choco install awscli

# または 手動ダウンロード
# https://aws.amazon.com/cli/ からダウンロード
```

#### **2. AWS認証情報の設定**
```bash
aws configure
```

以下の情報を入力：
- **AWS Access Key ID**: あなたのアクセスキーID
- **AWS Secret Access Key**: あなたのシークレットキー
- **Default region name**: `ap-northeast-1`
- **Default output format**: `json`

### **方法2: 環境変数を使用**

#### **PowerShellで設定**
```powershell
$env:AWS_ACCESS_KEY_ID="YOUR_ACCESS_KEY_ID"
$env:AWS_SECRET_ACCESS_KEY="YOUR_SECRET_ACCESS_KEY"
$env:AWS_DEFAULT_REGION="ap-northeast-1"
```

#### **Windows環境変数で設定**
1. システムのプロパティ -> 環境変数
2. 新しい環境変数を追加：
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`
   - `AWS_DEFAULT_REGION`

### **方法3: 認証情報ファイルを使用**

#### **認証情報ファイルの作成**
```
C:\Users\haata\.aws\credentials
```

```ini
[default]
aws_access_key_id = YOUR_ACCESS_KEY_ID
aws_secret_access_key = YOUR_SECRET_ACCESS_KEY
```

#### **設定ファイルの作成**
```
C:\Users\haata\.aws\config
```

```ini
[default]
region = ap-northeast-1
output = json
```

## 🔑 **AWS認証情報の取得方法**

### **1. AWS Management Consoleにログイン**
- https://aws.amazon.com/console/

### **2. IAMユーザーの作成**
1. IAM サービスに移動
2. 「ユーザー」-> 「ユーザーを作成」
3. ユーザー名を入力
4. 「プログラムによるアクセス」を選択
5. 「S3FullAccess」ポリシーをアタッチ
6. アクセスキーとシークレットキーをメモ

### **3. 認証情報の保存**
- アクセスキーID
- シークレットアクセスキー
- リージョン: `ap-northeast-1`

## 🧪 **認証情報の確認**

### **テスト実行**
```bash
aws sts get-caller-identity
```

### **S3バケット一覧確認**
```bash
aws s3 ls
```

## 📝 **次のステップ**

1. **AWS認証情報を設定**
2. **S3バケットを作成**
3. **手動バックアップを実行**
4. **AWS Lambda設定**

## 🚨 **セキュリティ注意事項**

- アクセスキーは絶対に公開しない
- 定期的にアクセスキーをローテーション
- 最小限の権限のみ付与
- 環境変数や設定ファイルの権限を適切に設定

