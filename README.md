# 小米风格PPT skill

把讲稿、数据、产品图和旧 PPT 改成适合现场讲述的演示文稿。

从 **9 场公开活动的 2,594 个演讲画面** 中提炼版式和叙事方法。支持中文逐页策划、旧稿诊断、讲者备注、离线预览和可编辑 PPTX 导出。独立研究，非小米官方项目。

|先让观众看见差别|再让观众记住结果|
|---|---|
|![同条件比较页](comparison.png)|![单一结果页](metric.png)|

上图出自虚构案例《等一盏灯亮起来》。[下载六页可编辑样稿](demo.pptx) · [查看源数据](xiaomi-style-ppt/assets/demo.json) · [下载 Skill 安装包](xiaomi-style-ppt.zip)

## 三个比黑底大字更有用的观察

- **居中是一种选择。** 单个合格文字块的页面中，45.2% 的框中心在中间区域。至少六个文字块时，最高框落在中间的比例为 16.5%。内容变多，先建立稳定的阅读起点。
- **翻页可以保留上一页的光线。** 在同场且相隔不超过 45 秒的 2,157 对投屏样本中，73.8% 明暗类别一致。把明显的色调变化留给情节转折。
- **数字也有配角。** 型号、日期、基线和最后的结果都包含数字。判断哪个数能改变听众的决定，才知道该放大哪一个。

[研究记录](xiaomi-style-ppt/references/research.md) 说明样本、分母、筛选条件和局限。画面可能包括动画阶段、演讲现场裁切和同一页的不同版本。原图、视频、逐页 OCR 和数据库均未分发。

## 安装

下载并解压 [xiaomi-style-ppt.zip](xiaomi-style-ppt.zip)，把内含 SKILL.md 的 xiaomi-style-ppt 文件夹放到 Codex 的技能目录。也可在 macOS 或 Linux 执行以下命令。已有同名技能时先比较差异。

```sh
git clone https://github.com/changhaoting1998-star/xiaomi-style-ppt-skill.git
cd xiaomi-style-ppt-skill
mkdir -p "$HOME/.codex/skills"
test -e "$HOME/.codex/skills/xiaomi-style-ppt" || cp -R xiaomi-style-ppt "$HOME/.codex/skills/"
```

在新会话中输入 `$xiaomi-style-ppt`，也可以直接阅读 [SKILL.md](xiaomi-style-ppt/SKILL.md)。

## 试三种任务

> 用 $xiaomi-style-ppt 把这份产品说明做成 8 分钟的发布会。用 16:9，每页写口播和翻页提示。给我可编辑 PPTX，尚未核实的价格不上屏。

> 用 $xiaomi-style-ppt 改第 4 到 9 页。只改布局，不删文字，不动数值。保持企业主色。说明每页第一眼该看到什么。

> 用 $xiaomi-style-ppt 审这套 21:9 大屏稿。主持人在中间，直播画面只取中央。请分别给出舞台版和直播版的修改建议。

## 离线运行

基础预览和审查只需 Python 3.9+。在仓库根目录执行以下命令。

```sh
python3 -B test_skill.py
cd xiaomi-style-ppt
python3 scripts/build.py assets/demo.json out
```

浏览器打开 out/index.html，左右键翻页，按 N 看备注。制作可编辑 PPTX 还需 Node.js 20+ 和 PptxGenJS 4。已有依赖可跳过安装。

```sh
npm install --no-save --no-package-lock pptxgenjs@4
node scripts/export.mjs out/plan.json out/demo.pptx pptxgenjs
python3 scripts/audit.py out/demo.pptx
```

[工具说明](xiaomi-style-ppt/references/tools.md) 包含 JSON 字段、11 种脚本页型、图片规则和另一个可选导出后端。脚本按输入排版，不代替事实核查或真实投屏测试。旧稿审查只读，改稿需结合演示文稿编辑器。

## 设计手册

|想解决的问题|直接阅读|
|---|---|
|怎样让人愿意等下一页|[五类演讲的叙事与文案](xiaomi-style-ppt/references/story.md)|
|图放哪边、字多大、什么时候该换底色|[十二种版式和多画幅处理](xiaomi-style-ppt/references/layout.md)|
|怎么改旧稿又不误删数据|[改稿与验收](xiaomi-style-ppt/references/review.md)|

所有示例为原创虚构内容。请使用自己有权使用的图片、字体和资料。分享成品前检查备注与图片元数据。
