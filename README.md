# Unlock Check

在 VPS 上检查流媒体、AI 服务和 Google 的地区响应，比较原生 IP 与代理出口。共 67 项检测，含 14 项 AI 服务及接口检查。

## 一键运行

需要 Python 3.8+、curl 7.68+ 和常见的 POSIX shell 工具。不需要 root 权限或额外 Python 包。

**只测直连**

```sh
curl -qfsSL https://raw.githubusercontent.com/CodeManXposed/unlock-check/main/run.sh | sh
```

**直连与 WARP 对比**

```sh
curl -qfsSL https://raw.githubusercontent.com/CodeManXposed/unlock-check/main/run.sh | sh -s -- --compare
```

默认连接 `socks5h://127.0.0.1:1080`。请先确认该端口是你打算测试的代理。脚本分别发送直连和代理请求，独立于 XrayR 分流规则。代理不可用时会报错，不会回退到直连。

**只比较 Google、YouTube Premium、Netflix 和 ChatGPT**

```sh
curl -qfsSL https://raw.githubusercontent.com/CodeManXposed/unlock-check/main/run.sh | sh -s -- --compare --only google,yt,netflix,chatgpt
```

**只测 AI**

```sh
curl -qfsSL https://raw.githubusercontent.com/CodeManXposed/unlock-check/main/run.sh | sh -s -- --group ai
```

入口会下载固定提交中的 `unlock.py`，核对 SHA-256，执行后删除临时文件。校验覆盖 Python 文件，入口本身从 main 分支读取。运行前可以先[查看入口源码](run.sh)。脚本不会安装代理、修改路由或更改 DNS。

## 如何看结果

| 结果 | 含义 |
| --- | --- |
| 疑似送中 | Google 首页跳转到香港站，可同时检查是否带有 hkredirect |
| 地区限制 / 地区提示 | 服务返回明确的地区限制、跳转或网页提示 |
| 有报价 / 有订阅入口 | YouTube Premium 展示订阅信息，未实际付款 |
| 片目可用 / 片目不可用 | Netflix 公开片页的 isAvailable 标志，仅代表该样片 |
| 仅网页 | 获取了网页。未验证登录、播放、DRM 或 AI 对话 |
| 需验证 / 限流 | 遇到浏览器检查、异常流量验证或请求限流 |
| 需密钥 | 收到 API 鉴权提示，未调用模型 |
| 拒绝访问 / 未判定 | 缺少明确地区证据，无法给出解锁结论 |
| 网络异常 | 可能是 DNS、连接、代理、超时或证书问题 |

出口国家来自 Cloudflare trace，失败时尝试 IPinfo。站点可能采用不同的地区判定。目标市场标签用于辨认区域版本。AI 与 Premium 名单是 2026-12-18 的参考快照，判断时请优先看站点实际响应。Netflix 采用《怪奇物语》《绝命毒师》《老友记》三个样片，样片会随版权变化。请求耗时含 DNS、建连、跳转和页面下载，不能用作视频带宽测试。

## 自定义检测

把脚本保存到当前目录即可重复运行。

```sh
curl -qfsSL https://raw.githubusercontent.com/CodeManXposed/unlock-check/main/unlock.py -o unlock.py
python3 unlock.py --list
python3 unlock.py --group asia,europe
python3 unlock.py --group stream --proxy socks5h://127.0.0.1:1080
python3 unlock.py --compare --proxy http://127.0.0.1:7890
python3 unlock.py -4 --only google,yt,netflix
python3 unlock.py -6 --group ai
python3 unlock.py --compare --mask-ip --json result.json
```

| 参数 | 用法 |
| --- | --- |
| `--list` | 列出全部项目 ID 和分组 |
| `--group` | diagnostic、ai、stream、global、americas、europe、asia、oceania、mea。多个分组用英文逗号分隔 |
| `--only` | 只测指定 ID，用英文逗号分隔。netflix 自动包含三部样片 |
| `--proxy` | 只测指定代理，支持 socks5h、socks5、http、https，不接受内嵌账号密码 |
| `--compare` | 比较直连与代理，可配合 --proxy |
| `-4` / `-6` | 只指定直连的 IP 版本。代理的远端出口地址由代理决定 |
| `--timeout` / `--jobs` | 单项超时默认 10 秒，并发默认 5。网络不稳定时可调低并发 |
| `--mask-ip` | 隐藏报告中的出口 IP |
| `--json FILE` | 写入 JSON 文件，传入 - 时标准输出为纯 JSON |
| `--quiet` / `--no-color` | 隐藏进度 / 禁用彩色输出 |

## 隐私与限制

每次测试会连接所选站点和出口查询服务，对方能看到请求来源。脚本不读取本机浏览器 Cookie 或 API Key，不上传报告。仅使用本次请求收到的临时 Cookie 跟随跳转。直连检测忽略环境代理和 curlrc，系统层的 VPN 或透明代理仍可能影响出口。报告默认包含 IP，分享前建议加 `--mask-ip`。

返回码 0 表示检测已完成，部分站点仍可能受限。参数错误或任一线路全部发生网络异常时返回 2。离线测试可在仓库根目录执行 `python3 -m unittest discover -s tests -v`。

参考 [OpenAI 支持地区](https://help.openai.com/en/articles/7947663)、[Anthropic 支持地区](https://www.anthropic.com/legal/supported-regions)、[Google AI Studio 与 Gemini API](https://ai.google.dev/gemini-api/docs/available-regions)、[YouTube Premium](https://support.google.com/youtube/answer/6307365?hl=en) 和 [Netflix VPN 说明](https://help.netflix.com/en/node/114701)。
