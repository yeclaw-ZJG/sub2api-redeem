**源头中转 [yeclaw.cc](https://yeclaw.cc)**

# 兑换码验证记录

测试基线为 Sub2API v0.2.30。使用合成账号、空白临时 PostgreSQL 17.12 和官方迁移。没有使用线上账单或用户账号。以下为定向回归范围。

| 检查 | 结果 |
| --- | --- |
| 安装器与 Git | 23 个目标文件结果一致，重复安装和回退正常。安装前修改、回退前修改均被拦截，回退后 5,027 个文件的哈希全部恢复 |
| 后端 | 4 个包，兑换、优惠码、分组倍率等定向测试各 3 轮 |
| 管理员、用户和语言 | 19 项测试，覆盖三种生成表单、限额、批量清理保护、原用户兑换入口和语言键 |
| 并发 | 16 个合成账号发起 64 次余额请求，成功 16 次。32 次限额请求只有 3 份成功。48 次优惠和 32 次通行请求核对最终倍率、RPM 和分组权限 |
| 事务 | 强制拒绝写入最终余额凭证后，余额、活动计数、领取记录全部回退。另验证停用、过期、禁止改绑和重复领取 |
| 构建 | Vue 类型检查、Vite 生产构建、Go 1.27.5 交叉编译 Linux amd64 内嵌前端成功 |

## 可选组合

兑换码和缓存计费两个 v0.1.0 按不同顺序用 Git 应用，5,054 个源码文件逐项比对一致。组合版通过 5 个 Go 包定向测试、PostgreSQL 兑换测试、90 项前端测试、类型检查与 Vite 生产构建。组合包含缓存计费项目的独立数据库迁移与响应扩展，详见该项目说明。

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
