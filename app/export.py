import csv
import io
from datetime import date
from pathlib import Path
from typing import Optional, Any
from sqlalchemy.orm import Session
import pandas as pd
from app.config import BASE_DIR
from app.analytics import (
    parse_date, get_overview, get_daily_summary, get_traffic_by_hour,
    get_traffic_by_weekday, get_movie_ranking, get_snack_stats,
    get_member_overview, get_member_ranking, get_room_stats, get_order_list
)


EXPORT_DIR = BASE_DIR / "exports"


def _to_dataframe(data, columns=None):
    if isinstance(data, list):
        return pd.DataFrame(data)
    if isinstance(data, dict):
        flat = {}
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                flat[k] = str(v)
            else:
                flat[k] = v
        return pd.DataFrame([flat])
    return pd.DataFrame()


def _export_csv(data, filename: str) -> Path:
    df = _to_dataframe(data)
    path = EXPORT_DIR / f"{filename}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def _export_xlsx(sheets_data, filename: str) -> Path:
    path = EXPORT_DIR / f"{filename}.xlsx"
    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        for sheet_name, data in sheets_data.items():
            df = _to_dataframe(data)
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    return path


def export_report(db: Session, module: str, fmt: str,
                  start_date: Optional[date] = None,
                  end_date: Optional[date] = None) -> Path:
    ts = date.today().strftime("%Y%m%d")
    filename = f"cinema_{module}_{ts}"
    fmt = fmt.lower()

    if module == "overview":
        data = get_overview(db, start_date, end_date)
        daily = get_daily_summary(db, start_date, end_date)
        if fmt == "csv":
            return _export_csv(daily, filename + "_daily")
        sheets = {"经营总览": [data], "每日经营数据": daily}
        return _export_xlsx(sheets, filename)

    if module == "daily":
        daily = get_daily_summary(db, start_date, end_date)
        if fmt == "csv":
            return _export_csv(daily, filename)
        return _export_xlsx({"每日经营数据": daily}, filename)

    if module == "traffic":
        h = get_traffic_by_hour(db, start_date, end_date)
        w = get_traffic_by_weekday(db, start_date, end_date)
        if fmt == "csv":
            return _export_csv(h, filename + "_hour")
        return _export_xlsx({"时段分布": h, "周分布": w}, filename)

    if module == "movie":
        m = get_movie_ranking(db, start_date, end_date, top_n=9999)
        if fmt == "csv":
            return _export_csv(m, filename)
        return _export_xlsx({"影片点播排行": m}, filename)

    if module == "snack":
        s = get_snack_stats(db, start_date, end_date)
        if fmt == "csv":
            return _export_csv(s, filename)
        return _export_xlsx({"商品销售统计": s}, filename)

    if module == "member":
        ov = get_member_overview(db, start_date, end_date)
        rk = get_member_ranking(db, start_date, end_date, top_n=9999)
        if fmt == "csv":
            return _export_csv(rk, filename + "_ranking")
        return _export_xlsx({"会员总览": [ov], "会员消费排行": rk}, filename)

    if module == "room":
        r = get_room_stats(db, start_date, end_date)
        if fmt == "csv":
            return _export_csv(r, filename)
        return _export_xlsx({"包间使用统计": r}, filename)

    if module == "orders":
        ol = get_order_list(db, start_date, end_date, page=1, page_size=99999)
        orders = ol["orders"]
        if fmt == "csv":
            return _export_csv(orders, filename)
        return _export_xlsx({"订单明细": orders}, filename)

    raise ValueError(f"未知模块: {module}")
