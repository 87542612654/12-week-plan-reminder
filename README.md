# 12周打卡计划生成器 · WeCom Reminder

> 选一个目标 → 领一张 12 周打卡表 → 每天早上企业微信准时收到当天任务。
> 把「学一项技能」从一句口号变成 84 天里每天可执行的 2 小时。

## 这是什么

一套被真实使用验证过的自学方法，全部开源：

1. **目标模板化**：把一个技能拆成 12 周 × 7 天 = 84 天的具体任务，每天 1 个任务、1 个明确的产出。不写「多练习」，写「补画侧剖（进深600）与顶视，三视图凑齐」。
2. **打卡表承载**：所有任务落进一张 Excel（周次 / 天 / 日期 / 阶段 / 当日任务 / 预计分钟 / 完成 / 实际用时 / 卡点收获）。
3. **提醒即教练**：脚本每天读表里「今天」那一行，发一条消息——当日任务、一个具体的开机动作、昨天的打卡状态。没打卡？消息里不安慰、不灌鸡汤，只告诉你「今天只做 15 分钟就算过」。

## 快速开始（3 步，约 10 分钟）

### ① 领计划

打开 **[在线页面](https://你的用户名.github.io/12-week-plan-reminder/)**（或本地 `index.html`）→ 选目标 → 定开始日期 → 下载 `plan.xlsx`。

内置 4 个完整目标（每个都是 84 天的真实任务，不是骨架）：

| 目标 | 每天时长 | 适合 |
|---|---|---|
| 📐 CAD 全屋定制设计师 | 120 分钟 | 想转行/入行定制设计 |
| 🗣️ 英语口语开口计划 | 60 分钟 | 哑巴英语患者 |
| 💪 零基础健身入门 | 60 分钟 | 想建立训练习惯 |
| 🐍 Python 编程入门 | 120 分钟 | 零基础转码 |

没有合适的？用「自定义目标」：填 12 个周主题，系统自动按「学新 → 练 → 串 → 输出 → 复盘」节奏排满 84 天。

命令行党也可以：

```bash
pip install openpyxl
python scripts/generate_plan.py --list                # 查看全部目标
python scripts/generate_plan.py --goal cad-interior --start 2027-03-01 --out plan.xlsx
```

### ② 建一条企微群机器人 Webhook

企业微信 → 目标群 → 右上角 → 群机器人 → 添加 → 复制 Webhook 地址：

```
https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxxxxxx
```

### ③ 接上提醒（二选一）

**方案 A · GitHub Actions（推荐，免本机常开）**

1. Fork 本仓库；
2. Settings → Secrets and variables → Actions → 新建 secret：Name 为 `WECOM_WEBHOOK`，值为上一步的 Webhook 地址；
3. 把 `plan.xlsx` 上传到仓库根目录；
4. 完成。每天北京时间 08:00 自动提醒（改时间：编辑 `.github/workflows/daily-reminder.yml` 的 cron）。

**方案 B · 本机定时**

```bash
pip install openpyxl
export WECOM_WEBHOOK="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
python scripts/daily_reminder.py --plan plan.xlsx --dry-run   # 先本地看效果
```

- Windows：任务计划程序每天 08:00 运行该命令；
- macOS/Linux：crontab 加 `0 8 * * *`。

## 提醒长什么样

```
第4周 · D4 ｜ 今天 2 小时

任务：图纸标注规范：尺寸闭合、不重复标注

开机动作：先别想整块时间。打开今天的材料，从任务里最前面的
那一步直接动手，先做 10 分钟再说。

昨天：没打。今天不做补救，只做 15 分钟就算过。
```

设计原则：

- **语气是教练不是客服**：没有「加油」「你是最棒的」，只有任务、动作、事实；
- **开机动作必须具体**：不写「开始学习」，写「打开 X，先做 Y」；
- **断签不惩罚**：漏了一天不补救，15 分钟兜底，保住的是连续性而不是愧疚感。

## 项目结构

```
12-week-plan-reminder/
├── index.html                       # 网页：选目标 → 生成/下载打卡表 → 提醒配置引导
├── goals.json                       # 目标模板库（4 个完整 84 天目标）
├── scripts/
│   ├── generate_plan.py             # 命令行生成打卡表（与网页版同构）
│   └── daily_reminder.py            # 每日提醒：读表 → 组装消息 → 发 Webhook
├── .github/workflows/daily-reminder.yml   # GitHub Actions 定时任务
└── sample/                          # 示例打卡表（CAD 全屋定制 12 周）
```

## 进阶

- **钉钉 / 飞书**：`daily_reminder.py --channel dingtalk|feishu`，Webhook 换成对应平台即可。
- **单聊提醒**：群机器人 Webhook 只能发群里。想发个人单聊，需要自建企微应用（corpid + agentid + secret）或使用智能机器人，按你的账号权限选择。
- **多张计划表**：复制 workflow，改 `PLAN_FILE` 和 cron 时间即可并行多目标。

## 数据与隐私

所有数据（打卡表、Webhook）都在你自己的仓库或电脑里，本项目无服务端、不收集任何信息。

## License

MIT
