#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票数据获取工具（东方财富公开 API）
==================================
通过东方财富的公开 HTTP 接口获取 A 股数据。
不依赖第三方 HTTP 库（requests），仅使用标准库 urllib + pandas。

使用方法:
  python fetch_data.py kline <code>           - 获取日K线
  python fetch_data.py kline_min <code>       - 获取分钟K线
  python fetch_data.py market <secid>         - 获取实时行情
  python fetch_data.py moneyflow <code>       - 获取资金流向
  python fetch_data.py moneyflow_history <code> - 获取历史资金流向
  python fetch_data.py fund_hold <code>       - 获取基金持仓
  python fetch_data.py list_industry          - 获取行业板块列表
  python fetch_data.py balance <code>         - 获取资产负债表
  python fetch_data.py income <code>          - 获取利润表
  python fetch_data.py cashflow <code>        - 获取现金流量表

参数说明:
  <code>: 6 位股票代码，如 '000001'（平安银行）
  <secid>: 东方财富 secid，如 '0.000001' 或 '1.600519'
"""

import json
import sys
import urllib.request
import urllib.error
import pandas as pd
from urllib.parse import urlencode, quote


# ─── 常量 ────────────────────────────────────────────────────────────────
headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://data.eastmoney.com/",
}

# 板块映射（东方财富 secid 前缀）
# 0 = 深圳, 1 = 上海, 2 = 北京
MARKET_MAP = {
    "0": "SZ",  # 深圳
    "1": "SH",  # 上海
    "2": "BJ",  # 北交所
}

# ─── HTTP 请求工具 ──────────────────────────────────────────────────────

def http_get(url, params=None):
    """发起 GET 请求，返回 JSON 对象。"""
    if params:
        url += "?" + urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read().decode("utf-8")
            # 东方财富 API 有些返回 jsonp/回调包裹，需要去除
            if data.startswith("jQuery"):
                # 提取 JSON 部分：jQueryXXXX(...{...}...)
                start = data.index("(") + 1
                end = data.rindex(")")
                data = data[start:end]
            return json.loads(data)
    except Exception as e:
        print(f"[ERROR] HTTP 请求失败: {e}", file=sys.stderr)
        return None


def secid_from_code(code):
    """根据股票代码自动推断 secid（0.xxxxxx 或 1.xxxxxx）。"""
    code = code.strip()
    if "." in code:
        return code  # 已包含 secid 前缀
    # 6 开头 => 上海 (1), 0/3 开头 => 深圳 (0), 4/8 开头 => 北京 (2)
    if code.startswith("6"):
        return f"1.{code}"
    elif code.startswith(("0", "3")):
        return f"0.{code}"
    else:
        return f"2.{code}"


def detect_market(code):
    """检测股票所在市场。"""
    code = code.strip()
    if "." in code:
        code = code.split(".")[1]
    if code.startswith("6"):
        return "SH"
    elif code.startswith(("0", "3")):
        return "SZ"
    else:
        return "BJ"

# ─── 实时行情 ────────────────────────────────────────────────────────────

def fetch_market_data(code):
    """
    获取实时行情数据。
    返回 DataFrame，包含：最新价、涨跌幅、成交量、成交额、换手率、市盈率、市净率等。
    """
    secid = secid_from_code(code)
    url = "https://push2.eastmoney.com/api/qt/stock/get"
    params = {
        "secid": secid,
        "fields": "f43,f44,f45,f46,f47,f48,f50,f57,f58,f60,f116,f117,f162,f167,f168,f169,f170,f171",
        "invt": 2,
        "fltt": 2,
    }
    result = http_get(url, params)
    if not result or result.get("data") is None:
        print("[WARN] 未获取到行情数据", file=sys.stderr)
        return pd.DataFrame()

    d = result["data"]
    data = {
        "股票代码": d.get("f57", ""),
        "股票名称": d.get("f58", ""),
        "最新价": d.get("f43"),
        "涨跌幅(%)": d.get("f170"),
        "涨跌额": d.get("f169"),
        "最高价": d.get("f44"),
        "最低价": d.get("f45"),
        "开盘价": d.get("f46"),
        "昨收价": d.get("f60"),
        "成交量(手)": d.get("f47"),
        "成交额(万)": d.get("f48"),
        "换手率(%)": d.get("f168"),
        "市盈率(动态)": d.get("f162"),
        "市净率": d.get("f167"),
    }
    # 清理：- 表示无数据
    for k, v in data.items():
        if v == "-":
            data[k] = None
    return pd.DataFrame([data])


def fetch_stock_list(market="全部"):
    """
    获取 A 股个股列表。
    market: '沪深' / '沪A' / '深A' / '北A' / '创业板' / '科创板' / '全部'
    返回 DataFrame。
    """
    market_map = {
        "沪深": "m:+t:2,m:1+t:2,m:0+t:2",
        "沪A": "m:1+t:2,m:1+t:23",
        "深A": "m:0+t:2,m:0+t:23",
        "北A": "m:2+t:2,m:2+t:23",
        "创业板": "m:0+t:80",
        "科创板": "m:1+t:23",
        "全部": "m:0+t:2,m:0+t:23,m:1+t:2,m:1+t:23,m:2+t:2,m:2+t:23",
    }
    fs = market_map.get(market, market_map["全部"])
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "fs": fs,
        "fields": "f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f14,f15,f16,f17,f18,f20,f21,f23",
        "pn": 1,
        "pz": 5000,
        "np": 1,
        "fltt": 2,
        "invt": 2,
        "po": 1,
        "fid": "f3",
    }
    result = http_get(url, params)
    if not result or result.get("data") is None:
        return pd.DataFrame()

    items = result["data"].get("diff", [])
    if not items:
        return pd.DataFrame()

    rows = []
    for item in items:
        rows.append({
            "股票代码": item.get("f12"),
            "股票名称": item.get("f14"),
            "最新价": item.get("f2"),
            "涨跌幅(%)": item.get("f3"),
            "成交量(手)": item.get("f5"),
            "成交额(亿)": item.get("f6"),
            "换手率(%)": item.get("f20"),
            "市盈率(动态)": item.get("f9"),
            "总市值(亿)": item.get("f20"),
            "流通市值(亿)": item.get("f21"),
        })
    return pd.DataFrame(rows)

# ─── K线数据 ─────────────────────────────────────────────────────────────

def fetch_kline(code, period="day", start_date=None, end_date=None, adjust="qfq"):
    """
    获取 K 线数据。

    参数:
        code: 股票代码（如 000001）
        period: 'day'=日线, 'week'=周线, 'month'=月线
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
        adjust: 'qfq'=前复权, 'hfq'=后复权, ''=不复权

    返回 DataFrame，包含：日期、开盘、收盘、最高、最低、成交量、成交额、振幅、换手率。
    """
    secid = secid_from_code(code)

    period_map = {
        "day": "101",
        "week": "102",
        "month": "103",
    }
    adjust_map = {"qfq": "1", "hfq": "2", "": "0"}
    adjust_num = adjust_map.get(adjust, "1")

    # 东方财富 klt 参数
    klt_period = period_map.get(period, "101")
    # fqt=1 前复权, fqt=2 后复权
    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": secid,
        "ut": "fa5fd1943c7b386f172d6893dbfd32bb",
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "klt": klt_period,
        "fqt": adjust_num,
        "end": "20500101",
        "lmt": 1000,
    }

    result = http_get(url, params)
    if not result or result.get("data") is None:
        print("[WARN] 未获取到 K 线数据", file=sys.stderr)
        return pd.DataFrame()

    klines = result["data"].get("klines", [])
    if not klines:
        return pd.DataFrame()

    rows = []
    for line in klines:
        parts = line.split(",")
        row = {
            "日期": parts[0],
            "开盘价": float(parts[1]) if parts[1] != "-" else None,
            "收盘价": float(parts[2]) if parts[2] != "-" else None,
            "最高价": float(parts[3]) if parts[3] != "-" else None,
            "最低价": float(parts[4]) if parts[4] != "-" else None,
            "成交量(手)": float(parts[5]) if parts[5] != "-" else None,
            "成交额(万)": float(parts[6]) if parts[6] != "-" else None,
            "振幅(%)": float(parts[7]) if parts[7] != "-" else None,
            "涨跌幅(%)": float(parts[8]) if parts[8] != "-" else None,
            "涨跌额": float(parts[9]) if parts[9] != "-" else None,
            "换手率(%)": float(parts[10]) if parts[10] != "-" else None,
        }
        rows.append(row)

    df = pd.DataFrame(rows)
    df["日期"] = pd.to_datetime(df["日期"])

    if start_date:
        df = df[df["日期"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["日期"] <= pd.Timestamp(end_date)]
    return df.sort_values("日期").reset_index(drop=True)


def fetch_kline_min(code, period=5):
    """
    获取分时 K 线数据。

    参数:
        code: 股票代码
        period: 分钟数，支持 1, 5, 15, 30, 60
    """
    secid = secid_from_code(code)

    period_map = {1: "1", 5: "5", 15: "15", 30: "30", 60: "60"}
    klt = period_map.get(period, "5")

    url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "secid": secid,
        "ut": "fa5fd1943c7b386f172d6893dbfd32bb",
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
        "klt": klt,
        "fqt": "1",
        "end": "20500101",
        "lmt": 720,
    }

    result = http_get(url, params)
    if not result or result.get("data") is None:
        return pd.DataFrame()

    klines = result["data"].get("klines", [])
    if not klines:
        return pd.DataFrame()

    rows = []
    for line in klines:
        parts = line.split(",")
        rows.append({
            "时间": parts[0],
            "开盘价": float(parts[1]),
            "收盘价": float(parts[2]),
            "最高价": float(parts[3]),
            "最低价": float(parts[4]),
            "成交量(手)": float(parts[5]),
            "成交额(万)": float(parts[6]),
        })
    return pd.DataFrame(rows).sort_values("时间").reset_index(drop=True)

# ─── 资金流向 ────────────────────────────────────────────────────────────

def fetch_moneyflow(code):
    """
    获取今日资金流向（主力/超大单/大单/中单/小单）。
    返回 DataFrame。
    """
    secid = secid_from_code(code)
    url = "https://push2.eastmoney.com/api/qt/stock/get"
    params = {
        "secid": secid,
        "fields": "f62,f63,f64,f65,f66,f67,f68,f69,f70,f71,f72,f73,f78,f79,f80,f81,f82,f83,f84,f85,f86",
        "invt": 2,
        "fltt": 2,
    }
    result = http_get(url, params)
    if not result or result.get("data") is None:
        return pd.DataFrame()

    d = result["data"]
    data = {
        "主力净流入(万)": d.get("f62"),
        "主力净占比(%)": d.get("f64"),
        "超大单净流入(万)": d.get("f66"),
        "超大单净占比(%)": d.get("f69"),
        "大单净流入(万)": d.get("f70"),
        "大单净占比(%)": d.get("f73"),
        "中单净流入(万)": d.get("f78"),
        "中单净占比(%)": d.get("f81"),
        "小单净流入(万)": d.get("f84"),
        "小单净占比(%)": d.get("f86"),
    }
    return pd.DataFrame([data])


def fetch_moneyflow_history(code, days=20):
    """
    获取历史资金流向（日级别）。
    返回 DataFrame，包含：日期、主力净流入、小单净流入等。
    """
    secid = secid_from_code(code)
    url = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
    params = {
        "secid": secid,
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
        "lmt": days,
        "klt": 1,
    }
    result = http_get(url, params)
    if not result or result.get("data") is None:
        return pd.DataFrame()

    klines = result["data"].get("klines", [])
    if not klines:
        return pd.DataFrame()

    rows = []
    for line in klines:
        parts = line.split(",")
        rows.append({
            "日期": parts[0],
            "主力净流入(万)": float(parts[1]),
            "小单净流入(万)": float(parts[2]),
            "中单净流入(万)": float(parts[3]),
            "大单净流入(万)": float(parts[4]),
            "超大单净流入(万)": float(parts[5]),
            "主力净流入额(万)": float(parts[6]),
            "主力净流入占比(%)": float(parts[7]),
        })
    df = pd.DataFrame(rows)
    df["日期"] = pd.to_datetime(df["日期"])
    return df.sort_values("日期").reset_index(drop=True)

# ─── 基金持仓 ────────────────────────────────────────────────────────────

def fetch_fund_hold_position(code, top=10):
    """
    获取股票的基金持仓数据。
    code: 股票代码
    top: 获取前 top 名基金
    返回 DataFrame。
    """
    url = "https://fundf10.eastmoney.com/ccmx/api/ccmx/GetCCMXDetail"
    params = {
        "t": 1,
        "pageIndex": 1,
        "pageSize": top,
        "stockcode": code.strip().lstrip("01."),
    }
    result = http_get(url, params)
    if not result or result.get("Data") is None:
        return pd.DataFrame()

    items = result["Data"]
    rows = []
    for item in items:
        rows.append({
            "基金代码": item.get("FCODE"),
            "基金名称": item.get("SHORTNAME"),
            "持有股数(万)": item.get("SHARES"),
            "持仓市值(万元)": item.get("AMOUNT"),
            "占净值比例(%)": item.get("RATIO"),
            "报告期": item.get("ENDDATE"),
        })
    return pd.DataFrame(rows)


def fetch_industry_list():
    """获取东方财富行业板块列表。返回 DataFrame。"""
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    params = {
        "fs": "m:90+t:2",  # 行业板块
        "fields": "f12,f14,f2,f3,f4,f20,f8",
        "pn": 1,
        "pz": 200,
        "np": 1,
        "fltt": 2,
        "invt": 2,
    }
    result = http_get(url, params)
    if not result or result.get("data") is None:
        return pd.DataFrame()

    items = result["data"].get("diff", [])
    rows = []
    for item in items:
        rows.append({
            "板块代码": item.get("f12"),
            "板块名称": item.get("f14"),
            "涨跌幅(%)": item.get("f3"),
            "上涨家数": item.get("f4"),
            "下跌家数": item.get("f5"),
        })
    return pd.DataFrame(rows)


# ─── 财务数据 ────────────────────────────────────────────────────────────

def fetch_balance_sheet(code):
    """
    获取资产负债表（最近4个季度）。
    code: 股票代码
    返回 DataFrame。
    """
    secid = secid_from_code(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
    params = {
        "reportName": "RPT_DMSK_FN_BALANCE_A",
        "columns": "REPORT_DATE,BEGIN_DATE,END_DATE,TOTAL_ASSET,TOTAL_LIABILITIES,TOTAL_EQUITY,CURRENT_ASSET,CURRENT_LIABILITIES,CASH_EQUIVALENTS,ACCOUNT_RECEIVABLE,INVENTORY,FIXED_ASSET,INTANGIBLE_ASSET,GOODWILL",
        "filter": f'(SECUCODE="{secid}")',
        "pageNumber": 1,
        "pageSize": 4,
        "sortTypes": -1,
        "sortColumns": "REPORT_DATE",
        "source": "WEB",
        "client": "WEB",
    }
    result = http_get(url, params)
    if not result or result.get("result") is None:
        return pd.DataFrame()

    items = result["result"].get("data", [])
    if not items:
        return pd.DataFrame()

    df = pd.DataFrame(items)
    return df


def fetch_income_statement(code):
    """获取利润表（最近4个季度）。"""
    secid = secid_from_code(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
    params = {
        "reportName": "RPT_DMSK_FN_INCOME_A",
        "columns": "REPORT_DATE,OPERATE_INCOME,OPERATE_COST,SALES_EXPENSE,MANAGE_EXPENSE,FINANCE_EXPENSE,OPERATE_PROFIT,TOTAL_PROFIT,INCOME_TAX,NETPROFIT,PARENT_NETPROFIT,EPS,BASIC_EPS",
        "filter": f'(SECUCODE="{secid}")',
        "pageNumber": 1,
        "pageSize": 4,
        "sortTypes": -1,
        "sortColumns": "REPORT_DATE",
        "source": "WEB",
        "client": "WEB",
    }
    result = http_get(url, params)
    if not result or result.get("result") is None:
        return pd.DataFrame()

    items = result["result"].get("data", [])
    return pd.DataFrame(items) if items else pd.DataFrame()


def fetch_cashflow_statement(code):
    """获取现金流量表（最近4个季度）。"""
    secid = secid_from_code(code)
    url = "https://datacenter.eastmoney.com/securities/api/data/v1/get"
    params = {
        "reportName": "RPT_DMSK_FN_CASHFLOW_A",
        "columns": "REPORT_DATE,OPERATE_CASHFLOW,INVEST_CASHFLOW,FINANCE_CASHFLOW,CASH_EQUIVALENTS_INCREASE",
        "filter": f'(SECUCODE="{secid}")',
        "pageNumber": 1,
        "pageSize": 4,
        "sortTypes": -1,
        "sortColumns": "REPORT_DATE",
        "source": "WEB",
        "client": "WEB",
    }
    result = http_get(url, params)
    if not result or result.get("result") is None:
        return pd.DataFrame()

    items = result["result"].get("data", [])
    return pd.DataFrame(items) if items else pd.DataFrame()

# ─── CLI 入口 ────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("用法: python fetch_data.py <命令> [参数...]")
        print("命令: kline, kline_min, market, moneyflow, moneyflow_history,")
        print("      fund_hold, list, list_industry, balance, income, cashflow")
        sys.exit(1)

    cmd = sys.argv[1]
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_rows", 100)

    if cmd == "kline":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py kline <代码> [日/周/月]")
            sys.exit(1)
        code = sys.argv[2]
        period = sys.argv[3] if len(sys.argv) > 3 else "day"
        df = fetch_kline(code, period=period)
        print(df.to_string(index=False))

    elif cmd == "kline_min":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py kline_min <代码> [分钟数:1/5/15/30/60]")
            sys.exit(1)
        code = sys.argv[2]
        period = int(sys.argv[3]) if len(sys.argv) > 3 else 5
        df = fetch_kline_min(code, period=period)
        print(df.to_string(index=False))

    elif cmd == "market":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py market <代码>")
            sys.exit(1)
        code = sys.argv[2]
        df = fetch_market_data(code)
        print(df.to_string(index=False))

    elif cmd == "moneyflow":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py moneyflow <代码>")
            sys.exit(1)
        code = sys.argv[2]
        df = fetch_moneyflow(code)
        print(df.to_string(index=False))

    elif cmd == "moneyflow_history":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py moneyflow_history <代码> [天数]")
            sys.exit(1)
        code = sys.argv[2]
        days = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        df = fetch_moneyflow_history(code, days=days)
        print(df.to_string(index=False))

    elif cmd == "fund_hold":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py fund_hold <代码> [top数]")
            sys.exit(1)
        code = sys.argv[2]
        top = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        df = fetch_fund_hold_position(code, top=top)
        print(df.to_string(index=False))

    elif cmd == "list":
        market = sys.argv[2] if len(sys.argv) > 2 else "全部"
        df = fetch_stock_list(market)
        print(df.to_string(index=False))

    elif cmd == "list_industry":
        df = fetch_industry_list()
        print(df.to_string(index=False))

    elif cmd == "balance":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py balance <代码>")
            sys.exit(1)
        df = fetch_balance_sheet(sys.argv[2])
        print(df.to_string(index=False))

    elif cmd == "income":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py income <代码>")
            sys.exit(1)
        df = fetch_income_statement(sys.argv[2])
        print(df.to_string(index=False))

    elif cmd == "cashflow":
        if len(sys.argv) < 3:
            print("用法: python fetch_data.py cashflow <代码>")
            sys.exit(1)
        df = fetch_cashflow_statement(sys.argv[2])
        print(df.to_string(index=False))


    else:
        print(f"未知命令: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
