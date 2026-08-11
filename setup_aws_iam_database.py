#!/usr/bin/env python3
"""
AWS IAM認証対応データベース設定スクリプト
"""

import boto3
import json
import time
import logging
from botocore.exceptions import ClientError

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AWSIAMDatabaseSetup:
    """AWS IAM認証対応データベース設定クラス"""
    
    def __init__(self, region='ap-northeast-1'):
        self.region = region
        self.session = boto3.Session(region_name=region)
        self.iam_client = self.session.client('iam')
        self.rds_client = self.session.client('rds')
        self.sts_client = self.session.client('sts')
        
        # アカウントIDを取得
        try:
            self.account_id = self.sts_client.get_caller_identity()['Account']
            logger.info(f"AWSアカウントID: {self.account_id}")
        except Exception as e:
            logger.error(f"アカウントID取得エラー: {e}")
            raise
    
    def create_iam_role(self, role_name='ebay-app-role'):
        """IAMロールを作成"""
        try:
            logger.info(f"IAMロール '{role_name}' を作成中...")
            
            # 信頼関係ポリシー
            trust_policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {
                            "Service": [
                                "lambda.amazonaws.com",
                                "ec2.amazonaws.com"
                            ]
                        },
                        "Action": "sts:AssumeRole"
                    }
                ]
            }
            
            # ロールを作成
            response = self.iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description='eBay App IAM Role'
            )
            
            logger.info(f"✅ IAMロール '{role_name}' を作成しました")
            return response['Role']['Arn']
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'EntityAlreadyExists':
                logger.warning(f"⚠️ IAMロール '{role_name}' は既に存在します")
                return f"arn:aws:iam::{self.account_id}:role/{role_name}"
            else:
                logger.error(f"IAMロール作成エラー: {e}")
                raise
    
    def attach_iam_policy(self, role_name='ebay-app-role'):
        """IAMポリシーをロールにアタッチ"""
        try:
            logger.info(f"IAMポリシーをロール '{role_name}' にアタッチ中...")
            
            # カスタムポリシーを作成
            policy_name = 'ebay-app-policy'
            policy_document = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Sid": "CloudWatchLogs",
                        "Effect": "Allow",
                        "Action": [
                            "logs:CreateLogGroup",
                            "logs:CreateLogStream",
                            "logs:PutLogEvents",
                            "logs:DescribeLogGroups",
                            "logs:DescribeLogStreams"
                        ],
                        "Resource": "arn:aws:logs:*:*:*"
                    },
                    {
                        "Sid": "S3Access",
                        "Effect": "Allow",
                        "Action": [
                            "s3:PutObject",
                            "s3:GetObject",
                            "s3:ListBucket",
                            "s3:DeleteObject",
                            "s3:GetObjectVersion"
                        ],
                        "Resource": [
                            "arn:aws:s3:::ebay-backup-*",
                            "arn:aws:s3:::ebay-backup-*/*"
                        ]
                    },
                    {
                        "Sid": "RDSAccess",
                        "Effect": "Allow",
                        "Action": [
                            "rds-db:connect"
                        ],
                        "Resource": [
                            f"arn:aws:rds-db:{self.region}:{self.account_id}:dbuser:*/ebay-app-user"
                        ]
                    },
                    {
                        "Sid": "SecretsManagerAccess",
                        "Effect": "Allow",
                        "Action": [
                            "secretsmanager:GetSecretValue",
                            "secretsmanager:DescribeSecret"
                        ],
                        "Resource": [
                            f"arn:aws:secretsmanager:{self.region}:{self.account_id}:secret:ebay-app/*"
                        ]
                    }
                ]
            }
            
            # ポリシーを作成
            try:
                policy_response = self.iam_client.create_policy(
                    PolicyName=policy_name,
                    PolicyDocument=json.dumps(policy_document),
                    Description='eBay App Custom Policy'
                )
                policy_arn = policy_response['Policy']['Arn']
                logger.info(f"✅ カスタムポリシー '{policy_name}' を作成しました")
            except ClientError as e:
                if e.response['Error']['Code'] == 'EntityAlreadyExists':
                    policy_arn = f"arn:aws:iam::{self.account_id}:policy/{policy_name}"
                    logger.warning(f"⚠️ ポリシー '{policy_name}' は既に存在します")
                else:
                    raise
            
            # ポリシーをロールにアタッチ
            self.iam_client.attach_role_policy(
                RoleName=role_name,
                PolicyArn=policy_arn
            )
            
            # 既存のAWS管理ポリシーもアタッチ
            managed_policies = [
                'arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole',
                'arn:aws:iam::aws:policy/AmazonRDSReadOnlyAccess'
            ]
            
            for policy_arn in managed_policies:
                try:
                    self.iam_client.attach_role_policy(
                        RoleName=role_name,
                        PolicyArn=policy_arn
                    )
                    logger.info(f"✅ 管理ポリシーをアタッチしました: {policy_arn}")
                except ClientError as e:
                    logger.warning(f"⚠️ 管理ポリシーアタッチスキップ: {e}")
            
            logger.info(f"✅ IAMポリシーのアタッチが完了しました")
            return policy_arn
            
        except Exception as e:
            logger.error(f"IAMポリシーアタッチエラー: {e}")
            raise
    
    def create_rds_instance(self, 
                           db_instance_identifier='ebay-database',
                           db_name='ebay_db',
                           master_username='ebay_admin',
                           master_password=None,
                           allocated_storage=20,
                           instance_class='db.t3.micro'):
        """RDS PostgreSQLインスタンスを作成"""
        try:
            logger.info(f"RDS PostgreSQLインスタンス '{db_instance_identifier}' を作成中...")
            
            # パスワードが指定されていない場合は生成
            if not master_password:
                import secrets
                import string
                alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
                master_password = ''.join(secrets.choice(alphabet) for i in range(16))
            
            # RDSインスタンスを作成
            response = self.rds_client.create_db_instance(
                DBInstanceIdentifier=db_instance_identifier,
                DBInstanceClass=instance_class,
                Engine='postgres',
                EngineVersion='14.9',
                MasterUsername=master_username,
                MasterUserPassword=master_password,
                AllocatedStorage=allocated_storage,
                StorageType='gp2',
                StorageEncrypted=True,
                DBName=db_name,
                VpcSecurityGroupIds=[],  # セキュリティグループは手動で設定
                DBSubnetGroupName='default',  # デフォルトサブネットグループを使用
                BackupRetentionPeriod=7,
                MultiAZ=False,
                PubliclyAccessible=True,  # デバッグ用（本番環境ではFalse）
                Tags=[
                    {
                        'Key': 'Name',
                        'Value': 'eBay Database'
                    },
                    {
                        'Key': 'Environment',
                        'Value': 'Production'
                    }
                ]
            )
            
            logger.info(f"✅ RDSインスタンス作成を開始しました")
            logger.info(f"📋 データベース名: {db_name}")
            logger.info(f"👤 マスターユーザー: {master_username}")
            logger.info(f"🔑 マスターパスワード: {master_password}")
            logger.info(f"⏳ インスタンス作成には数分かかります...")
            
            return {
                'db_instance_identifier': db_instance_identifier,
                'master_username': master_username,
                'master_password': master_password,
                'db_name': db_name
            }
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'DBInstanceAlreadyExists':
                logger.warning(f"⚠️ RDSインスタンス '{db_instance_identifier}' は既に存在します")
                return None
            else:
                logger.error(f"RDSインスタンス作成エラー: {e}")
                raise
    
    def create_database_user(self, db_instance_identifier, iam_role_arn):
        """IAM認証用のデータベースユーザーを作成"""
        try:
            logger.info(f"IAM認証用データベースユーザーを作成中...")
            
            # 注意: この部分は実際にはRDSに直接接続してSQLを実行する必要があります
            # ここでは設定手順のみを表示
            
            setup_commands = [
                "-- RDSに接続して以下のSQLを実行してください:",
                f"CREATE USER \"ebay-app-user\" WITH LOGIN;",
                f"GRANT rds_iam TO \"ebay-app-user\";",
                f"GRANT CONNECT ON DATABASE ebay_db TO \"ebay-app-user\";",
                f"GRANT USAGE ON SCHEMA public TO \"ebay-app-user\";",
                f"GRANT CREATE ON SCHEMA public TO \"ebay-app-user\";",
                f"GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO \"ebay-app-user\";",
                f"GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO \"ebay-app-user\";"
            ]
            
            logger.info("📋 IAM認証用ユーザー作成SQL:")
            for cmd in setup_commands:
                logger.info(f"   {cmd}")
            
            return setup_commands
            
        except Exception as e:
            logger.error(f"データベースユーザー作成エラー: {e}")
            raise
    
    def setup_complete_environment(self):
        """完全な環境セットアップを実行"""
        try:
            logger.info("🚀 AWS IAM認証対応データベース環境のセットアップを開始...")
            
            # 1. IAMロールを作成
            role_name = 'ebay-app-role'
            role_arn = self.create_iam_role(role_name)
            
            # 2. IAMポリシーをアタッチ
            policy_arn = self.attach_iam_policy(role_name)
            
            # 3. RDSインスタンスを作成
            rds_info = self.create_rds_instance()
            
            # 4. 環境変数ファイルを生成
            env_content = f"""# AWS IAM認証対応データベース設定
# このファイルを.envにコピーして使用してください

# RDS設定
RDS_HOST=your-rds-endpoint.region.rds.amazonaws.com
RDS_PORT=5432
DATABASE_NAME=ebay_db
DB_USERNAME=ebay-app-user
DB_PASSWORD=your_password_here
IAM_ROLE_ARN={role_arn}
USE_IAM_AUTH=true

# AWS設定
AWS_REGION={self.region}
AWS_ACCOUNT_ID={self.account_id}

# アプリケーション設定
FLASK_DEBUG=False
HOST=0.0.0.0
PORT=5000

# eBay API設定
EBAY_CLIENT_ID=your_ebay_client_id_here
EBAY_CLIENT_SECRET=your_ebay_client_secret_here
EBAY_REFRESH_TOKEN=your_ebay_refresh_token_here
EBAY_ENV=PRODUCTION

# OpenAI API設定
OPENAI_API_KEY=your_openai_api_key_here

# Slack通知設定
SLACK_WEBHOOK_URL=your_slack_webhook_url_here
"""
            
            with open('aws_iam_env_template.txt', 'w', encoding='utf-8') as f:
                f.write(env_content)
            
            logger.info("✅ 環境変数テンプレートを作成しました: aws_iam_env_template.txt")
            
            # 5. セットアップ完了メッセージ
            logger.info("\n🎉 AWS IAM認証対応データベース環境のセットアップが完了しました！")
            logger.info("\n📋 次のステップ:")
            logger.info("1. RDSインスタンスの作成完了を待つ（約10-15分）")
            logger.info("2. RDSエンドポイントを取得して環境変数を更新")
            logger.info("3. データベースユーザーを作成（上記のSQLコマンドを実行）")
            logger.info("4. database_manager.py で接続テストを実行")
            logger.info("5. アプリケーションでIAM認証を使用")
            
            return {
                'role_arn': role_arn,
                'policy_arn': policy_arn,
                'rds_info': rds_info,
                'env_file': 'aws_iam_env_template.txt'
            }
            
        except Exception as e:
            logger.error(f"環境セットアップエラー: {e}")
            raise

def main():
    """メイン実行関数"""
    try:
        # セットアップクラスの初期化
        setup = AWSIAMDatabaseSetup()
        
        # 完全な環境セットアップを実行
        result = setup.setup_complete_environment()
        
        print("\n" + "="*60)
        print("🎉 セットアップ完了！")
        print("="*60)
        print(f"IAMロールARN: {result['role_arn']}")
        print(f"IAMポリシーARN: {result['policy_arn']}")
        print(f"環境変数ファイル: {result['env_file']}")
        print("\n次のステップを実行してください:")
        print("1. aws_iam_env_template.txt を .env にコピー")
        print("2. RDSエンドポイントを設定")
        print("3. database_manager.py でテスト実行")
        
    except Exception as e:
        logger.error(f"セットアップ失敗: {e}")

if __name__ == "__main__":
    main()
