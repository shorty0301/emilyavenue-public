from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from config import SLACK_BOT_TOKEN, SLACK_CHANNEL_ID
import logging

class SlackNotifier:
    def __init__(self):
        self.client = WebClient(token=SLACK_BOT_TOKEN)
        self.channel_id = SLACK_CHANNEL_ID
        
    def send_notification(self, message, product_name=None, url=None):
        """Slackに通知を送信"""
        try:
            # メッセージの構築
            blocks = self._build_message_blocks(message, product_name, url)
            
            response = self.client.chat_postMessage(
                channel=self.channel_id,
                text=message,
                blocks=blocks
            )
            
            if response["ok"]:
                logging.info(f"Slack通知を送信しました: {message}")
                return True
            else:
                logging.error(f"Slack通知の送信に失敗しました: {response}")
                return False
                
        except SlackApiError as e:
            error_code = e.response.get('error', '')
            if error_code == 'not_in_channel':
                logging.error(f"Slackボットがチャンネルに参加していません。チャンネルで '/invite @ボット名' を実行してください。")
                print("❌ Slackボットがチャンネルに参加していません。")
                print("解決方法:")
                print("1. Slackチャンネルで '/invite @ボット名' を実行")
                print("2. または、Slackアプリの設定で 'chat:write.public' 権限を追加")
            else:
                logging.error(f"Slack API エラー: {e.response['error']}")
            return False
        except Exception as e:
            logging.error(f"Slack通知エラー: {str(e)}")
            return False
    
    def _build_message_blocks(self, message, product_name, url):
        """Slackメッセージのブロックを構築"""
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*eBay在庫アラート* :warning:"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": message
                }
            }
        ]
        
        if product_name:
            blocks.append({
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*商品名:*\n{product_name}"
                    }
                ]
            })
        
        if url:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*商品URL:*\n<{url}|商品ページを開く>"
                }
            })
        
        return blocks
    
    def notify_out_of_stock(self, product_name, url):
        """在庫切れ通知"""
        message = "🚨 *在庫切れ* が発生しました！"
        return self.send_notification(message, product_name, url)
    
    def notify_low_stock(self, product_name, url, stock_info):
        """在庫不足通知"""
        message = f"⚠️ *在庫不足* が発生しました！\n在庫状況: {stock_info}"
        return self.send_notification(message, product_name, url)
    
    def notify_last_item(self, product_name, url):
        """ラスト1点通知"""
        message = "🚨 *ラスト1点* です！急いでチェックしてください！"
        return self.send_notification(message, product_name, url)
    
    def notify_price_change(self, product_name, url, old_price, new_price):
        """価格変更通知"""
        price_diff = new_price - old_price
        price_change = "上昇" if price_diff > 0 else "下落"
        
        message = f"💰 *価格変更* が発生しました！\n"
        message += f"前回価格: ${old_price:.2f}\n"
        message += f"現在価格: ${new_price:.2f}\n"
        message += f"変動: ${abs(price_diff):.2f} ({price_change})"
        
        return self.send_notification(message, product_name, url)
