**源头中转 [yeclaw.cc](https://www.yeclaw.cc/?aff=NQ7VQ4Q8)**

# Sub2API 万能兑换码与分组权益系统验证记录

2026 年 12 月 22 日 · [Sub2API v0.2.32](https://github.com/Wei-Shaw/sub2api/tree/998890b2d8841464191cea06a297b27d39adb2f6) · `998890b2d8841464191cea06a297b27d39adb2f6`

使用全新官方源码、合成请求和一次性 PostgreSQL 17.12。通过 Git 匿名检出的 5,106 个文件与官方标签归档逐字节一致。旧版升级从基于 v0.2.30 的 v0.1.0 分别验证。详见[安装与升级](README.md)。

## 本次结果

| 部分 | 验证范围 |
| --- | --- |
| 源码 | 修改 15 个文件，新增 8 个文件，安装后 5,114 个源码文件。逐项比对上游本次涉及的 105 个路径 |
| 安装 | 32 项检查，覆盖预检、篡改识别、目标冲突、重复安装、中断恢复、回退、Git 正反应用以及跨版本升级。保持旧目录不变，新目录和首次安装逐文件一致 |
| 前端 | Node.js 24、pnpm 9 锁定安装、Vue 类型检查、405 个文件的 3,445 项 Vitest、Vite 生产构建和 182 个生成文件 |
| 后端 | Go 1.27.5。Linux amd64 嵌入式编译通过。每轮 412 个顶层定向测试，独立进程运行三轮。另用 `unit,embed` 执行全包短测，63 个包通过，47 个测试事件标记为跳过，未执行完整外部集成套件 |
| 兑换事务 | 64 个并发赠金请求、32 个限额请求、48 个优惠请求、32 个通行请求及流水写入失败后的整笔回滚 |
| 管理与用户 | 生成表单、每人限领、停用、批量清理保护、分组限制、保留更低个人倍率及原兑换入口 |
| 数据库 | 307 项官方迁移。未增加本扩展的迁移。保留 8K 图片价格字段 |

本轮额外复核了组合分组无可用账号、Claude 5.6、Kimi、智谱、MiniMax、Responses 转发、Codex OAuth、用量列表分页和登录刷新。保留官方锁文件和上游迁移原文。测试仅使用本机环境，没有请求实际付费模型。

## 复测

应用补丁后在源码根目录执行。使用原版要求的依赖和工具版本。

```sh
(
  cd frontend &&
  pnpm install --frozen-lockfile &&
  pnpm exec vitest run src/views/admin/__tests__/RedeemView.batchUpdate.spec.ts \
    src/views/user/__tests__/RedeemView.spec.ts src/i18n/__tests__/localeKeyCompleteness.spec.ts &&
  pnpm run build
)
(
  cd backend &&
  go test -mod=readonly -tags unit -count=3 -timeout 5m \
    -run 'Redeem|GroupDiscount|BalanceGift|GroupPass|PromoCode|UserGroupRate' \
    ./internal/service ./internal/handler ./internal/handler/admin ./internal/repository
)
```

## 可选 PostgreSQL 测试

先准备本机一次性 PostgreSQL 实例，使用专用测试角色和同名空库 `redeem_fixture`，端口大于 1023。凭据由本机 PostgreSQL 客户端环境或密码文件提供。此测试会运行完整上游迁移并创建合成数据，测试结束后丢弃整个测试实例。勿在已有业务库执行。

```sh
cd backend
REDEEM_TEST_PORT=55432 go test -tags unit,redeem_pg -count=1 -timeout 4m \
  -run '^TestRedeemSharedPostgres$' ./internal/repository
```

实际部署仍需核对 Redis 多实例通知、既有自定义优惠码和站点编排。未在真实生产站点切换，也未实际运行 Docker 部署。

## 验证边界

使用 Windows 本机进程和回环服务。已验证安装器及 Linux 二进制的生成。运行机没有 Docker 引擎，未实际构建镜像或启动完整容器栈。部署前请在自己的隔离环境演练数据库备份恢复、网关、流量切换和回退。

## 复测完整前端和后端短测

在已应用增量的源码根目录运行。请提前准备 Node.js 24、pnpm 9 和对应的 Go 依赖。先构建前端，让 `embed` 能读取生成的资源。

```sh
set -eu
(
  cd frontend
  pnpm install --frozen-lockfile
  pnpm exec vue-tsc --noEmit
  pnpm exec vitest run --maxWorkers=4 --minWorkers=1
  pnpm exec vite build
)
(
  cd backend
  CGO_ENABLED=0 go test -mod=readonly -buildvcs=false -short -timeout 12m -p 3 -tags unit,embed -count=1 ./...
)
```

## Go 测试的进程边界

用同一进程连续重复三遍时，以下三项在第一次通过，随后两次失败。官方 v0.2.32 原版和三个独立补丁的结果一致。统计处理器可能命中同进程缓存，后续轮次没有得到预期的仓库调用记录。未修改这些测试或管理端缓存实现。分别启动三次独立进程时，三项均通过。

- `TestAdminUsageStatsRequestTypePriority`
- `TestDashboardModelStatsRequestTypePriority`
- `TestDashboardTrendRequestTypePriority`

可在后端目录复核。第一条命令展示上述重复运行现象，第二段为独立进程回归。请分开执行。

```sh
go test -mod=readonly -tags unit -count=3 -run '^(TestAdminUsageStatsRequestTypePriority|TestDashboardModelStatsRequestTypePriority|TestDashboardTrendRequestTypePriority)$' ./internal/handler/admin
```

```sh
for n in 1 2 3; do
  go test -mod=readonly -tags unit -count=1 -run '^(TestAdminUsageStatsRequestTypePriority|TestDashboardModelStatsRequestTypePriority|TestDashboardTrendRequestTypePriority)$' ./internal/handler/admin || exit 1
done
```

旧版记录中的 `TestOllamaProbeCallback_StaleLongDoesNotOverrideNewShort` 和 `TestCommandCodeGatewayPassesThroughCatalogProtocols` 本次在官方原版及各独立补丁中分别重跑五次，均通过。

## 与其他功能组合

在官方源码上用 Git 分别按两个方向应用同版补丁。兑换码加缓存计费生成 5,133 个相同文件，兑换码加一键副站生成 5,166 个相同文件。两套组合分别通过类型检查、3,453 和 3,523 项前端测试、生产构建、Linux amd64 编译、三轮后端定向回归与临时数据库测试。组合安装需要用 Git 管理源码和回退。独立安装器按单一补丁验证完整文件。

**缓存计费与副站不能直接叠加。** 两个方向的 `git apply --check` 都在以下文件发生冲突。请使用独立安装方案，三包合并需要另行适配。

- `backend/internal/repository/usage_log_repo_dashboard.go`
- `backend/internal/repository/usage_log_repo_stats.go`
- `backend/internal/repository/usage_log_repo_trend.go`
- `backend/internal/service/api_key_auth_cache_impl.go`
- `frontend/src/views/admin/GroupsView.vue`
