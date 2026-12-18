# 运行和扩展

在含 SKILL.md 的目录运行。Python 3.9+ 标准库足以生成离线预览和审查旧稿。可编辑导出另需 Node.js 20+ 和一个可用后端。选择没有旧成果的新输出目录，命令会覆盖同名输出文件。使用自己的文件时保留原稿。

```sh
python3 scripts/build.py assets/demo.json out
python3 scripts/audit.py existing.pptx --json
```

打开 out/index.html，左右键翻页，N 显示讲者备注。网页内含完整图片和备注，隐藏的内容依然能被读取。out/plan.json 包含独立文本框、像素坐标、字号、背景色、讲者备注和内嵌图像，不含动画。默认高 720 px，宽按画幅计算。

## 可编辑导出

已有 PptxGenJS 4 时可直接运行。尚未安装且允许安装依赖时，在工作目录用 npm 安装。不要在印有客户资料的目录里放公开示例。

```sh
npm install --no-save --no-package-lock pptxgenjs@4
node scripts/export.mjs out/plan.json out/demo.pptx pptxgenjs
python3 scripts/audit.py out/demo.pptx
```

已有可用的 @oai/artifact-tool 运行环境时，可选择此途径，末尾目录用于逐页导出 PNG。无需同时安装两个后端。可通过 PPT_FONT 环境变量设置所用机器已安装的字体。

```sh
node scripts/export.mjs out/plan.json out/demo.pptx artifact out/render
```

两个后端都以独立文本框、图片和备注输出。来源进入备注。要上屏的限定请写进 scope。脚本没有自动改写旧文件的功能，也不会把多项数据自动画成图表。需要原生图表、定制动画、复用现有母版或特殊舞台避让时，用宿主编辑器按版式手册完成。

## 输入约定

复制 [完整样稿](../assets/demo.json) 后换掉示例。顶层必填 title 和非空 slides 数组，ratio 可用 16:9、4:3、21:9、4.35:1 等，支持宽高比 1.32 至 4.5。布尔值 demo 为 true 时每页标明虚构示例，只有替换并核验全部内容后才能用于正式稿。

每页必填 kind、title。可选 tone（dark、light 或 night）、notes、scope、source，都是字符串。标题需要换行时在 JSON 写 \n。未知字段会拒绝，避免静默丢数据。notes 写讲者要说的话及翻页时机。

|kind|其他必填字段|规则|
|---|---|---|
|opening、chapter、statement、closing|无|主句或章名，建议一至两行|
|metric、price|value、unit、scope、source|值和单位分开写字符串，如 "699" 与 "元起"。scope 写明限制|
|compare|items、scope、source|2–3 组同口径数据，末项是焦点|
|trend|items、unit、scope、source|2–5 组按时间排列的数列，值用十进制数字字符串，标题后自动加单位|
|lineup|items|2–3 组并列项目，无突出末项。涉及数字时主动给依据|
|hero|image、alt|产品页。另可填 detail 和 side，side 是图片所在侧 left 或 right，默认 right|
|photo|image、alt|画面优先，图下配 title|

items 示例为 `[["改造前","3.2 秒"],["改造后","0.8 秒"]]`。图片用输入 JSON 所在目录内的本地 PNG 或 JPEG，相对路径，每张不超过 24 MB。alt 写图中看得见的信息。脚本使用等比完整显示，遇到多余留白应重新选图。

## 审查范围

build.py 会拒绝缺项、图像越界读取、排不下的文本等情况。它还会提示连续同构、频繁切换和待核标题。只检测字段及估算宽度，无法证明图片有效、来源可靠、对比公平、数据真实或字体可用。对未知来源的 JSON 先人工检查图片路径及外发范围，不能直接把含私人素材的输出发出去。

audit.py 按演示顺序只读检查标准 PPTX 的顶层原生文本框、显式字号、画布边界、遮挡风险、文本框交叠、部分纯色对比和文字密度。--strict 在有复核项时返回 1，--json 适合程序读取。继承字体、主题、组合对象、SmartArt、旋转、真实字形溢出和图上对比仍需渲染目检。审查没有提示也要翻页核验。

若宿主把依赖放在共享目录，先把 NODE_PATH 指向实际的 node_modules 目录。例如在 macOS 或 Linux 可运行 `NODE_PATH="/path/to/node_modules" node scripts/export.mjs out/plan.json out/demo.pptx artifact out/render`。render 图来自导出前的内存对象。应另行打开最终 PPTX，抽改一个标题并另存副本验证，确认备注和图片仍在。
