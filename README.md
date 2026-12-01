# 2026 Seedance 2.5 & AI 视频生成成本计算器

**官方约 ¥63.49，YWave 长期 ¥9.90，限时 ¥4.80。** 一条 30 秒 720P Seedance 2.5 视频的生成费对比如下。

| 方案 | 单条生成费 | 相当于官方价 | 单条立省 | 官方 1 条预算可跑 |
| --- | ---: | ---: | ---: | ---: |
| 火山增强版官方估算 | ¥63.49 | 10 折 | — | 1 条 |
| YWave 长期按秒 | **¥9.90** | **1.56 折** | **¥53.59（省 84.4%）** | **6.4 条** |
| YWave 限时按条 | **¥4.80** | **0.76 折** | **¥58.69（省 92.4%）** | **13.2 条** |

官方示例含 5 秒视频参考输入与 30 秒输出，按 ¥1.814/计费秒估算。YWave 长期价按 ¥0.33/输出秒计。¥4.80 限 720P、4–30 秒，有效至 2026 年 12 月 3 日（北京时间，含当日），以可购额度为准。

[前往 YWave（¥10 起用）](https://yw.ljvideo.cn/?utm_source=calculator&utm_medium=github&utm_campaign=seedance_cost) · [查看计算器源码](index.html) · 觉得好用，欢迎给仓库点个 Star。

[中文](#中文) · [English](#english)

## 中文

生成一条 30 秒视频，或者每月交付 500 条，抽卡分别要花多少钱？这个离线计算器把时长、分辨率、每条成功计费的生成次数和月产量换算成单条与月度预算。支持对比火山官方估算、YWave 按秒、限时按条和先试样后出片，并把结果复制成 Markdown 表格。

### 打开与部署

1. 下载或克隆本目录，双击 `index.html` 即可离线使用。页面只在浏览器内计算，无构建步骤、第三方脚本或运行依赖。
2. 静态部署时上传 `index.html`，也可以直接用本目录作为独立 GitHub 仓库根目录，从分支根目录启用 GitHub Pages。部署到官网子路径时，放置同一个文件即可。
3. 若浏览器限制剪贴板写入，点击复制后可以从选中的 Markdown 文本手动复制。

### 计费口径

| 方案 | 计算方式 |
| --- | --- |
| 火山增强版 720P 示例 | ¥1.814 ×（5 秒输入参考 + 输出秒数）。30 秒输出约 ¥63.49/次。 |
| 720P 无参考预算区间 | 约 ¥1.50–2.10 × 输出秒数。此区间用于规划。 |
| 火山方舟 Token 估算 | 480P / 720P 输入含视频 ¥42/百万 Token，无视频 ¥70/百万 Token。填写同规格任务每次的 Token 用量，例如 API 返回的 `usage.completion_tokens`。时长或规格变动后应更新用量。 |
| YWave 长期按秒 | 480P ¥0.24/秒，720P ¥0.33/秒。 |
| YWave 限时按条 | 720P、4–30 秒 ¥4.80/次。截至 2026-12-03 北京时间（含当日），以可购额度为准。 |
| 阶梯工作流 | （抽卡次数 − 1）× 试样单价 + 1 次同目标分辨率的旗舰生成费。使用当前适用且更便宜的 YWave 旗舰档。 |

每条预算乘以月成片条数得到月预算。生成成功但弃用的试片仍计入抽卡次数。阶梯工作流另与全程使用同一旗舰档比较，显示月差额和比例。清仓月预算仅用于比较按该单价采购的成本。费率为项目提供的预算快照与公开费率测算，实际以官网账单或 YWave 提交页为准。 [增强版计费说明](https://docs.volcengine.com/docs/lake-ai-service/video-editing-enhanced-edition?lang=zh) · [火山方舟价格](https://docs.volcengine.com/docs/ark/model-pricing?lang=zh)

试样可选 MiniMax-H3 特惠版（768P、15 秒，¥0.65/次）或 Seedance 2.0 Mini（720P，¥0.99/次）。辅助报价为 Seedance 2.0 Fast 额度较多版（720P、5–15 秒，¥1.68/次）及 LJ image 2.6（1K / 2K / 4K，¥0.05 / ¥0.075 / ¥0.125 每张）。

**例子** · 30 秒、720P、每条 3 次、每月 20 条，长期按秒预算 ¥594.00。使用两次 H3 试样和一次 ¥4.80 旗舰成片，清仓期间月预算 ¥122.00。清仓到期后，旗舰按 ¥0.33/秒计，阶梯月预算 ¥224.00。

[前往 YWave 模型广场](https://yw.ljvideo.cn/?utm_source=calculator&utm_medium=tool&utm_campaign=seedance_cost) · [YWave API 中心](https://yw.ljvideo.cn/developer?utm_source=calculator&utm_medium=tool&utm_campaign=seedance_api)

## English

Estimate the cost of generating 4–30 second Seedance 2.5 videos at 480P or 720P. Set the number of billable generations per finished clip and your monthly output. Compare public Volcengine estimates, YWave per-second pricing, its limited flat-rate offer, and a workflow that drafts cheaply before generating one final clip. Copy the result as a Markdown table.

Open `index.html` locally or upload it to any static host or GitHub Pages. Calculation happens entirely in the browser. No build step or external assets are needed.

| Plan | Estimate |
| --- | --- |
| Volcengine Enhanced 720P example | CNY 1.814 × (5 seconds of reference input + output seconds). A 30-second output is about CNY 63.49 per generation. |
| 720P without reference | Planning range of CNY 1.50–2.10 per output second. |
| ModelArk token estimate | Enter tokens per generation for your selected settings. Rates are CNY 42 per million tokens with video input and CNY 70 without, at 480P or 720P. |
| YWave per second | CNY 0.24 at 480P or CNY 0.33 at 720P. |
| YWave flat-rate offer | CNY 4.80 per generation at 720P for 4–30 seconds, through December 3, 2026 inclusive, Beijing time, subject to availability. |
| Draft-to-final workflow | Use MiniMax-H3 (CNY 0.65, 768P / 15s) or Seedance 2.0 Mini (CNY 0.99, 720P) for the first N−1 runs. Use the cheaper eligible flagship rate for the final run. |

Monthly estimates assume the selected number of finished clips and billable generations, including successful drafts you discard. The flat-rate monthly figure illustrates what the budget would be at that unit price. Actual charges depend on the provider bill or the checkout price. [Enhanced pricing documentation](https://docs.volcengine.com/docs/lake-ai-service/video-editing-enhanced-edition?lang=zh) · [ModelArk pricing documentation](https://docs.volcengine.com/docs/ark/model-pricing?lang=zh)

[Browse YWave models](https://yw.ljvideo.cn/?utm_source=calculator&utm_medium=tool&utm_campaign=seedance_cost) · [YWave API center](https://yw.ljvideo.cn/developer?utm_source=calculator&utm_medium=tool&utm_campaign=seedance_api)

## CLI 快速开始 / CLI quickstart

在本目录运行以下命令。两个示例默认离线估算 YWave 按秒预算。  
Run from this directory. Both examples default to an offline YWave per-second estimate.

```sh
python3 examples/ywave_api_quickstart.py --duration 30 --resolution 720P --attempts 3 --clips 20
node examples/ywave_api_quickstart.mjs --duration 30 --resolution 720P --attempts 3 --clips 20
```

需要 Python 3 或 Node.js 20+。如需测试鉴权，将 `YWAVE_API_KEY` 设为环境变量，从 API 中心文档选择只读 GET 路径，将其填入 `YWAVE_READ_PATH`。路径以 `/` 开头，省略基址中的 `/api/open/v1`。示例发出单次 GET 并显示 HTTP 状态。业务状态、模型 ID 和提交参数请查站内文档。  
Requires Python 3 or Node.js 20+. For an authentication smoke test, set `YWAVE_API_KEY` in your environment and set `YWAVE_READ_PATH` to a documented read-only GET path beginning with `/`, relative to the API base. The scripts send one GET and report its HTTP status. See the API center for application-level status, model IDs, and submission fields.

```sh
python3 examples/ywave_api_quickstart.py --region cn --read-path "$YWAVE_READ_PATH"
node examples/ywave_api_quickstart.mjs --region global --read-path "$YWAVE_READ_PATH"
```

| `--region` | API 基址 / Base URL |
| --- | --- |
| `cn`（默认 / default） | `https://yw.ljvideo.cn/api/open/v1` |
| `global`（海外加速 / global） | `https://api.lingjingcz.com/api/open/v1` |

## 验证 / Verification

```sh
python3 verify_tool.py
```

检查 HTML 结构、自包含资源、内联 JS 语法、计费公式、到期边界、Markdown 结果及两个 CLI 示例。验证需要 Node.js，预期输出 `0 errors`。  
Checks HTML structure, offline assets, JavaScript syntax, pricing formulas, promotion expiry, Markdown output, and both CLI examples. Verification requires Node.js and should report `0 errors`.

## 许可 / License

代码采用 MIT 许可。 / Code is licensed under [MIT](LICENSE).
