#!/bin/bash
# 清理本地数据文件（上传前执行）

echo "🧹 清理本地数据文件..."
echo ""

# 删除数据库
if [ -d "data" ]; then
    echo "删除 data/ 目录..."
    rm -rf data/
fi

# 删除输出文件
if [ -d "output" ]; then
    echo "删除 output/ 目录..."
    rm -rf output/
fi

if [ -f "output.zip" ]; then
    echo "删除 output.zip 文件..."
    rm -f output.zip
fi

# 删除 Python 缓存
if [ -d "src/__pycache__" ]; then
    echo "删除 src/__pycache__/ 目录..."
    rm -rf src/__pycache__/
fi

# 删除其他缓存
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
find . -type f -name "*.pyo" -delete 2>/dev/null

echo ""
echo "✅ 清理完成！"
echo ""
echo "现在可以安全地执行："
echo "  git add ."
echo "  git commit -m 'Initial commit'"
echo "  git push"
