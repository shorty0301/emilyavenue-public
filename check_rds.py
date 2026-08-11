#!/usr/bin/env python3
"""
RDSインスタンスを確認するスクリプト
"""

import boto3

def check_rds_instances():
    try:
        rds = boto3.client('rds')
        instances = rds.describe_db_instances()['DBInstances']
        
        print("RDSインスタンス一覧:")
        if not instances:
            print("- RDSインスタンスが見つかりません")
        else:
            for instance in instances:
                print(f"- {instance['DBInstanceIdentifier']}: {instance['DBInstanceStatus']}")
                print(f"  エンドポイント: {instance['Endpoint']['Address']}")
                print(f"  ポート: {instance['Endpoint']['Port']}")
                print(f"  エンジン: {instance['Engine']}")
                print(f"  バージョン: {instance['EngineVersion']}")
                print()
        
        return instances
        
    except Exception as e:
        print(f"エラー: {e}")
        return []

if __name__ == "__main__":
    check_rds_instances()
