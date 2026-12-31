**源头中转 [yeclaw.cc](https://www.yeclaw.cc/?aff=NQ7VQ4Q8)**

# Sub2API 万能兑换码与分组权益系统

[下载独立 ZIP](https://github.com/yeclaw-ZJG/sub2api-redeem/releases/download/v0.2.34/sub2api-redeem-v0.2.34.zip) · [SHA-256](https://github.com/yeclaw-ZJG/sub2api-redeem/releases/download/v0.2.34/sub2api-redeem-v0.2.34.zip.sha256) · [发布记录](https://github.com/yeclaw-ZJG/sub2api-redeem/releases/tag/v0.2.34)

一条活动码可以发给多人，每个账号最多领一次余额。也可以向用户发放指定分组的访问权限或个人优惠倍率。管理员继续从「兑换码管理」生成，用户继续在原兑换页领取。

适配 **Sub2API v0.2.34**。更新源码校验和升级工具，保留多人赠金、分组通行、个人优惠及并发领取限制。本扩展无需新增数据库迁移。主站启动时按官方流程补齐 255 号告警静默迁移。从 v0.2.32 及更早版本升级时还会补齐缺少的官方 8K 迁移。

| 类型 | 管理员设置 | 领取结果 |
| --- | --- | --- |
| 多人余额活动码 | 单人金额、截止时间、总名额。名额 0 表示不限人数 | 每个账号仅一次，记入赠送余额和领取记录，不计入累计付费充值和邀请返利 |
| 多人分组通行码 | 启用中的专属标准分组，可设截止时间 | 在保留原有分组的基础上增加使用权限，重复领取不会叠加 |
| 多人分组优惠码 | 启用中的公开标准分组、低于公开倍率的个人倍率，可设截止时间 | 仅对当前账号与分组生效，保留已有更低倍率和独立 RPM 设置 |

## 如何使用

1. 管理员打开「兑换码管理 → 生成兑换码」，选择一种多人码。每次生成一条共用码。余额活动需填写正金额，最多两位小数。优惠倍率大于 0，最多四位小数。
2. 把共用码发给符合条件的用户。通行码及优惠码请按原样输入。成功后用户在 API 密钥页选择目标分组。公开分组优惠码不能绕过已有的账号分组限制。
3. 余额活动在「优惠码管理」查看领取记录、名额和停用状态。该码不适用于注册优惠。系统将 `GIFT-` 加 20 个十六进制字符的格式预留给活动。安装前检查是否与原有自定义优惠码冲突。不要修改活动备注或手动清空有效期，活动识别依赖这两个字段。
4. 分组码在兑换码列表中保持可用，显示「未使用」不代表无人领取。可按类型筛选，批量停用或修改领取期限。清理未使用的单次码会跳过共享分组码。改绑分组需重新发码。
5. 有效期控制领取截止时间。到期或停用只阻止后续领取，已经发放的余额、分组授权和优惠不会自动撤回。分组码的去重依据是当前权限和倍率，人工撤权前请先停用相关码，否则用户可再次领取。

例如，某公开分组为 1.50 倍，优惠码设为 0.75 倍。首次领取后该账号按 0.75 倍结算。已有 0.50 倍的账号仍享受 0.50 倍。其他账号、分组公开价格和历史账单都不变。

## 安装与构建

从 [版本下载页](https://github.com/yeclaw-ZJG/sub2api-redeem/releases) 取得 ZIP 和同名校验文件。核对 SHA-256 后解压，进入包目录。准备 Python 3.9+、Git、Docker BuildKit 或原版的构建工具链。安装器只读写指定的源码副本，不接触运行中的服务和数据库。

```sh
set -eu
sha256sum -c SHA256SUMS
KIT="$PWD"
SRC=/opt/build/sub2api-redeem
git -c core.autocrlf=false clone --depth 1 --branch v0.2.34 \
  https://github.com/Wei-Shaw/sub2api.git "$SRC"
test "$(git -C "$SRC" rev-parse HEAD)" = 73c6954c498473e98a166d2143d5653dae8458d3
python3 install.py check --source "$SRC"
```

官方提交为 `73c6954c498473e98a166d2143d5653dae8458d3`。已有该版源码的站点请直接指定自身构建副本，跳过克隆。遇到文件冲突时请在独立分支人工合并，避免覆盖其他定制。

- **Docker 构建**运行 `sh build.sh "$SRC"`。脚本预检、备份、安装并构建本地镜像 `yeclaw-redeem:0.2.34-r1`，不会上传镜像或替换线上容器。
- **自有流水线**依次执行下方命令，按原版流程先构建前端，再构建带 `embed` 标签的后端。两个部分需一起上线。

```sh
python3 install.py apply --source "$SRC"
python3 install.py verify --source "$SRC"
```

安装器对 15 个原有文件做备份，另加 8 个新文件。备份保存在源码同级的 `.<源码目录名>.yeclaw-redeem-0.2.34-r1.backup`。目标有变更、只应用了部分补丁或备份损坏时会停止。不要在安装期间并发修改源码。

## 从已发布版本升级

可从 **v0.2.32 或 v0.2.33** 直接升级，也支持基于官方 v0.2.30 的 v0.1.0。已有余额活动、分组授权和个人优惠保存在原数据库。升级期间保留旧版和备份，切换前完成领用、限额和到期检查。

请准备三个互不嵌套的目录，分别存放解压后的新功能包、已安装旧版的完整源码和全新官方 v0.2.34 源码。在新功能包目录运行。将 `OLD` 改成旧源码副本的路径，`NEXT` 指向尚未使用的目录。

```sh
set -eu
sha256sum -c SHA256SUMS
OLD=/opt/build/sub2api-redeem-old
NEXT=/opt/build/sub2api-redeem-v0.2.34
git -c core.autocrlf=false clone --depth 1 --branch v0.2.34 \
  https://github.com/Wei-Shaw/sub2api.git "$NEXT"
test "$(git -C "$NEXT" rev-parse HEAD)" = 73c6954c498473e98a166d2143d5653dae8458d3
python3 upgrade.py check --old-source "$OLD" --source "$NEXT"
python3 upgrade.py apply --old-source "$OLD" --source "$NEXT"
python3 install.py verify --source "$NEXT"
```

`upgrade.py` 只读核对旧源码，按完整文件清单验证新目录，并在其中执行安装。两侧源码使用 LF 换行，校验排除 `.git`、`frontend/node_modules` 和 `backend/internal/web/dist`。请单独保留现有配置和数据。含其他二开、生成文件或自定义改动时，在独立分支合并并重新测试。只有运行镜像的站点可在全新源码上按首次安装构建，在隔离库演练原数据库升级。

执行 `KIT="$PWD"` 和 `SRC="$NEXT"` 后，使用这个已安装的源码目录构建并验收，不必再克隆。使用 Docker 时运行 `sh build.sh "$SRC"`。`install.py rollback` 仅撤销新目录内的增量，恢复官方 v0.2.34 源码。它不会恢复旧服务、撤销迁移或回退账务。

## 可选组合安装

**组合限制**　缓存计费与一键副站在 5 个文件上存在冲突，涉及用量汇总、趋势、API 密钥缓存和分组管理。请勿将这两个包直接叠加，三包组合也未通过验收。两个已验证的组合均从官方 v0.2.34 干净 Git 分支开始，分别为「兑换码 + 缓存计费」和「兑换码 + 一键副站」。

以缓存计费为例。先校验两个包，并按对方部署文档完成数据库预检。在本包目录将 `KIT` 设为本包绝对路径，`SRC` 指向未经安装器修改的官方源码，`CACHE` 指向解压后的缓存包。换成副站时，改用副站包目录和 `portals.patch`。两种组合都需保留相应扩展的独立部署与账务限制。副站仅接受主站普通正额单次余额码，多人活动码、通行码、优惠码仅在主站使用。

```sh
set -eu
KIT="$PWD"
CACHE=/opt/packages/sub2api-cache-billing-v0.2.34
git -C "$SRC" switch -c local/redeem-and-cache
git -C "$SRC" apply --check "$KIT/redeem.patch" &&
  git -C "$SRC" apply --index "$KIT/redeem.patch" &&
  git -C "$SRC" apply --check "$CACHE/cache-billing.patch" &&
  git -C "$SRC" apply --index "$CACHE/cache-billing.patch"
git -C "$SRC" diff --cached --stat
```

确认两次应用均成功后在本地提交、测试并走原有构建流程。组合时不要再运行任何一方的独立安装器或构建脚本，它们会检查单包的整文件哈希。组合分支用 Git 回退。

## 上线、停用与回退

- 先在隔离环境保留旧镜像、配置、数据备份。部署候选服务后用测试账号完成领取、重复领取、限额、停用、验证既有倍率和原单次码。多实例需统一升级并核对缓存失效通知，再发放正式活动码。
- 需要暂停时先停用共用码。已有账务与权益继续保留。切回原版前务必在优惠码管理停用全部余额活动码，旧版不识别活动前缀，可能将活动用作注册优惠。请勿恢复旧数据库覆盖后续交易。
- 只撤回本工具对源码的修改可执行 `python3 "$KIT/install.py" rollback --source "$SRC"`。源码回退不更改容器、余额、授权或账单。安装后自行改过的目标文件须人工合并。

详见 [验证记录与复测方法](VALIDATION.md)、[上游及许可](NOTICE.md)。
