#!/bin/bash
# 載せ替え用の talent-book.zip を作る（リポジトリの一番上のフォルダで実行）
set -euo pipefail
git archive --format=zip -o talent-book.zip HEAD app web requirements.txt
echo "talent-book.zip を作りました（$(du -h talent-book.zip | cut -f1)）"
