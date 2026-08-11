#!/usr/bin/env python3
"""
強制的にGitにプッシュするスクリプト
"""
import subprocess
import sys

def run_command(command):
    """コマンドを実行"""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        print(f"実行: {command}")
        print(f"出力: {result.stdout}")
        if result.stderr:
            print(f"エラー: {result.stderr}")
        return result.returncode == 0
    except Exception as e:
        print(f"コマンド実行エラー: {e}")
        return False

def main():
    """メイン処理"""
    print("🚀 強制的にGitにプッシュ開始...")
    
    # 1. すべてのファイルを追加
    if not run_command("git add -A"):
        print("❌ git add に失敗")
        return False
    
    # 2. コミット
    if not run_command('git commit -m "Fix: Add missing new product search functionality"'):
        print("❌ git commit に失敗")
        return False
    
    # 3. プッシュ
    if not run_command("git push origin master"):
        print("❌ git push に失敗")
        return False
    
    print("✅ 強制的にGitにプッシュ完了")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

