
# AWS EC2 + RDS デプロイメント手順

## 1. AWS EC2インスタンスの作成
1. AWS Management Console → EC2
2. 「インスタンスを起動」
3. 設定:
   - AMI: Ubuntu Server 22.04 LTS
   - インスタンスタイプ: t3.medium以上
   - ストレージ: 20GB以上
   - セキュリティグループ: SSH(22), HTTP(80), HTTPS(443)

## 2. RDSデータベースの作成
1. AWS Management Console → RDS
2. 「データベースを作成」
3. 設定:
   - エンジン: PostgreSQL
   - インスタンスクラス: db.t3.micro
   - データベース名: ebay_db

## 3. EC2インスタンスへの接続
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

## 4. アプリケーションのデプロイ
```bash
# デプロイメントパッケージをアップロード
scp -i your-key.pem aws_deployment.zip ubuntu@your-ec2-ip:~/

# EC2インスタンスで実行
ssh -i your-key.pem ubuntu@your-ec2-ip
unzip aws_deployment.zip
chmod +x aws_setup.sh
sudo ./aws_setup.sh
```

## 5. 環境変数の設定
```bash
# 環境変数ファイルを編集
nano /home/ubuntu/ebay-app/.env

# 以下の値を設定:
# - eBay API設定
# - RDSデータベース接続情報
# - OpenAI API設定
```

## 6. アプリケーションの起動
```bash
# サービスの状態確認
sudo systemctl status ebay-app

# ログの確認
sudo journalctl -u ebay-app -f
```

## 完了！
アプリケーションURL: http://your-ec2-ip
