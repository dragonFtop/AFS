#!/bin/bash
# 安装 AFS 后端为开机自启的 systemd 服务
# 用法：bash /www/wwwroot/AFS/deploy/install-service.sh
set -e

[ -f /www/wwwroot/AFS/backend/.env ] || cp /www/wwwroot/AFS/backend/.env.example /www/wwwroot/AFS/backend/.env

echo ">>> 停止临时启动的进程（如果有）"
pkill -f "uvicorn app.main:app" 2>/dev/null || true
sleep 1

echo ">>> 安装服务文件"
cp /www/wwwroot/AFS/deploy/afs.service /etc/systemd/system/afs.service
systemctl daemon-reload
systemctl enable --now afs
sleep 8

echo ">>> 服务状态"
systemctl is-active afs
echo ">>> 健康检查"
curl -s http://127.0.0.1:8000/api/health || true
echo ""
echo ">>> 日志尾部"
journalctl -u afs -n 10 --no-pager
