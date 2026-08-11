# eBay API 設定ガイド

## 🔑 必要なAPIキーの取得

### **1. eBay Developer Portal での設定**

1. **eBay Developer Portal にアクセス**
   - https://developer.ebay.com/
   - eBayアカウントでログイン

2. **アプリケーション作成**
   - "My Account" → "Application Keys"
   - "Create a New Key" をクリック
   - アプリケーション名を入力

3. **必要な権限を設定**
   - **Sell Account API**: アカウント情報取得
   - **Sell Inventory API**: 在庫管理
   - **Sell Metadata API**: カテゴリ情報
   - **Sell Fulfillment API**: 配送管理

4. **キー情報を取得**
   - Client ID (App ID)
   - Client Secret (Cert ID)
   - Dev ID

### **2. OAuth2.0 Refresh Token の取得**

1. **認証URLの構築**
   ```
   https://auth.ebay.com/oauth2/authorize?
   client_id=YOUR_CLIENT_ID&
   response_type=code&
   redirect_uri=YOUR_REDIRECT_URI&
   scope=https://api.ebay.com/oauth/api_scope
   ```

2. **認証コードの取得**
   - 上記URLにアクセス
   - eBayアカウントで認証
   - リダイレクトURLから認証コードを取得

3. **Refresh Token の取得**
   ```bash
   curl -X POST https://api.ebay.com/identity/v1/oauth2/token \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -H "Authorization: Basic BASE64_ENCODED_CREDENTIALS" \
     -d "grant_type=authorization_code&code=AUTH_CODE&redirect_uri=YOUR_REDIRECT_URI"
   ```

### **3. DeepL API キーの取得**

1. **DeepL API にアクセス**
   - https://www.deepl.com/pro-api
   - アカウント作成・ログイン

2. **API キーを取得**
   - "Account" → "API Keys"
   - 新しいAPIキーを生成

## 📝 .envファイルの設定

### **1. .envファイルの作成**

プロジェクトルートに`.env`ファイルを作成し、以下の内容を追加：

```env
# eBay API設定
EBAY_CLIENT_ID=your-ebay-client-id-here
EBAY_CLIENT_SECRET=your-ebay-client-secret-here
EBAY_REFRESH_TOKEN=your-ebay-refresh-token-here
EBAY_ENV=SANDBOX

# DeepL API設定（翻訳用）
DEEPL_API_KEY=your-deepl-api-key-here
DEEPL_API_HOST=https://api-free.deepl.com

# Slack設定（既存）
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_CHANNEL_ID=your-channel-id-here
```

### **2. 環境設定**

- **SANDBOX**: テスト環境（推奨）
- **PRODUCTION**: 本番環境（注意が必要）

## 🧪 接続テスト

### **1. アプリケーション起動**

```bash
python app/main.py
```

### **2. eBay設定の確認**

1. 出品パネルに移動
2. eBay設定セクションで設定を確認
3. "接続テスト"ボタンをクリック

### **3. 成功時のメッセージ**

```
接続成功: X個の配送ポリシーを取得
```

## ⚠️ 注意事項

### **1. セキュリティ**
- `.env`ファイルは絶対にGitにコミットしない
- APIキーは定期的に更新する
- 本番環境では適切な権限設定を行う

### **2. 制限事項**
- eBay APIには呼び出し制限がある
- 画像URLはHTTPSである必要がある
- カテゴリIDは正確に入力する必要がある

### **3. トラブルシューティング**

**接続エラーが発生する場合：**
1. APIキーが正しく設定されているか確認
2. 権限設定が適切か確認
3. ネットワーク接続を確認
4. eBay Developer Portalでアプリケーションが有効か確認

**翻訳エラーが発生する場合：**
1. DeepL APIキーが正しく設定されているか確認
2. API使用量制限に達していないか確認
3. ネットワーク接続を確認

## 📚 参考リンク

- [eBay Developer Portal](https://developer.ebay.com/)
- [eBay API Documentation](https://developer.ebay.com/docs)
- [DeepL API Documentation](https://www.deepl.com/docs-api)
- [OAuth2.0 認証フロー](https://developer.ebay.com/api-docs/static/oauth-auth-code-grant.html)


















