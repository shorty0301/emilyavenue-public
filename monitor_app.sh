#!/bin/bash
# アプリケーション監視スクリプト

APP_NAME="ebay-app"
LOG_FILE="/home/ユーザー名/ebayebay/logs/monitor.log"

# ログファイルにタイムスタンプ付きで記録
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> $LOG_FILE
}

# アプリケーションのステータスをチェック
check_app_status() {
    if systemctl is-active --quiet $APP_NAME; then
        log_message "INFO: アプリケーションは正常に動作しています"
        return 0
    else
        log_message "ERROR: アプリケーションが停止しています"
        return 1
    fi
}

# アプリケーションを再起動
restart_app() {
    log_message "INFO: アプリケーションを再起動します"
    sudo systemctl restart $APP_NAME
    sleep 5
    
    if systemctl is-active --quiet $APP_NAME; then
        log_message "INFO: アプリケーションの再起動が完了しました"
    else
        log_message "ERROR: アプリケーションの再起動に失敗しました"
    fi
}

# ディスク使用量をチェック
check_disk_usage() {
    USAGE=$(df / | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ $USAGE -gt 80 ]; then
        log_message "WARNING: ディスク使用量が ${USAGE}% です"
        
        # 古いログファイルを削除
        find /home/ユーザー名/ebayebay/logs -name "*.log" -mtime +7 -delete
        log_message "INFO: 古いログファイルを削除しました"
    fi
}

# メモリ使用量をチェック
check_memory_usage() {
    MEMORY_USAGE=$(free | awk 'NR==2{printf "%.2f", $3*100/$2 }')
    if (( $(echo "$MEMORY_USAGE > 80" | bc -l) )); then
        log_message "WARNING: メモリ使用量が ${MEMORY_USAGE}% です"
    fi
}

# メイン処理
main() {
    log_message "INFO: 監視スクリプトを開始します"
    
    check_disk_usage
    check_memory_usage
    
    if ! check_app_status; then
        restart_app
    fi
    
    log_message "INFO: 監視スクリプトが完了しました"
}

# スクリプト実行
main
