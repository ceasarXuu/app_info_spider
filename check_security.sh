#!/bin/bash
# 上传前安全检查脚本

echo "🔍 App Info Spider - 上传前安全检查"
echo "===================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查计数
WARNINGS=0
ERRORS=0

# 1. 检查 .gitignore 是否存在
echo "📋 检查 1: .gitignore 文件"
if [ -f ".gitignore" ]; then
    echo -e "${GREEN}✓${NC} .gitignore 文件存在"
else
    echo -e "${RED}✗${NC} .gitignore 文件不存在"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# 2. 检查敏感文件是否存在
echo "📋 检查 2: 敏感文件扫描"
SENSITIVE_FILES=0

if [ -d "data" ]; then
    echo -e "${YELLOW}⚠${NC}  发现 data/ 目录（包含数据库文件）"
    WARNINGS=$((WARNINGS + 1))
    SENSITIVE_FILES=$((SENSITIVE_FILES + 1))
fi

if [ -d "output" ]; then
    echo -e "${YELLOW}⚠${NC}  发现 output/ 目录（包含抓取结果）"
    WARNINGS=$((WARNINGS + 1))
    SENSITIVE_FILES=$((SENSITIVE_FILES + 1))
fi

if [ -f "output.zip" ]; then
    echo -e "${YELLOW}⚠${NC}  发现 output.zip 文件"
    WARNINGS=$((WARNINGS + 1))
    SENSITIVE_FILES=$((SENSITIVE_FILES + 1))
fi

if [ -d "src/__pycache__" ]; then
    echo -e "${YELLOW}⚠${NC}  发现 src/__pycache__/ 目录"
    WARNINGS=$((WARNINGS + 1))
    SENSITIVE_FILES=$((SENSITIVE_FILES + 1))
fi

if [ $SENSITIVE_FILES -eq 0 ]; then
    echo -e "${GREEN}✓${NC} 未发现敏感文件"
fi
echo ""

# 3. 检查环境变量文件
echo "📋 检查 3: 环境变量和密钥文件"
ENV_FILES=0

for file in .env .env.local *.key *.pem; do
    if [ -f "$file" ]; then
        echo -e "${RED}✗${NC} 发现敏感文件: $file"
        ERRORS=$((ERRORS + 1))
        ENV_FILES=$((ENV_FILES + 1))
    fi
done

if [ $ENV_FILES -eq 0 ]; then
    echo -e "${GREEN}✓${NC} 未发现环境变量或密钥文件"
fi
echo ""

# 4. 检查 LICENSE 文件
echo "📋 检查 4: LICENSE 文件"
if [ -f "LICENSE" ]; then
    echo -e "${GREEN}✓${NC} LICENSE 文件存在"
else
    echo -e "${YELLOW}⚠${NC}  LICENSE 文件不存在（建议添加）"
    WARNINGS=$((WARNINGS + 1))
fi
echo ""

# 5. 检查 README 中的免责声明
echo "📋 检查 5: README 免责声明"
if grep -q "免责声明" README.md; then
    echo -e "${GREEN}✓${NC} README 包含免责声明"
else
    echo -e "${YELLOW}⚠${NC}  README 缺少免责声明（建议添加）"
    WARNINGS=$((WARNINGS + 1))
fi
echo ""

# 6. 扫描代码中的敏感关键词
echo "📋 检查 6: 代码敏感信息扫描"
SENSITIVE_KEYWORDS=0

for keyword in "password" "api_key" "secret_key" "private_key"; do
    if grep -r --include="*.py" -i "$keyword" . 2>/dev/null | grep -v ".git" | grep -v "__pycache__" | grep -q .; then
        echo -e "${YELLOW}⚠${NC}  在代码中发现关键词: $keyword"
        SENSITIVE_KEYWORDS=$((SENSITIVE_KEYWORDS + 1))
    fi
done

if [ $SENSITIVE_KEYWORDS -eq 0 ]; then
    echo -e "${GREEN}✓${NC} 未在代码中发现敏感关键词"
fi
echo ""

# 总结
echo "===================================="
echo "📊 检查总结"
echo "===================================="
echo -e "错误: ${RED}$ERRORS${NC}"
echo -e "警告: ${YELLOW}$WARNINGS${NC}"
echo ""

if [ $ERRORS -gt 0 ]; then
    echo -e "${RED}❌ 发现严重问题，请修复后再上传！${NC}"
    exit 1
elif [ $WARNINGS -gt 0 ]; then
    echo -e "${YELLOW}⚠️  发现警告项，建议处理后上传${NC}"
    echo ""
    echo "建议执行以下命令清理文件："
    echo "  git rm -r --cached data/ output/ output.zip src/__pycache__/ 2>/dev/null"
    echo "  rm -rf data/ output/ output.zip src/__pycache__/"
    echo ""
    exit 0
else
    echo -e "${GREEN}✅ 所有检查通过，可以安全上传！${NC}"
    exit 0
fi
