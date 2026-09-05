#!/bin/bash

# 1. 获取当前脚本所在目录
SCRIPT_DIR=$(cd $(dirname $0); pwd)

# 2. 定义项目根目录 (根据你的目录结构 shop/shop/script -> shop/shop)
PROJECT_DIR=$(dirname "$SCRIPT_DIR")

# 3. 定义 Python解释器的绝对路径 (来自你的conda环境 shop)
PYTHON_EXEC="/root/anaconda3/envs/shop/bin/python3"

# 4. 定义 Python 脚本路径
PY_SCRIPT="$SCRIPT_DIR/generate_detail_html.py"

# 5. 打印开始日志
echo "[$(date)] 开始重新生成静态详情页..." >> "$SCRIPT_DIR/generate_log.txt"

# 6. 进入脚本目录执行 (确保相对路径导包正常)
cd "$SCRIPT_DIR"

# 7. 执行 Python 脚本 (添加 PYTHONPATH 确保能找到 Django 项目)
export PYTHONPATH=$PROJECT_DIR:$PYTHONPATH
$PYTHON_EXEC "$PY_SCRIPT" >> "$SCRIPT_DIR/generate_log.txt" 2>&1

# 8. 打印结束日志
if [ $? -eq 0 ]; then
    echo "[$(date)] 生成成功." >> "$SCRIPT_DIR/generate_log.txt"
else
    echo "[$(date)] 生成失败，请检查日志." >> "$SCRIPT_DIR/generate_log.txt"
fi