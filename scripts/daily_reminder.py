#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日打卡提醒脚本
读取 12 周打卡表（plan.xlsx）中今天的那一行，组织一条教练语气的消息，
通过企业微信群机器人 Webhook 发送。也兼容钉钉/飞书群机器人（--channel）。

用法：
    python daily_reminder.py --plan plan.xlsx
    python daily_reminder.py --plan plan.xlsx --dry-run

Webhook 来源（二选一）：
    环境变量 WECOM_WEBHOOK
    命令行参数 --webhook "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

# 北京时间（GitHub Actions 服务器时区不定，统一按 +8 判断"今天"）
TZ_OFFSET = dt.timedelta(hours=8)


def today_cn():
    return (dt.datetime.utcnow() + TZ_OFFSET).date()


def normalize_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str):
        m = re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", v.strip())
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def load_rows(plan_path):
    """读取「每日任务」工作表：表头第 3 行，数据 4-87 行，A-I 列。"""
    try:
        import openpyxl
    except ImportError:
        sys.exit("缺少依赖：请先执行  pip install openpyxl")
    wb = openpyxl.load_workbook(plan_path, data_only=True)
    ws = wb["每日任务"] if "每日任务" in wb.sheetnames else wb.active
    rows = []
    for r in range(4, 88):
        rows.append({
            "week": ws.cell(row=r, column=1).value,
            "day": ws.cell(row=r, column=2).value,
            "date": normalize_date(ws.cell(row=r, column=3).value),
            "stage": ws.cell(row=r, column=4).value,
            "task": ws.cell(row=r, column=5).value,
            "mins": ws.cell(row=r, column=6).value,
            "done": ws.cell(row=r, column=7).value,
        })
    return rows


def find_row(rows, date):
    for r in rows:
        if r["date"] == date:
            return r
    return None


def week_num(week_raw):
    m = re.search(r"(\d+)", str(week_raw or ""))
    return int(m.group(1)) if m else "?"


def day_num(day_raw):
    m = re.search(r"(\d+)", str(day_raw or ""))
    return int(m.group(1)) if m else "?"


def opening_action(task):
    """根据当日任务生成一句具体的开机动作。"""
    t = str(task)
    if t.startswith("复盘"):
        return "今天是复盘日，只做一件事——从本周成果里挑最不满意的一处修到能见人，然后收工休息。"
    return "先别想整块时间。打开今天的材料，从任务里最前面的那一步直接动手，先做 10 分钟再说。"


def build_message(today_row, yest_done):
    mins = today_row["mins"] or 120
    mins_h = f"{mins // 60} 小时" if isinstance(mins, int) and mins % 60 == 0 else f"{mins} 分钟"
    lines = [
        f"**第{week_num(today_row['week'])}周 · D{day_num(today_row['day'])} ｜ 今天 {mins_h}**",
        "",
        f"**任务**：{today_row['task']}",
        "",
        f"**开机动作**：{opening_action(today_row['task'])}",
    ]
    if yest_done is True:
        lines += ["", "**昨天**：已打卡，别断节奏。"]
    elif yest_done is False:
        lines += ["", "**昨天**：没打。今天不做补救，只做 15 分钟就算过。"]
    return "\n".join(lines)


def send_webhook(url, markdown_text, channel="wecom"):
    if channel == "dingtalk":
        payload = {"msgtype": "markdown", "markdown": {"title": "今日打卡任务", "text": markdown_text}}
    elif channel == "feishu":
        payload = {"msg_type": "text", "content": {"text": markdown_text.replace("**", "")}}
    else:  # wecom
        payload = {"msgtype": "markdown", "markdown": {"content": markdown_text}}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return body


def main():
    ap = argparse.ArgumentParser(description="12周打卡表 · 每日企业微信提醒")
    ap.add_argument("--plan", default=os.environ.get("PLAN_FILE", "plan.xlsx"), help="打卡表 xlsx 路径")
    ap.add_argument("--webhook", default=os.environ.get("WECOM_WEBHOOK"), help="群机器人 Webhook 地址")
    ap.add_argument("--channel", default="wecom", choices=["wecom", "dingtalk", "feishu"])
    ap.add_argument("--date", help="指定日期 YYYY-MM-DD（默认：北京时间今天），调试用")
    ap.add_argument("--dry-run", action="store_true", help="只打印消息，不发送")
    args = ap.parse_args()

    if not os.path.exists(args.plan):
        sys.exit(f"找不到打卡表：{args.plan}")
    rows = load_rows(args.plan)

    today = dt.date.fromisoformat(args.date) if args.date else today_cn()
    today_row = find_row(rows, today)
    if not today_row:
        print(f"{today} 在表中没有对应行（可能不在 12 周范围内），不发消息。")
        return
    yest_row = find_row(rows, today - dt.timedelta(days=1))
    yest_done = None
    if yest_row and yest_row["done"] is not None:
        yest_done = "☑" in str(yest_row["done"])

    msg = build_message(today_row, yest_done)
    print("----- 今日消息 -----")
    print(msg)

    if args.dry_run:
        print("（dry-run，未发送）")
        return

    if not args.webhook:
        sys.exit("未配置 Webhook：请设置环境变量 WECOM_WEBHOOK 或传 --webhook")
    result = send_webhook(args.webhook, msg, args.channel)
    if result.get("errcode") == 0:
        print("发送成功")
    else:
        sys.exit(f"发送失败：{result}")


if __name__ == "__main__":
    main()
