#!/usr/bin/env python3
import argparse
import json
import os
from datetime import datetime, date

DATA_PATH = os.path.expanduser("~/.skilltracker.json")
VALID_CATEGORIES = ["技术", "语言", "艺术", "运动", "商业", "其他"]


def load_data():
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"skills": {}}


def save_data(data):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cmd_add_skill(args):
    if args.category not in VALID_CATEGORIES:
        print(f"错误：类别只能是 {'/'.join(VALID_CATEGORIES)}")
        return
    data = load_data()
    name = args.name
    if name in data["skills"]:
        print(f"技能「{name}」已存在")
        return
    data["skills"][name] = {
        "category": args.category,
        "goal_hours": args.goal_hours,
        "logs": [],
    }
    save_data(data)
    print(f"已添加技能「{name}」（{args.category}，目标 {args.goal_hours} 小时）")


def cmd_log(args):
    if args.hours <= 0:
        print("错误：学习时长必须大于 0")
        return
    data = load_data()
    name = args.name
    if name not in data["skills"]:
        print(f"技能「{name}」不存在，请先添加")
        return
    log_date = args.date if args.date else date.today().isoformat()
    try:
        datetime.strptime(log_date, "%Y-%m-%d")
    except ValueError:
        print("错误：日期格式应为 YYYY-MM-DD")
        return
    entry = {"date": log_date, "hours": args.hours}
    if args.notes:
        entry["notes"] = args.notes
    data["skills"][name]["logs"].append(entry)
    data["skills"][name]["logs"].sort(key=lambda x: x["date"])
    save_data(data)
    total = sum(l["hours"] for l in data["skills"][name]["logs"])
    goal = data["skills"][name]["goal_hours"]
    pct = min(total / goal * 100, 100) if goal > 0 else 0
    print(f"已记录：{name} +{args.hours}h（{log_date}），累计 {total:.1f}/{goal}h（{pct:.1f}%）")


def cmd_status(args):
    data = load_data()
    if not data["skills"]:
        print("还没有添加任何技能")
        return
    print(f"{'技能':<12}{'类别':<6}{'已投入':<10}{'目标':<10}{'进度':<10}{'条形图'}")
    print("-" * 70)
    for name, info in sorted(data["skills"].items()):
        total = sum(l["hours"] for l in info["logs"])
        goal = info["goal_hours"]
        pct = min(total / goal * 100, 100) if goal > 0 else 0
        bar_len = 20
        filled = int(bar_len * pct / 100)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f"{name:<12}{info['category']:<6}{total:<10.1f}{goal:<10}{pct:<10.1f}{bar}")


def cmd_today(args):
    data = load_data()
    today_str = date.today().isoformat()
    found = False
    for name, info in sorted(data["skills"].items()):
        today_logs = [l for l in info["logs"] if l["date"] == today_str]
        if today_logs:
            total = sum(l["hours"] for l in today_logs)
            notes_list = []
            for l in today_logs:
                if "notes" in l:
                    notes_list.append(l["notes"])
            notes_str = f"（{'; '.join(notes_list)}）" if notes_list else ""
            print(f"  {name}：{total:.1f}h {notes_str}")
            found = True
    if not found:
        print(f"今天（{today_str}）还没有学习记录")
    else:
        grand = 0
        for name, info in data["skills"].items():
            grand += sum(l["hours"] for l in info["logs"] if l["date"] == today_str)
        print(f"  ── 今日总计：{grand:.1f}h")


def cmd_milestone(args):
    data = load_data()
    name = args.name
    if name not in data["skills"]:
        print(f"技能「{name}」不存在")
        return
    info = data["skills"][name]
    goal = info["goal_hours"]
    if goal <= 0:
        print("目标时长为 0，无法计算里程碑")
        return
    milestones = [25, 50, 75, 100]
    logs = sorted(info["logs"], key=lambda x: x["date"])
    cumulative = 0.0
    reached = {}
    for entry in logs:
        cumulative += entry["hours"]
        pct = min(cumulative / goal * 100, 100)
        for m in milestones:
            if m not in reached and pct >= m:
                reached[m] = entry["date"]
    print(f"技能「{name}」里程碑记录：")
    for m in milestones:
        if m in reached:
            print(f"  {m:>3d}% ── {reached[m]}")
        else:
            print(f"  {m:>3d}% ── 未达到")


def main():
    parser = argparse.ArgumentParser(description="技能学习进度追踪工具")
    subparsers = parser.add_subparsers(dest="command")

    p_add = subparsers.add_parser("add-skill", help="添加新技能")
    p_add.add_argument("name", help="技能名称")
    p_add.add_argument("--category", required=True, choices=VALID_CATEGORIES, help="学习类别")
    p_add.add_argument("--goal-hours", type=float, required=True, help="目标时长（小时）")

    p_log = subparsers.add_parser("log", help="记录学习时间")
    p_log.add_argument("name", help="技能名称")
    p_log.add_argument("--hours", type=float, required=True, help="学习时长（小时）")
    p_log.add_argument("--date", help="日期（YYYY-MM-DD），默认今天")
    p_log.add_argument("--notes", help="学习备注")

    subparsers.add_parser("status", help="显示所有技能进度")
    subparsers.add_parser("today", help="显示今日学习记录")

    p_ms = subparsers.add_parser("milestone", help="显示里程碑达成时间")
    p_ms.add_argument("name", help="技能名称")

    args = parser.parse_args()

    if args.command == "add-skill":
        cmd_add_skill(args)
    elif args.command == "log":
        cmd_log(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "today":
        cmd_today(args)
    elif args.command == "milestone":
        cmd_milestone(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
