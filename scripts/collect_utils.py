#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
doubao-market-hotspot 数据采集工具模块
======================================
提供通用的数据采集、报告生成函数，供早盘/收盘脚本共用。
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

# 路径配置
 PYTHON = sys.executable
 FETCH_SCRIPT = str(SCRIPTS_DIR / "fetch_data.py")

# 工作目录：doubao-market-hotspot 根目录
ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"
SCRIPTS_DIR = ROOT_DIR / "scripts"

# 核心指数代码
INDEX_MAP = {
    "上证指数": "000001",
    "深证成指": "399001",
    "创业板指": "399006",
    "科创50":   "000688",
    "北证50":   "899050",
}


def run_fetch(cmd_args):
    """调用 fetch_data.py 执行命令，返回 stdout 文本。"""
    full_cmd = [PYTHON, FETCH_SCRIPT] + cmd_args
    try:
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"[WARN] fetch_data 返回非零: {result.stderr.strip()}", file=sys.stderr)
            return ""
        return result.stdout.strip()
    except Exception as e:
        print(f"[ERROR] 调用 fetch_data 失败: {e}", file=sys.stderr)
        return ""


def collect_indices(indices=None):
    """
    采集核心指数行情数据。
    返回 dict: { "指数名称": { ... }, ... }
    """
    if indices is None:
        indices = INDEX_MAP
    result = {}
    for name, code in indices.items():
        out = run_fetch(["market", code])
        if out:
            lines = out.strip().split("\n")
            if len(lines) > 1:
                headers = lines[0].split()
                values = lines[1].split()
                row = {}
                for h, v in zip(headers, values):
                    try:
                        row[h] = float(v) if "." in v else v
                    except (ValueError, TypeError):
                        row[h] = v
                result[name] = row
    return result


def collect_industry():
    """采集行业板块涨跌排行。返回 list[dict]。"""
    out = run_fetch(["list_industry"])
    rows = []
    if out:
        lines = out.strip().split("\n")
        if len(lines) > 1:
            headers = lines[0].split()
            for line in lines[1:]:
                vals = line.split()
                row = {}
                for h, v in zip(headers, vals):
                    try:
                        row[h] = float(v) if "." in v else v
                    except (ValueError, TypeError):
                        row[h] = v
                rows.append(row)
    return rows


def collect_top_stocks(market="全部", top_n=30):
    """采集涨跌幅排序的个股列表。"""
    out = run_fetch(["list", market])
    rows = []
    if out:
        lines = out.strip().split("\n")
        if len(lines) > 1:
            headers = lines[0].split()
            for line in lines[1:]:
                vals = line.split()
                if len(vals) < len(headers):
                    continue
                row = {}
                for h, v in zip(headers, vals):
                    try:
                        row[h] = float(v) if ("." in v and v.replace(".", "").lstrip("-").replace(".","").isdigit()) else v
                    except (ValueError, TypeError):
                        row[h] = v
                rows.append(row)
    return rows[:top_n]


def is_trading_day():
    """简单判断当天是否为交易日。"""
    now = datetime.now()
    weekday = now.weekday()
    if weekday >= 5:
        return False, f"非交易日: 星期{'六日'[weekday-5]}"
    return True, f"交易日 ({now.strftime('%Y-%m-%d')})"


def generate_report_json(report_type, data):
    """生成报告 JSON 文件并返回路径。"""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    filename = f"{date_str}_{report_type}.json"
    filepath = REPORTS_DIR / filename
    report = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "type": report_type,
        "data": data,
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    generate_manifest()
    return str(filepath)


def collect_all_indices_moneyflow():
    """采集核心指数的资金流向数据。"""
    result = {}
    for name, code in INDEX_MAP.items():
        out = run_fetch(["moneyflow", code])
        if out:
            lines = out.strip().split("\n")
            if len(lines) > 1:
                headers = lines[0].split()
                values = lines[1].split()
                row = {}
                for h, v in zip(headers, values):
                    try:
                        row[h] = float(v) if "." in v else v
                    except (ValueError, TypeError):
                        row[h] = v
                result[name] = row
    return result


def collect_limit_up_stocks(market="全部"):
    """采集涨停/跌停股票。"""
    stocks = collect_top_stocks(market=market, top_n=60)
    limit_up = [s for s in stocks if isinstance(s.get("涨跌幅(%)"), (int, float)) and s["涨跌幅(%)"] >= 9.9]
    limit_down = [s for s in stocks if isinstance(s.get("涨跌幅(%)"), (int, float)) and s["涨跌幅(%)"] <= -9.9]
    return {"涨停": limit_up[:20], "跌停": limit_down[:20]}


def collect_index_kline(code="000001", days=5):
    """采集指数近N日K线。"""
    out = run_fetch(["kline", code, "day"])
    rows = []
    if out:
        lines = out.strip().split("\n")
        if len(lines) > 1:
            headers = lines[0].split()
            for line in lines[-days:]:
                vals = line.split()
                if len(vals) < len(headers):
                    continue
                row = {}
                for h, v in zip(headers, vals):
                    try:
                        row[h] = float(v) if ("." in v and v.replace(".", "").lstrip("-").replace(".","").isdigit()) else v
                    except (ValueError, TypeError):
                        row[h] = v
                rows.append(row)
    return rows


def compute_summary_stats(industry_rows):
    """从行业数据计算市场统计摘要。"""
    if not industry_rows:
        return {}
    valid = [r for r in industry_rows if isinstance(r.get("涨跌幅(%)"), (int, float))]
    up_count = sum(1 for r in valid if r["涨跌幅(%)"] > 0)
    down_count = sum(1 for r in valid if r["涨跌幅(%)"] < 0)
    avg_change = sum(r["涨跌幅(%)"] for r in valid) / len(valid) if valid else 0
    return {"行业上涨数": up_count, "行业下跌数": down_count, "行业平均涨跌幅": round(avg_change, 2)}




def generate_manifest():
    mf = REPORTS_DIR / "index.json"
    fl = sorted([f for f in os.listdir(str(REPORTS_DIR)) if f.endswith(".json") and not f.startswith("index.")])
    with open(str(mf), "w", encoding="utf-8") as fh:
        json.dump({"files": fl, "count": len(fl), "updated": datetime.now().isoformat()}, fh, ensure_ascii=False, indent=2)



def generate_manifest():
    mf = REPORTS_DIR / "index.json"
    fl = sorted([f for f in os.listdir(str(REPORTS_DIR)) if f.endswith(".json") and not f.startswith("index.")])
    with open(str(mf), "w", encoding="utf-8") as fh:
        json.dump({"files": fl, "count": len(fl), "updated": datetime.now().isoformat()}, fh, ensure_ascii=False, indent=2)



def generate_manifest():
    mf = REPORTS_DIR / "index.json"
    fl = sorted([f for f in os.listdir(str(REPORTS_DIR)) if f.endswith(".json") and not f.startswith("index.")])
    with open(str(mf), "w", encoding="utf-8") as fh:
        json.dump({"files": fl, "count": len(fl), "updated": datetime.now().isoformat()}, fh, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    print("=== 核心指数行情 ===")
    print(json.dumps(collect_indices(), ensure_ascii=False, indent=2))
    print("\n=== 行业板块前5 ===")
    ind = collect_industry()
    for r in ind[:5]:
        print(r)
    print(f"\n交易日判断: {is_trading_day()}")
