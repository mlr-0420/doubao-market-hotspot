#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
收盘复盘数据采集脚本 (19:45 PM)
=============================
采集数据类型：
1. 当日指数行情（五大指数）
2. 当日行业板块表现
3. 当日涨停/跌停封板、连板高度
4. 当日资金流向（主力/北向）
5. 当日成交额、涨跌家数
6. 当日热点题材分布
7. 个股涨跌幅排行榜
8. 近5日K线趋势

输出：reports/{YYYYMMDD}_closing.json
供 Codex 生成中文收盘内参使用。
"""

import json
import sys
from datetime import datetime

from collect_utils import (
    collect_indices,
    collect_industry,
    collect_top_stocks,
    collect_all_indices_moneyflow,
    collect_limit_up_stocks,
    collect_index_kline,
    compute_summary_stats,
    generate_report_json,
    is_trading_day,
    INDEX_MAP,
)


def run_closing_collect():
    """
    执行收盘数据采集，生成包含以下维度的数据字典：
    - indices: 五大指数行情
    - industry: 行业板块排行
    - limit_up: 涨停/跌停个股分析
    - moneyflow: 指数资金流向
    - kline_trend: 近5日K线趋势
    - summary: 市场统计摘要
    - top_gainers/losers: 涨跌排行
    - collect_type: "closing"
    """
    data = {
        "collect_type": "closing",
        "collect_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "timing_info": {},
    }

    # 1. 交易日判断
    is_trade, reason = is_trading_day()
    data["timing_info"]["is_trading_day"] = is_trade
    data["timing_info"]["reason"] = reason

    # 2. 核心指数行情（当日收盘数据）
    print("[收盘采集] 采集五大指数行情...", file=sys.stderr)
    data["indices"] = collect_indices()

    # 3. 行业板块排行
    print("[收盘采集] 采集行业板块排行...", file=sys.stderr)
    industry_rows = collect_industry()
    data["industry"] = industry_rows[:15]

    # 4. 市场统计摘要
    data["summary"] = compute_summary_stats(industry_rows)

    # 5. 涨停/跌停分析（当日封板情况）
    print("[收盘采集] 采集涨停跌停分析...", file=sys.stderr)
    data["limit_up"] = collect_limit_up_stocks()

    # 6. 指数资金流向（当日）
    print("[收盘采集] 采集资金流向...", file=sys.stderr)
    data["moneyflow"] = collect_all_indices_moneyflow()

    # 7. 近5日K线趋势
    print("[收盘采集] 采集K线趋势...", file=sys.stderr)
    data["kline_trend"] = {
        "上证指数": collect_index_kline("000001", days=5),
        "深证成指": collect_index_kline("399001", days=5),
        "创业板指": collect_index_kline("399006", days=5),
    }

    # 8. 当日涨跌幅排行榜（更全面的采样）
    print("[收盘采集] 采集涨跌幅排行...", file=sys.stderr)
    all_stocks = collect_top_stocks(market="全部", top_n=80)
    gainers = [s for s in all_stocks if isinstance(s.get("涨跌幅(%)"), (int, float)) and s["涨跌幅(%)"] > 0]
    losers = [s for s in all_stocks if isinstance(s.get("涨跌幅(%)"), (int, float)) and s["涨跌幅(%)"] < 0]
    data["top_gainers"] = gainers[:15]
    data["top_losers"] = losers[:15]

    # 9. 成交额排行（取成交额最大的股票，反映资金主战场）
    by_volume = sorted(all_stocks, key=lambda s: s.get("成交额(亿)", 0) or 0 if isinstance(s.get("成交额(亿)"), (int, float)) else 0, reverse=True)
    data["volume_leaders"] = by_volume[:10]

    return data


def main():
    print("=" * 60, file=sys.stderr)
    print(" doubao-market-hotspot 收盘数据采集 (19:45)", file=sys.stderr)
    print(f" 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", file=sys.stderr)
    print("=" * 60, file=sys.stderr)

    data = run_closing_collect()
    filepath = generate_report_json("closing", data)

    print(f"\n[收盘采集] 完成！报告已保存至: {filepath}", file=sys.stderr)
    print(json.dumps({"status": "ok", "filepath": filepath, "timestamp": data["collect_time"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
