#!/bin/bash
# 安装前端依赖并构建静态文件
# 用法：bash /www/wwwroot/AFS/deploy/build-frontend.sh
set -e

cd /www/wwwroot/AFS/frontend || { echo "目录不存在"; exit 1; }

echo ">>> 安装依赖（npmmirror 源）"
npm install --registry=https://registry.npmmirror.com

echo ">>> 构建"
npm run build

echo ">>> 构建产物"
ls -lh dist | head -10
