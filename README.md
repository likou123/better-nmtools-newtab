# 牛马工具新标签页修复

一个油猴脚本（Tampermonkey / Violentmonkey），修掉牛马工具「自定义新标签页」的两个老毛病：

1. **收藏一多就滚不动** —— 站点 CSS 把文档级滚动锁死成 `overflow: hidden`；
2. **收藏图标出不来** —— 站点只会请求 `https://<域名>/favicon.ico`，失败就退化成首字母色块。

脚本同时把 18 项收藏图标以高清 data URI 内嵌进自身，打开即出图、零网络请求、不糊。

| 文件 | 说明 |
| --- | --- |
| `nmtools-newtab-fix-2.1.2.user.js` | 成品脚本（315 KB），滚动修复 + 图标引擎 + 18 项本地内嵌图标 |
| `iconlib/` | 图标库（唯一真源）：14 PNG + 3 SVG + 1 条 demos 转制图、`icons.json` 对照表、`index.html` 离线清单 |
| `tools/` | 重生成链：`sync-from-folder.py` → `gen-index2.py` → `embed-icons.py` |

适用页面：`https://nmtools.cn/*`、`https://www.nmtools.cn/*`（所谓「自定义页」其实就是 `https://nmtools.cn/search/` 这个普通网页）。
环境：Tampermonkey（Violentmonkey 亦可）+ Chrome / Edge 等 Chromium 内核浏览器。

## 一、安装

1. 安装了 Tampermonkey 后，直接打开
   <https://raw.githubusercontent.com/likou123/nmtools-newtab-fix/main/nmtools-newtab-fix-2.1.2.user.js>
   ，Tampermonkey 会弹出安装页，点「安装」。
   国内直连 `raw.githubusercontent.com` 经常被阻断，打不开就换镜像（内容相同）：
   <https://fastly.jsdelivr.net/gh/likou123/nmtools-newtab-fix@main/nmtools-newtab-fix-2.1.2.user.js>
   或 <https://gh-proxy.com/https://raw.githubusercontent.com/likou123/nmtools-newtab-fix/main/nmtools-newtab-fix-2.1.2.user.js>。
2. 也可以下载本仓库后，在 Tampermonkey「实用工具 → 从文件导入」选 `nmtools-newtab-fix-2.1.2.user.js`，或直接把文件拖进浏览器窗口。
3. 同一时间只启用一个版本，旧的 2.0.x / 2.1.0 / 2.1.1 请先停用。

**验收**：打开新标签页，图标一出现就是图且边缘锐利（没有「字母闪一下再换图」，也没有放大发虚）；收藏一多，滚轮能滚到底。

卸载：Tampermonkey 里关掉/删除脚本即可。

## 二、脚本做了什么

### 2.1 恢复滚动

站点自带 `body, html { height: 100%; overflow: hidden; }`，收藏一多，下面几行直接被裁掉，滚轮完全无效（内容其实早已溢出，只是被 CSS 锁死）。

脚本只解开**文档级**滚动锁：`html, body { height: auto; min-height: 100%; overflow-x: hidden; overflow-y: auto; }`，并给 `html` 补回站点原来的背景图案，避免滚到下方露出白条。

- 不动布局、不动 DOM，静止状态与修复前像素级一致；内容放得下时不会凭空多出滚动条。
- 规则默认**不加 `!important`**，站点弹窗自己的内联滚动锁仍然优先，不会把弹窗搞坏。
- 站点若把锁升级成 `!important`，1.5 秒后自动用 `!important` 重注入兜底。
- 深扫兜底：只放开「`overflow-y` 为 hidden/clip、内容确实溢出（>24px）、自身高度超过半屏、且没有内联 `overflow-y`」的容器。

> 注意：`overflow: hidden` 下 `window.scrollTo` 与程序化滚动照样能滚，**不能用「程序化滚动成功」当滚轮修好的证据**。

### 2.2 收藏图标：五级链路

| 顺序 | 来源 | 说明 |
| --- | --- | --- |
| 1 | **本地图标库** | `LOCAL_ICONS` 表按 host 内嵌 18 项 data URI（15 PNG + 3 SVG）。命中且 `max(w,h) >= 64`（或 SVG）才直接上屏，零网络请求 |
| 2 | 同域标准路径 | `/favicon.svg`、apple-touch-icon 系列（含 -180x180 / -167 / -152 / -120）、`/favicon.ico`（取最大帧）；`www` 与裸域互为备选 |
| 3 | 页面 HTML | `GM_xmlhttpRequest` 抓收藏自己的页面，解析 `<link rel="icon|shortcut icon|apple-touch-icon">` |
| 4 | 图标服务 | `favicon.cccyun.cc`、`favicon.im`（自动拒绝它们对未知域名返回的 150×150 占位图） |
| 5 | 本机浏览器图标库 | 补偿链路 |

配套机制：捕获阶段拦下 `<img>` 的 `error`，抢在站点换成字母之前接管；探测限流 5 个并发、超时即掐断；失败缓存 20 分钟、成功缓存 14 天。**已经正常显示的图标一个字节都不动**；内嵌图加载失败直接交还字母，不重试。

### 2.3 清晰度规则

站点按 30×30 CSS px 渲染，125%–200% 缩放下需要 37–60 设备像素，所以 16/32px 的图必然糊。

| 环节 | 规则 |
| --- | --- |
| 门槛 | 最大边 **≥64px** 或 **SVG 矢量** 才允许内嵌，也才允许「抢跑」上屏 |
| 图案一致性 | 与站点自家 `/favicon.ico` 在 32×32 上逐像素比对，平均通道差 >40 判为不同图案，弃用 |
| 取最大 | 所有候选下载完再按尺寸择优，不是先到先得 |
| 不降质 | ≤256px 不缩放；>256px LANCZOS 缩到 256；PNG 无损优化（单图 >150 KB 才降到 256 色）；横版 logo 自动补透明边成正方形 |

### 2.4 菜单（共 4 项）

| 菜单项 | 说明 |
| --- | --- |
| ✅/⛔ 滚动修复：开/关 | 立刻生效，无需刷新；关闭后站点恢复原本的滚动锁 |
| 图标修复：开/关 | 关闭后刷新生效，图标回到站点原生行为（本地库也不再介入） |
| 图标来源：自动（含图标服务）/ 仅直连 | 「仅直连」只用站点自己域名下的图标，不碰第三方服务；切换后自动刷新 |
| 清空图标缓存并重试 | 清掉成功/失败缓存，下次加载重新解析 |

### 2.5 隐私

不收集、不上传数据，没有统计、没有远程配置，没有 `window.__NMT*` 调试入口，也没有任何 `console.*` 输出。本地库命中的收藏一次请求都不发；缓存只存在本机 Tampermonkey 存储（成功 14 天 / 失败 20 分钟）。

### 2.6 排障

| 现象 | 处理 |
| --- | --- |
| 页面还是滚不动 | 确认脚本在 `https://nmtools.cn/*` 已启用，菜单「滚动修复」应为 ✅ 开；站点改版加 `!important` 时 1.5 秒会自动升级 |
| 某个收藏还是字母或图标偏小 | 该域名被判「拿不到 ≥64px 或图案不一致」，走原联网链路；先「清空图标缓存并重试」再刷新 |
| 图标图案和标签页上的不一致 | 高清图与站点 favicon 图案不同，被一致性规则挡掉，属于设计行为 |
| 装了没变化 | 检查旧版是否还启用着；同时只开一个 |
| 弹窗滚不动 / 整页异常 | 菜单关掉「滚动修复」再刷新，恢复站点原状后反馈 |

## 三、维护：图标库与重生成

### 3.1 `iconlib/` 结构

| 路径 | 内容 |
| --- | --- |
| `png/<host>.png` | 14 枚 PNG，文件名就是收藏的 host |
| `svg/<host>.svg` | 3 枚矢量图标（deepseek / github / stepfun） |
| `extra/demos-cache-256.png` | demos 转制图，内嵌为裸域 `desmos.com` 的条目 |
| `icons.json` | 对照表：host / 名称 / 页面 / 文件 / 尺寸 / 体积 / 来源级别，以及 `dropped`（22 个未收录域名及原因） |
| `index.html` | 可视化清单（自包含、双击即开，带丢弃列表） |

收录 17 枚 + 1 条 extra = 脚本内嵌 18 条 / 39 个 host。其余 22 个域名要么线上拿不到 ≥64px 的图（18 个），要么高清候选与站点图标图案不一致（4 个），不内嵌，运行时按原链路取。

### 3.2 重新生成

```bash
# 1) 可选：从 Chrome 图标目录同步（目录是唯一真源；不带参数默认
#    C:\Program Files\Google\Chrome\Application\png）
python tools/sync-from-folder.py [源目录]

# 2) 重建可视化清单 iconlib/index.html
python tools/gen-index2.py

# 3) 重建脚本里的 LOCAL_ICONS 内嵌表（原地改写 .user.js）
python tools/embed-icons.py

# 只校验不写盘：内嵌表与 iconlib 不一致时退出码 1
python tools/embed-icons.py --check
```

约定：往源目录丢 `<host>.png` 即按 host 收录；`<stem>-cache.png` / `<stem>-cache-<N>.png` 进 `extra/`，命名成 `<stem>-cache-<边长>.png`；`extra` 条目用 `host` 字段指定它对应哪个域名。

https 页面**不能加载 `file://` 图片**，所以磁盘上的 `iconlib/` 只是明码存档与重生成源，真正提速靠脚本里的 data URI —— 改完图标库必须跑第 3 步。

### 3.3 版本谱系

| 版本 | 内容 |
| --- | --- |
| 1.0.0 | 恢复滚动脚本（独立） |
| 1.1.0–1.2.2 | 图标脚本演进：健康图标零打扰、探测限流、失败缓存 20 分钟、HTML link 解析、`icoOk` 预填 + 2 秒看门狗 |
| 1.3.0 | 来源标记 / 高清优先 / 手工固定（后收敛） |
| 2.0.0 / 2.0.1 | 滚动 + 图标合并版 |
| 2.1.0 | 首次引入本地图标库（37 项，多为 16/32 → 变糊） |
| 2.1.1 | 质量优先：≥64px 门槛、图案一致性、取最大、不量化；库收敛到 17 项高清 |
| **2.1.2** | 内嵌表改由 Chrome `png` 目录同步生成，新增裸域 `desmos.com` 备用条目；18 项内嵌，脚本 315 KB |

### 3.4 环境备注

- 适配 Chrome / Edge 等 Chromium 内核浏览器 + Tampermonkey（Violentmonkey 亦可）。
- 站点无 CSP，样式注入安全。
- 图标的原始收集目录是 `C:\Program Files\Google\Chrome\Application\png`（14 枚 PNG）。

## 相关

- 超级拖拽：[likou123/super-drag](https://github.com/likou123/super-drag)

## License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) — 除 Anthropic, PBC 及其关联方外，其余使用者按 MIT 条款授权。
