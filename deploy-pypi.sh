#!/usr/bin/env bash
set -euo pipefail

###############################################################################
# SkillHub CLI PyPI 私服一键部署脚本
#
# 用法（在本机执行）:
#   bash skillhub/deploy-pypi.sh <ECS_IP> [SSH_USER]
#
# 前提:
#   - 本机已构建 wheel:  skillhub/cli/dist/skillhub_cli-*.whl
#   - 能 ssh 到 ECS（密钥或密码）
#   - ECS 安全组已放行 8099 端口（TCP 入站）
###############################################################################

ECS_IP="${1:?用法: bash deploy-pypi.sh <ECS_IP> [SSH_USER]}"
SSH_USER="${2:-guolinlin}"
REMOTE="$SSH_USER@$ECS_IP"
REMOTE_PKG_DIR="/opt/skillhub/packages"
REMOTE_COMPOSE_DIR="/opt/skillhub"

WHEEL=$(ls skillhub/cli/dist/skillhub_cli-*.whl 2>/dev/null | head -1)
if [[ -z "$WHEEL" ]]; then
  echo "❌ 未找到 wheel 文件，请先执行:  cd skillhub/cli && uv build"
  exit 1
fi
echo "📦 wheel: $WHEEL"

echo "→ 1/4  在 ECS 上创建 packages 目录..."
ssh "$REMOTE" "sudo mkdir -p $REMOTE_PKG_DIR && sudo chown \$USER:\$USER $REMOTE_PKG_DIR"

echo "→ 2/4  上传 wheel 到 ECS..."
scp "$WHEEL" "$REMOTE:$REMOTE_PKG_DIR/"

echo "→ 3/4  上传 docker-compose.prod.yml..."
scp skillhub/docker-compose.prod.yml "$REMOTE:$REMOTE_COMPOSE_DIR/docker-compose.prod.yml"

echo "→ 4/4  拉取 pypiserver 镜像并启动..."
ssh "$REMOTE" "cd $REMOTE_COMPOSE_DIR && docker compose -f docker-compose.prod.yml up -d pypi"

echo ""
echo "✅ 部署完成！"
echo ""
echo "新电脑安装 CLI:"
echo "  pip install skillhub-cli -i http://$ECS_IP:8099/simple/ --trusted-host $ECS_IP"
echo ""
echo "验证:"
echo "  pip install skillhub-cli -i http://$ECS_IP:8099/simple/ --trusted-host $ECS_IP && skillhub --help"
