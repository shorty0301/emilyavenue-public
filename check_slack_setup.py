#!/usr/bin/env python3
"""
Slack設定確認スクリプト
"""

import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

def check_slack_setup():
    """Slack設定を確認"""
    print("Slack設定確認")
    print("=" * 40)
    
    # 環境変数を確認
    bot_token = os.getenv('SLACK_BOT_TOKEN')
    channel_id = os.getenv('SLACK_CHANNEL_ID')
    
    print(f"Bot Token: {bot_token[:20] if bot_token else 'Not set'}...")
    print(f"Channel ID: {channel_id}")
    
    if not bot_token or not channel_id:
        print("❌ 環境変数が設定されていません")
        return False
    
    try:
        # Slackクライアントを作成
        client = WebClient(token=bot_token)
        
        # ボット情報を取得
        auth_response = client.auth_test()
        bot_user_id = auth_response['user_id']
        bot_name = auth_response['user']
        
        print(f"✓ ボット認証成功")
        print(f"  ボット名: {bot_name}")
        print(f"  ボットID: {bot_user_id}")
        
        # チャンネル情報を取得
        try:
            channel_info = client.conversations_info(channel=channel_id)
            channel_name = channel_info['channel']['name']
            print(f"✓ チャンネル情報取得成功")
            print(f"  チャンネル名: #{channel_name}")
            
            # ボットがチャンネルに参加しているか確認
            members = client.conversations_members(channel=channel_id)
            if bot_user_id in members['members']:
                print("✓ ボットはチャンネルに参加しています")
                return True
            else:
                print("❌ ボットがチャンネルに参加していません")
                print("解決方法:")
                print(f"1. チャンネル #{channel_name} で '/invite @{bot_name}' を実行")
                print("2. または、Slackアプリの設定で 'chat:write.public' 権限を追加")
                return False
                
        except SlackApiError as e:
            if e.response['error'] == 'channel_not_found':
                print("❌ チャンネルが見つかりません")
                print("Channel IDが正しいか確認してください")
            else:
                print(f"❌ チャンネル情報取得エラー: {e.response['error']}")
            return False
            
    except SlackApiError as e:
        if e.response['error'] == 'invalid_auth':
            print("❌ Bot Tokenが無効です")
            print("Slackアプリの設定を確認してください")
        else:
            print(f"❌ Slack API エラー: {e.response['error']}")
        return False
    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        return False

def main():
    """メイン実行"""
    print("Slack設定確認ツール")
    print("このツールはSlack設定の問題を特定します")
    
    result = check_slack_setup()
    
    print("\n" + "=" * 40)
    if result:
        print("🎉 Slack設定は正常です！")
        print("通知テストを実行できます: python test_slack.py")
    else:
        print("⚠️  Slack設定に問題があります")
        print("上記の指示に従って設定を修正してください")

if __name__ == "__main__":
    main()




















