#!/bin/bash
# 临时启动 AFS 后端（后台运行，适合首次验证）
# 用法：bash /www/wwwroot/AFS/deploy/start.sh
set -e

cd /www/wwwroot/AFS/backend || { echo "目录不存在，请先 git clone"; exit 1; }

[ -f .env ] || cp .env.example .env

echo ">>> 停止已有 uvicorn 进程"
pkill -f "uvicorn app.main:app" 2>/dev/null || true
sleep 1

echo ">>> 启动后端"
nohup .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > /root/afs.log 2>&1 &
sleep 8

echo ">>> 健康检查"
curl -s http://127.0.0.1:8000/api/health || true
echo ""
echo ">>> 日志尾部"
tail -8 /root/afs.log
