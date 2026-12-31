**源头中转 [yeclaw.cc](https://www.yeclaw.cc/?aff=NQ7VQ4Q8)**

# Sub2API 万能兑换码与分组权益系统验证记录

2026 年 12 月 31 日 · [Sub2API v0.2.34](https://github.com/Wei-Shaw/sub2api/tree/73c6954c498473e98a166d2143d5653dae8458d3) · `73c6954c498473e98a166d2143d5653dae8458d3`

使用全新官方源码、合成请求和一次性 PostgreSQL 17.12。通过 Git 匿名检出的 5,177 个文件与官方标签归档逐字节一致。逐版验证了从 v0.1.0、v0.2.32、v0.2.33 升级的路径。详见[安装与升级](README.md)。

## 本次结果

| 部分 | 验证范围 |
| --- | --- |
| 源码 | 修改 15 个文件，新增 8 个文件，安装后 5,185 个源码文件。逐项比对上游本次涉及的 114 个路径 |
| 安装 | 52 项检查，覆盖预检、篡改识别、目标冲突、重复安装、中断恢复、回退、Git 正反应用以及跨版本升级。保持旧目录不变，新目录和首次安装逐文件一致 |
| 前端 | Node.js 24、pnpm 9 锁定安装、Vue 类型检查、409 个文件的 3,489 项 Vitest、Vite 生产构建和 182 个生成文件 |
| 后端 | Go 1.27.5。Linux amd64 嵌入式编译通过。文中功能专项的 89 个顶层用例连续三次通过。`unit,embed` 全包短测最终有 63 个包、14,968 个顶层测试通过，47 个测试事件标记为跳过，未执行完整外部集成套件 |
| 兑换事务 | 64 个并发赠金请求、32 个限额请求、48 个优惠请求、32 个通行请求及流水写入失败后的整笔回滚 |
| 管理与用户 | 生成表单、每人限领、停用、批量清理保护、分组限制、保留更低个人倍率及原兑换入口 |
| 数据库 | 309 条官方迁移，无额外扩展迁移。保留 8K 图片价格字段、用量约束和告警静默表 |

本轮还复核了模型不可用、WebSocket 调度与切换、Messages 错误转换、Responses 流式拒答、Gemini 图片去重和渠道探测。保留了官方依赖锁文件与迁移原文。通过本机 PostgreSQL 验证全局、平台、分组、地区四种告警静默范围，重复迁移后记录保留。未请求实际付费模型。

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

用同一进程连续重复三遍时，以下三项在第一次通过，随后两次失败。官方 v0.2.34 原版和三个独立补丁的结果一致。统计处理器可能命中同进程缓存，后续轮次没有得到预期的仓库调用记录。未修改这些测试或管理端缓存实现。分别启动三次独立进程时，三项均通过。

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

## WebSocket 空闲连接复测

扩展回归中，`TestOpenAIWSConnPool_IdleConnReleasesLastRequestContext` 偶尔未能在 5 秒内观察到请求上下文释放。官方原版同样出现过超时。该用例和 `openai_ws_client.go` 与官方一致。整组运行时，除该项外未见其他失败。每轮分别启动 Go 测试进程。

| 测试对象 | 每轮顶层用例 | 整组通过轮数 | 超时轮次 | 另一次分进程复测 |
| --- | ---: | ---: | --- | --- |
| 官方原版 | 1,486 | 1/2 | 2 | 1,486 项全部通过 |
| 本扩展 | 1,496 | 2/3 | 1 | 1,496 项全部通过 |
| 兑换码与缓存计费 | 1,575 | 2/3 | 1 | 1,575 项全部通过 |
| 兑换码与一键副站 | 1,507 | 3/3 | 无 | 1,507 项全部通过 |

分进程时单独运行空闲连接用例，再运行其余用例。合并后的包名和测试名清单与整组逐项一致。另将该项在官方原版、三个独立扩展和两种组合中各单测 10 次，合计 60 次通过。尚未确定整组运行偶发超时的根因。

```sh
cd backend
go test -mod=readonly -tags unit,embed -count=10 -run '^TestOpenAIWSConnPool_IdleConnReleasesLastRequestContext$' ./internal/service
```

## 与其他功能组合

在官方源码上用 Git 分别按两个方向应用同版补丁。兑换码加缓存计费生成 5,204 个相同文件，兑换码加一键副站生成 5,238 个相同文件。两套组合分别通过类型检查、3,497 和 3,567 项前端测试、生产构建、Linux amd64 编译、临时数据库测试。后端定向回归的整组与分进程结果见上文。组合安装需要用 Git 管理源码和回退。独立安装器按单一补丁验证完整文件。

**缓存计费与副站不能直接叠加。** 两个方向的 `git apply --check` 都在以下文件发生冲突。请使用独立安装方案，三包合并需要另行适配。

- `backend/internal/repository/usage_log_repo_dashboard.go`
- `backend/internal/repository/usage_log_repo_stats.go`
- `backend/internal/repository/usage_log_repo_trend.go`
- `backend/internal/service/api_key_auth_cache_impl.go`
- `frontend/src/views/admin/GroupsView.vue`
