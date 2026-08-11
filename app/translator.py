#!/usr/bin/env python3
"""
翻訳モジュール
GPT-3.5 TurboとDeepLを使った高品質翻訳
"""

import requests
import re
import os
import json
from typing import Optional
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

class Translator:
    """翻訳クラス"""
    
    def __init__(self, deepl_api_key: Optional[str] = None, openai_api_key: Optional[str] = None):
        self.deepl_api_key = deepl_api_key or os.getenv('DEEPL_API_KEY')
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        self.deepl_host = os.getenv('DEEPL_API_HOST', 'https://api-free.deepl.com')
    
    def translate_to_english(self, text: str, max_length: Optional[int] = None) -> str:
        """日本語を英語に翻訳（GPT-3.5 → DeepL → Google翻訳の順）"""
        if not text or not text.strip():
            return ''
        
        # 「|」文字を除去
        text = text.replace('|', '')
        
        # ブランド指定の形式のみを除去（商品の魅力は残す）
        text = self._remove_brand_info(text)
        
        # 日本語が含まれているかチェック
        if not self._contains_japanese(text):
            return self._tidy_english_for_ebay(text, max_length)
        
        # 1. GPT-3.5 Turbo（最も自然な翻訳）
        if self.openai_api_key:
            try:
                english = self._translate_with_gpt(text)
                return self._tidy_english_for_ebay(english, max_length)
            except Exception as e:
                print(f"GPT-3.5翻訳失敗: {e}")
        
        # 2. DeepL API
        if self.deepl_api_key:
            try:
                english = self._translate_with_deepl(text, 'EN')
                return self._tidy_english_for_ebay(english, max_length)
            except Exception as e:
                print(f"DeepL翻訳失敗: {e}")
        
        # 3. Google翻訳（フォールバック）
        try:
            english = self._translate_with_google(text)
            return self._tidy_english_for_ebay(english, max_length)
        except Exception as e:
            print(f"Google翻訳失敗: {e}")
        
        # 4. 翻訳失敗時は原文を返す
        return self._tidy_english_for_ebay(text, max_length)
    
    def _remove_brand_info(self, text: str) -> str:
        """商品説明からブランド指定の形式のみを除去（商品の魅力は残す）"""
        if not text:
            return text
        
        # ブランド指定の形式のみを除去（商品の魅力は残す）
        brand_label_patterns = [
            r'ブランド[:：]\s*[^\n\r]*',  # 「ブランド: 〜」
            r'メーカー[:：]\s*[^\n\r]*',  # 「メーカー: 〜」
            r'製造元[:：]\s*[^\n\r]*',  # 「製造元: 〜」
            r'[A-Za-z\s]+製',  # 「〜製」
            r'[A-Za-z\s]+ブランド',  # 「〜ブランド」
            r'[A-Za-z\s]+の商品',  # 「〜の商品」
            r'[A-Za-z\s]+から発売',  # 「〜から発売」
            r'[A-Za-z\s]+が開発',  # 「〜が開発」
        ]
        
        # ブランド指定の形式のみを除去
        for pattern in brand_label_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # 重複スペースを削除
        text = re.sub(r'\s{2,}', ' ', text)
        
        # 前後の空白を削除
        text = text.strip()
        
        return text
    
    def _contains_japanese(self, text: str) -> bool:
        """日本語が含まれているかチェック"""
        # ひらがな、カタカナ、漢字
        japanese_pattern = r'[\u3040-\u30FF\u3400-\u9FFF]'
        return bool(re.search(japanese_pattern, text))
    
    def _translate_with_gpt(self, text: str) -> str:
        """GPT-3.5 Turboで翻訳"""
        if not self.openai_api_key:
            raise Exception("OpenAI API キーが設定されていません")
        
        url = "https://api.openai.com/v1/chat/completions"
        
        headers = {
            'Authorization': f'Bearer {self.openai_api_key}',
            'Content-Type': 'application/json'
        }
        
        # 商品説明に特化したプロンプト
        prompt = f"""
以下の日本語の商品説明を、eBay出品用の自然な英語に翻訳してください。
商品説明の魅力を保ちながら、英語圏の顧客に響く表現にしてください。

日本語テキスト:
{text}

英語翻訳:
"""
        
        data = {
            'model': 'gpt-3.5-turbo',
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are a professional translator specializing in e-commerce product descriptions. Translate Japanese product descriptions into natural, engaging English that appeals to English-speaking customers. Maintain the product\'s appeal and marketing value while ensuring natural English flow.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'max_tokens': 1000,
            'temperature': 0.3
        }
        
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code != 200:
            raise Exception(f'OpenAI API エラー: {response.text}')
        
        result = response.json()
        translated_text = result.get('choices', [{}])[0].get('message', {}).get('content', '')
        
        if not translated_text:
            raise Exception('GPT翻訳結果が空です')
        
        return translated_text.strip()
    
    def _generate_title_with_gpt(self, product_info: str) -> str:
        """GPT-3.5 Turboでタイトル生成"""
        if not self.openai_api_key:
            raise Exception("OpenAI API キーが設定されていません")
        
        url = "https://api.openai.com/v1/chat/completions"
        
        headers = {
            'Authorization': f'Bearer {self.openai_api_key}',
            'Content-Type': 'application/json'
        }
        
        # タイトル生成に特化したプロンプト
        prompt = f"""
以下の商品情報を基に、eBay出品用の魅力的な日本語タイトルを生成してください。

【要件】
- 60文字程度（目安）
- 必ず含める要素：
  * ブランド名、会社名、メーカー名
  * 商品カテゴリー（ゲームソフト、ぬいぐるみ、フィギュアなど）
  * キャラクター名（ピカチュー、マリオなど）
  * ゲームの種類（RPG、アクション、パズルなど）
- 目を引く魅力的な表現
- 検索されやすいキーワードを含める
- 商品の特徴を簡潔に表現
- 記号（【】、●、★、☆、◆、◇、■、□など）は一切使用しない
- 純粋な文字のみで構成

【タイトルの構成例】
- 「任天堂 ポケモン ピカチュー ぬいぐるみ 人気キャラクター」
- 「カプコン バイオハザード ゲームキューブ ソフト 動作確認済み」
- 「セガ ソニック フィギュア アクションフィギュア 希少」

商品情報:
{product_info}

生成されたタイトル:
"""
        
        data = {
            'model': 'gpt-3.5-turbo',
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are a professional e-commerce title writer specializing in creating engaging, searchable product titles for Japanese eBay listings. Create titles that are attractive, informative, and optimized for search.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'max_tokens': 200,
            'temperature': 0.7
        }
        
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code != 200:
            raise Exception(f'OpenAI API エラー: {response.text}')
        
        result = response.json()
        generated_title = result.get('choices', [{}])[0].get('message', {}).get('content', '')
        
        if not generated_title:
            raise Exception('GPTタイトル生成結果が空です')
        
        # 記号を除去（より包括的に）
        clean_title = generated_title
        # 一般的な記号を除去（「」も含む）
        symbols_to_remove = ['|', '【', '】', '●', '★', '☆', '◆', '◇', '■', '□', '※', '→', '←', '↑', '↓', '⇒', '⇐', '⇑', '⇓', '「', '」', '"', '"', "'", "'"]
        for symbol in symbols_to_remove:
            clean_title = clean_title.replace(symbol, '')
        
        # 重複スペースを削除
        clean_title = re.sub(r'\s{2,}', ' ', clean_title.strip())
        
        return clean_title
    
    def _translate_with_deepl(self, text: str, target_lang: str = 'EN') -> str:
        """DeepL API で翻訳"""
        if not self.deepl_api_key:
            raise Exception("DeepL API キーが設定されていません")
        
        url = f"{self.deepl_host.rstrip('/')}/v2/translate"
        
        headers = {
            'Authorization': f'DeepL-Auth-Key {self.deepl_api_key}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'text': text,
            'target_lang': target_lang
        }
        
        response = requests.post(url, headers=headers, data=data)
        
        if response.status_code >= 300:
            raise Exception(f'DeepL API エラー: {response.text}')
        
        result = response.json()
        translated_text = result.get('translations', [{}])[0].get('text', '')
        
        if not translated_text:
            raise Exception('DeepL翻訳結果が空です')
        
        return translated_text
    
    def _translate_with_google(self, text: str) -> str:
        """Google翻訳で翻訳（簡易版）"""
        # 注意: 実際のGoogle翻訳APIを使用する場合は、
        # google-cloud-translate ライブラリを使用してください
        
        # 簡易実装（実際のAPIキーが必要）
        url = "https://translation.googleapis.com/language/translate/v2"
        
        # 実際の実装では、Google Cloud Translation API のキーが必要
        # ここでは簡易的なフォールバックとして原文を返す
        print("Google翻訳APIの実装が必要です")
        return text
    
    def _tidy_english_for_ebay(self, text: str, max_length: Optional[int] = None) -> str:
        """eBay向けに英語テキストを整形"""
        if not text:
            return ''
        
        # 重複スペースを削除
        text = re.sub(r'\s{2,}', ' ', text.strip())
        
        # 文字数制限がある場合は適用
        if max_length and len(text) > max_length:
            # 単語の境界で切り取り
            words = text.split()
            truncated = ''
            for word in words:
                if len(truncated + ' ' + word) <= max_length - 3:
                    truncated += (' ' + word) if truncated else word
                else:
                    break
            text = truncated + '...'
        
        return text


    def _generate_description_with_gpt(self, prompt: str) -> str:
        """GPTを使って商品説明を整理・改善する"""
        if not self.openai_api_key:
            return ""
        
        try:
            data = {
                'model': 'gpt-3.5-turbo',
                'messages': [
                    {
                        'role': 'system',
                        'content': 'あなたは商品説明の専門家です。発送方法や評価に関する情報を除いて、商品自体の情報のみを抽出し、簡潔で魅力的な商品説明を作成してください。箇条書きを活用して読みやすくし、商品の魅力が伝わるようにしてください。'
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                'max_tokens': 1500,
                'temperature': 0.3
            }
            
            headers = {
                'Authorization': f'Bearer {self.openai_api_key}',
                'Content-Type': 'application/json'
            }
            
            response = requests.post(
                'https://api.openai.com/v1/chat/completions',
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                return content.strip()
            else:
                print(f"OpenAI API エラー: {response.status_code}")
                return ""
                
        except Exception as e:
            print(f"GPT説明文生成エラー: {e}")
            return ""

