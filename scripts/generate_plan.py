#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
12 周打卡表生成脚本（与网页版 index.html 生成结果同构）

用法：
    # 用预设目标生成
    python generate_plan.py --goal cad-interior --start 2027-03-01 --out plan.xlsx

    # 自定义目标：每行一个周主题
    python generate_plan.py --custom "剪辑入门" --mins 60 \
        --themes themes.txt --start 2027-03-01 --out plan.xlsx

    # 查看全部预设目标
    python generate_plan.py --list

依赖：pip install openpyxl
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GOALS_PATH = os.path.join(os.path.dirname(HERE), "goals.json")

CUSTOM_PATTERN = [
    "学新内容：本周主题「{T}」的基础概念与操作",
    "动手练：围绕「{T}」做一次完整练习",
    "综合练习：把「{T}」和已学内容串起来做一遍",
    "动手练：换一种场景再练「{T}」，提速或提高质量",
    "输出作品：把本周「{T}」的练习整理成一个可展示的成果",
    "补弱项：检查本周成果，修最不满意的一处",
    "复盘：写一页本周「{T}」的心得与下周注意点",
]


def load_goals():
    with open(GOALS_PATH, encoding="utf-8") as f:
        return json.load(f)["goals"]


def build_custom(name, mins, themes):
    weeks = []
    for w in range(12):
        t = themes[w] if w < len(themes) else f"第{w+1}周主题（请补）"
        weeks.append({"theme": t, "days": [p.replace("{T}", t) for p in CUSTOM_PATTERN]})
    return {
        "id": "custom", "name": name, "emoji": "✏️", "daily_minutes": mins,
        "stages": [
            {"name": "阶段1 打基础", "weeks": [1, 2, 3]},
            {"name": "阶段2 上强度", "weeks": [4, 5, 6, 7, 8]},
            {"name": "阶段3 出成果", "weeks": [9, 10, 11, 12]},
        ],
        "weeks": weeks,
    }


def stage_of(goal, week):
    for s in goal["stages"]:
        if week in s["weeks"]:
            return s["name"]
    return ""


def generate(goal, start, out_path):
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "每日任务"

    title = f"{goal['emoji']} {goal['name']} · 12周打卡表"
    ws.cell(row=1, column=1, value=title).font = Font(size=14, bold=True)
    ws.merge_cells("A1:I1")
    ws.cell(row=2, column=1,
            value=f"开始日期：{start.isoformat()} ｜ 每天 {goal['daily_minutes']} 分钟 ｜ "
                  f"完成后把 G 列 ☐ 改成 ☑").font = Font(color="808080")
    ws.merge_cells("A2:I2")

    headers = ["周次", "天", "日期", "阶段", "当日任务", "预计分钟", "完成", "实际用时", "卡点收获"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=3, column=c, value=h)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E8EFFC")
        cell.alignment = Alignment(horizontal="center")
        cell.border = Border(*[Side(style="thin")] * 4)

    thin = Border(left=Side(style="thin"), right=Side(style="thin"),
                  top=Side(style="thin"), bottom=Side(style="thin"))
    stage_fill = PatternFill("solid", fgColor="F5F7FA")

    for i in range(84):
        week, day = i // 7 + 1, i % 7 + 1
        d = start + dt.timedelta(days=i)
        r = 4 + i
        values = [f"第{week}周", f"D{day}", d, stage_of(goal, week),
                  goal["weeks"][week - 1]["days"][day - 1],
                  goal["daily_minutes"], "☐", "", ""]
        for c, v in enumerate(values, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = thin
            if c == 3:
                cell.number_format = "yyyy-mm-dd"
            if c == 5:
                cell.alignment = Alignment(wrap_text=True, vertical="center")

    # 阶段行浅色标记
    last_stage = None
    for i in range(84):
        week = i // 7 + 1
        st = stage_of(goal, week)
        if st != last_stage:
            for c in range(1, 10):
                ws.cell(row=4 + i, column=c).fill = stage_fill
            last_stage = st

    widths = [9, 6, 12, 18, 55, 10, 6, 10, 22]
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + c)].width = w
    ws.freeze_panes = "A4"

    wb.save(out_path)
    end = start + dt.timedelta(days=83)
    print(f"已生成：{out_path}")
    print(f"{goal['name']}：{start.isoformat()} ~ {end.isoformat()}，84 天，每天 {goal['daily_minutes']} 分钟")


def main():
    ap = argparse.ArgumentParser(description="生成 12 周打卡表 xlsx")
    ap.add_argument("--list", action="store_true", help="列出预设目标")
    ap.add_argument("--goal", help="预设目标 id（见 --list）")
    ap.add_argument("--custom", metavar="NAME", help="自定义目标名称")
    ap.add_argument("--themes", help="自定义周主题文件（每行一个，最多 12 行）")
    ap.add_argument("--mins", type=int, default=120, help="每天投入分钟（默认 120）")
    ap.add_argument("--start", required=False, help="开始日期 YYYY-MM-DD（默认下周一）")
    ap.add_argument("--out", default="plan.xlsx", help="输出文件名（默认 plan.xlsx）")
    args = ap.parse_args()

    goals = load_goals()
    if args.list:
        for g in goals:
            print(f"{g['id']:18s} {g['emoji']} {g['name']}（每天 {g['daily_minutes']} 分钟）—— {g['tagline']}")
        return

    if args.custom:
        if not args.themes or not os.path.exists(args.themes):
            sys.exit("自定义目标需要 --themes 指向每行一个周主题的文本文件")
        with open(args.themes, encoding="utf-8") as f:
            themes = [ln.strip() for ln in f if ln.strip()]
        goal = build_custom(args.custom, args.mins, themes)
    elif args.goal:
        goal = next((g for g in goals if g["id"] == args.goal), None)
        if not goal:
            sys.exit(f"没有目标 {args.goal}，用 --list 查看")
    else:
        sys.exit("请指定 --goal <id> 或 --custom <名称>；--list 可查看全部目标")

    if args.start:
        start = dt.date.fromisoformat(args.start)
    else:
        today = dt.date.today()
        start = today + dt.timedelta(days=(7 - today.weekday()) % 7 or 7)
    generate(goal, start, args.out)


if __name__ == "__main__":
    main()
