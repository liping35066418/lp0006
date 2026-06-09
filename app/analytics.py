from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, extract
from app.models import (
    Order, OrderItem, MoviePlay, Member, MemberRecharge,
    Room, Movie, Snack
)


def parse_date(s: Optional[str]) -> Optional[date]:
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"日期格式错误: {s}")


def _resolve_sql_date(val) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, str):
        try:
            return datetime.strptime(val, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None


def resolve_date_range(
    db: Session,
    start: Optional[date] = None,
    end: Optional[date] = None,
) -> Tuple[date, date]:
    if not start:
        sd = db.query(func.date(func.min(Order.start_time))).scalar()
        start = _resolve_sql_date(sd)
        if start is None:
            start = date.today() - timedelta(days=30)
    if not end:
        end = date.today()
    return start, end


def _d(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def filter_orders_by_date(db: Session, start: Optional[date] = None, end: Optional[date] = None):
    q = db.query(Order).filter(Order.status == "已完成")
    if start:
        q = q.filter(func.date(Order.start_time) >= _d(start))
    if end:
        q = q.filter(func.date(Order.start_time) <= _d(end))
    return q


def get_overview(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
    order_sd, order_ed = resolve_date_range(db, start_date, end_date)

    q = filter_orders_by_date(db, order_sd, order_ed)
    orders = q.all()

    total_orders = len(orders)
    total_revenue = sum(o.total_amount for o in orders)
    total_room_fee = sum(o.room_fee for o in orders)
    total_items = sum(o.items_total for o in orders)
    total_discount = sum(o.discount for o in orders)
    total_hours = sum(o.hours for o in orders)

    member_orders = [o for o in orders if o.is_member]
    guest_orders = [o for o in orders if not o.is_member]
    member_revenue = sum(o.total_amount for o in member_orders)
    guest_revenue = sum(o.total_amount for o in guest_orders)

    order_ids = [o.id for o in orders]
    if order_ids:
        items_profit = db.query(func.sum(OrderItem.profit)).filter(OrderItem.order_id.in_(order_ids)).scalar() or 0
    else:
        items_profit = 0
    room_cost_rate = 0.15
    room_profit = total_room_fee * (1 - room_cost_rate)
    total_profit = round(room_profit + items_profit, 2)

    new_members_q = db.query(Member)
    new_members_q = new_members_q.filter(Member.join_date >= _d(order_sd))
    new_members_q = new_members_q.filter(Member.join_date <= _d(order_ed))
    new_members = new_members_q.count()

    avg_order = round(total_revenue / total_orders, 2) if total_orders else 0

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "total_room_fee": round(total_room_fee, 2),
        "total_items": round(total_items, 2),
        "total_discount": round(total_discount, 2),
        "total_profit": total_profit,
        "items_profit": round(items_profit, 2),
        "room_profit": round(room_profit, 2),
        "total_hours": round(total_hours, 2),
        "avg_order_value": avg_order,
        "avg_hours_per_order": round(total_hours / total_orders, 2) if total_orders else 0,
        "member_orders": len(member_orders),
        "guest_orders": len(guest_orders),
        "member_revenue": round(member_revenue, 2),
        "guest_revenue": round(guest_revenue, 2),
        "member_ratio": round(len(member_orders) / total_orders, 4) if total_orders else 0,
        "new_members": new_members,
    }


def get_traffic_by_hour(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
    q = filter_orders_by_date(db, start_date, end_date)
    orders = q.all()

    hourly_data: Dict[int, Dict] = {h: {"orders": 0, "hours": 0.0, "revenue": 0.0} for h in range(24)}
    for o in orders:
        h = o.start_time.hour
        hourly_data[h]["orders"] += 1
        hourly_data[h]["hours"] += o.hours
        hourly_data[h]["revenue"] += o.total_amount

    return [
        {
            "hour": h,
            "hour_label": f"{h:02d}:00",
            "orders": d["orders"],
            "total_hours": round(d["hours"], 2),
            "revenue": round(d["revenue"], 2),
        }
        for h, d in hourly_data.items()
    ]


def get_traffic_by_weekday(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
    q = filter_orders_by_date(db, start_date, end_date)
    orders = q.all()
    day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    data: Dict[int, Dict] = {i: {"orders": 0, "revenue": 0.0, "hours": 0.0, "count": 0} for i in range(7)}
    for o in orders:
        wd = o.start_time.weekday()
        d = o.start_time.date()
        data[wd]["orders"] += 1
        data[wd]["revenue"] += o.total_amount
        data[wd]["hours"] += o.hours
    result = []
    for i in range(7):
        d = data[i]
        result.append({
            "weekday": i,
            "weekday_name": day_names[i],
            "orders": d["orders"],
            "revenue": round(d["revenue"], 2),
            "total_hours": round(d["hours"], 2),
            "is_weekend": i >= 5,
        })
    return result


def get_traffic_weekend_vs_workday(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict:
    daily = get_daily_summary(db, start_date, end_date)
    workdays = [d for d in daily if not d["is_weekend"]]
    weekends = [d for d in daily if d["is_weekend"]]

    def agg(rows, label):
        days = len(rows)
        return {
            "type": label,
            "total_days": days,
            "total_orders": sum(r["orders"] for r in rows),
            "total_revenue": round(sum(r["revenue"] for r in rows), 2),
            "total_hours": round(sum(r["total_hours"] for r in rows), 2),
            "avg_orders_per_day": round(sum(r["orders"] for r in rows) / days, 2) if days else 0,
            "avg_revenue_per_day": round(sum(r["revenue"] for r in rows) / days, 2) if days else 0,
        }

    return {
        "workday": agg(workdays, "工作日"),
        "weekend": agg(weekends, "周末"),
    }


def get_daily_summary(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
    start_date, end_date = resolve_date_range(db, start_date, end_date)

    q = db.query(
        func.date(Order.start_time).label("d"),
        func.count(Order.id).label("cnt"),
        func.sum(Order.total_amount).label("rev"),
        func.sum(Order.hours).label("hrs"),
        func.sum(Order.room_fee).label("room"),
        func.sum(Order.items_total).label("items"),
    ).filter(
        Order.status == "已完成",
        func.date(Order.start_time) >= _d(start_date),
        func.date(Order.start_time) <= _d(end_date),
    ).group_by("d").order_by("d")

    daily_map = {r.d: r for r in q.all()}
    result = []
    cur = start_date
    while cur <= end_date:
        cs = cur.strftime("%Y-%m-%d")
        r = daily_map.get(cs)
        if r:
            result.append({
                "date": cs,
                "orders": r.cnt or 0,
                "revenue": round(r.rev or 0, 2),
                "total_hours": round(r.hrs or 0, 2),
                "room_fee": round(r.room or 0, 2),
                "items_fee": round(r.items or 0, 2),
                "is_weekend": cur.weekday() >= 5,
                "weekday": cur.weekday(),
            })
        else:
            result.append({
                "date": cs,
                "orders": 0,
                "revenue": 0,
                "total_hours": 0,
                "room_fee": 0,
                "items_fee": 0,
                "is_weekend": cur.weekday() >= 5,
                "weekday": cur.weekday(),
            })
        cur += timedelta(days=1)
    return result


def get_movie_ranking(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None,
                      top_n: int = 20, genre: Optional[str] = None) -> List[Dict]:
    q = db.query(Movie).join(MoviePlay).join(Order).filter(Order.status == "已完成")
    if start_date:
        q = q.filter(func.date(Order.start_time) >= _d(start_date))
    if end_date:
        q = q.filter(func.date(Order.start_time) <= _d(end_date))
    if genre:
        q = q.filter(Movie.genre == genre)

    movie_ids = [m.id for m in q.distinct(Movie.id).all()]
    result = []
    for mid in movie_ids:
        plays_q = db.query(MoviePlay).join(Order).filter(
            MoviePlay.movie_id == mid,
            Order.status == "已完成",
        )
        if start_date:
            plays_q = plays_q.filter(func.date(Order.start_time) >= _d(start_date))
        if end_date:
            plays_q = plays_q.filter(func.date(Order.start_time) <= _d(end_date))
        plays = plays_q.all()
        movie = db.query(Movie).get(mid)
        result.append({
            "movie_id": movie.id,
            "title": movie.title,
            "genre": movie.genre,
            "release_year": movie.release_year,
            "rating": movie.rating,
            "country": movie.country,
            "play_count": len(plays),
            "total_watched_minutes": sum(p.watched_minutes for p in plays),
            "unique_orders": len(set(p.order_id for p in plays)),
        })
    result.sort(key=lambda x: (-x["play_count"], -x["unique_orders"]))
    ranked = []
    for idx, r in enumerate(result):
        r["rank"] = idx + 1
        ranked.append(r)
    return ranked[:top_n]


def get_movie_genre_stats(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
    ranking = get_movie_ranking(db, start_date, end_date, top_n=9999)
    genre_map: Dict[str, Dict] = {}
    for r in ranking:
        g = r["genre"] or "其他"
        if g not in genre_map:
            genre_map[g] = {"genre": g, "play_count": 0, "unique_orders": 0, "movies": 0}
        genre_map[g]["play_count"] += r["play_count"]
        genre_map[g]["unique_orders"] += r["unique_orders"]
        genre_map[g]["movies"] += 1
    return sorted(genre_map.values(), key=lambda x: -x["play_count"])


def get_snack_stats(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None,
                    category: Optional[str] = None) -> List[Dict]:
    q = db.query(OrderItem).join(Order).filter(Order.status == "已完成")
    if start_date:
        q = q.filter(func.date(Order.start_time) >= _d(start_date))
    if end_date:
        q = q.filter(func.date(Order.start_time) <= _d(end_date))
    if category:
        q = q.join(Snack).filter(Snack.category == category)

    snack_data: Dict[int, Dict] = {}
    for item in q.all():
        sid = item.snack_id
        if sid not in snack_data:
            s = db.query(Snack).get(sid)
            snack_data[sid] = {
                "snack_id": s.id,
                "name": s.name,
                "category": s.category,
                "cost_price": s.cost_price,
                "sale_price": s.sale_price,
                "quantity": 0,
                "sales_amount": 0.0,
                "profit": 0.0,
                "order_count": set(),
            }
        snack_data[sid]["quantity"] += item.quantity
        snack_data[sid]["sales_amount"] += item.subtotal
        snack_data[sid]["profit"] += item.profit
        snack_data[sid]["order_count"].add(item.order_id)

    result = []
    for sd in snack_data.values():
        gross_margin = round(sd["profit"] / sd["sales_amount"], 4) if sd["sales_amount"] else 0
        result.append({
            **{k: v for k, v in sd.items() if k != "order_count"},
            "order_count": len(sd["order_count"]),
            "gross_margin": gross_margin,
            "avg_per_order": round(sd["quantity"] / len(sd["order_count"]), 2) if sd["order_count"] else 0,
        })
    result.sort(key=lambda x: -x["sales_amount"])
    for idx, r in enumerate(result):
        r["rank"] = idx + 1
    return result


def get_snack_category_stats(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
    items = get_snack_stats(db, start_date, end_date)
    cat_map: Dict[str, Dict] = {}
    for it in items:
        c = it["category"]
        if c not in cat_map:
            cat_map[c] = {"category": c, "quantity": 0, "sales_amount": 0.0, "profit": 0.0, "items": 0}
        cat_map[c]["quantity"] += it["quantity"]
        cat_map[c]["sales_amount"] += it["sales_amount"]
        cat_map[c]["profit"] += it["profit"]
        cat_map[c]["items"] += 1
    for v in cat_map.values():
        v["sales_amount"] = round(v["sales_amount"], 2)
        v["profit"] = round(v["profit"], 2)
        v["gross_margin"] = round(v["profit"] / v["sales_amount"], 4) if v["sales_amount"] else 0
    return sorted(cat_map.values(), key=lambda x: -x["sales_amount"])


def get_member_overview(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict:
    eff_sd, eff_ed = resolve_date_range(db, start_date, end_date)

    total_members = db.query(func.count(Member.id)).scalar() or 0
    level_stats = db.query(Member.level, func.count(Member.id)).group_by(Member.level).all()
    levels = {lvl: cnt for lvl, cnt in level_stats}

    active_threshold_days = 30
    sleep_threshold_days = 90
    today = date.today()
    active_cut = today - timedelta(days=active_threshold_days)
    sleep_cut = today - timedelta(days=sleep_threshold_days)

    active_members = db.query(Member).filter(Member.last_visit >= active_cut).count()
    sleep_members = db.query(Member).filter(Member.last_visit <= sleep_cut).count()
    normal_members = total_members - active_members - sleep_members

    recharges_q = db.query(MemberRecharge)
    recharges_q = recharges_q.filter(func.date(MemberRecharge.recharge_date) >= _d(eff_sd))
    recharges_q = recharges_q.filter(func.date(MemberRecharge.recharge_date) <= _d(eff_ed))
    recharges = recharges_q.all()
    total_recharge_amount = sum(r.amount for r in recharges)
    total_recharge_bonus = sum(r.bonus for r in recharges)
    recharge_count = len(recharges)
    unique_recharging_members = len(set(r.member_id for r in recharges))

    member_q = db.query(Order).filter(Order.is_member == True, Order.status == "已完成")
    member_q = member_q.filter(func.date(Order.start_time) >= _d(eff_sd))
    member_q = member_q.filter(func.date(Order.start_time) <= _d(eff_ed))
    member_orders = member_q.all()
    unique_consuming_members = len(set(o.member_id for o in member_orders if o.member_id))

    new_members_q = db.query(Member)
    new_members_q = new_members_q.filter(Member.join_date >= _d(eff_sd))
    new_members_q = new_members_q.filter(Member.join_date <= _d(eff_ed))
    new_members = new_members_q.count()

    return {
        "total_members": total_members,
        "level_distribution": levels,
        "active_members": active_members,
        "normal_members": normal_members,
        "sleep_members": sleep_members,
        "active_ratio": round(active_members / total_members, 4) if total_members else 0,
        "sleep_ratio": round(sleep_members / total_members, 4) if total_members else 0,
        "new_members": new_members,
        "total_recharge_amount": round(total_recharge_amount, 2),
        "total_recharge_bonus": round(total_recharge_bonus, 2),
        "recharge_count": recharge_count,
        "avg_recharge_amount": round(total_recharge_amount / recharge_count, 2) if recharge_count else 0,
        "unique_recharging_members": unique_recharging_members,
        "member_consumption_orders": len(member_orders),
        "unique_consuming_members": unique_consuming_members,
        "member_consumption_revenue": round(sum(o.total_amount for o in member_orders), 2),
    }


def get_member_ranking(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None,
                       top_n: int = 50, sort_by: str = "amount") -> List[Dict]:
    mems = db.query(Member).all()
    rows = []
    for m in mems:
        oq = db.query(Order).filter(Order.member_id == m.id, Order.status == "已完成")
        if start_date:
            oq = oq.filter(func.date(Order.start_time) >= _d(start_date))
        if end_date:
            oq = oq.filter(func.date(Order.start_time) <= _d(end_date))
        orders = oq.all()
        rq = db.query(MemberRecharge).filter(MemberRecharge.member_id == m.id)
        if start_date:
            rq = rq.filter(func.date(MemberRecharge.recharge_date) >= _d(start_date))
        if end_date:
            rq = rq.filter(func.date(MemberRecharge.recharge_date) <= _d(end_date))
        recs = rq.all()

        movie_ids = []
        snack_ids = []
        for o in orders:
            for mp in o.plays:
                movie_ids.append(mp.movie_id)
            for it in o.items:
                snack_ids.append(it.snack_id)
        from collections import Counter
        fav_genre = None
        if movie_ids:
            mids = list(set(movie_ids))
            movies_ = db.query(Movie).filter(Movie.id.in_(mids)).all()
            mid_genre = {mv.id: mv.genre for mv in movies_}
            genres = [mid_genre[mi] for mi in movie_ids if mi in mid_genre]
            if genres:
                fav_genre = Counter(genres).most_common(1)[0][0]
        fav_snack = None
        if snack_ids:
            sids = list(set(snack_ids))
            snacks_ = db.query(Snack).filter(Snack.id.in_(sids)).all()
            sid_name = {s.id: s.name for s in snacks_}
            names = [sid_name[si] for si in snack_ids if si in sid_name]
            if names:
                fav_snack = Counter(names).most_common(1)[0][0]

        rows.append({
            "member_id": m.id,
            "name": m.name,
            "level": m.level,
            "phone": m.phone,
            "join_date": str(m.join_date),
            "balance": round(m.balance, 2),
            "last_visit": str(m.last_visit) if m.last_visit else None,
            "total_visits": m.total_visits,
            "consumption_count": len(orders),
            "consumption_amount": round(sum(o.total_amount for o in orders), 2),
            "recharge_count": len(recs),
            "recharge_amount": round(sum(r.amount for r in recs), 2),
            "favorite_genre": fav_genre,
            "favorite_snack": fav_snack,
        })
    sort_keys = {
        "amount": "consumption_amount",
        "count": "consumption_count",
        "recharge": "recharge_amount",
        "visits": "total_visits",
    }
    key = sort_keys.get(sort_by, "consumption_amount")
    rows.sort(key=lambda x: -x[key])
    for idx, r in enumerate(rows):
        r["rank"] = idx + 1
    return rows[:top_n]


def get_room_stats(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[Dict]:
    rooms = db.query(Room).all()
    result = []
    start_date, end_date = resolve_date_range(db, start_date, end_date)
    total_days = (end_date - start_date).days + 1
    operating_hours_per_day = 14
    max_hours = total_days * operating_hours_per_day

    for room in rooms:
        oq = db.query(Order).filter(Order.room_id == room.id, Order.status == "已完成")
        oq = oq.filter(func.date(Order.start_time) >= _d(start_date))
        oq = oq.filter(func.date(Order.start_time) <= _d(end_date))
        orders = oq.all()
        hours = sum(o.hours for o in orders)
        rev = sum(o.total_amount for o in orders)
        util = round(hours / max_hours, 4) if max_hours else 0
        result.append({
            "room_id": room.id,
            "room_name": room.name,
            "capacity": room.capacity,
            "hourly_rate": room.hourly_rate,
            "order_count": len(orders),
            "total_hours": round(hours, 2),
            "revenue": round(rev, 2),
            "avg_order_value": round(rev / len(orders), 2) if orders else 0,
            "avg_hours": round(hours / len(orders), 2) if orders else 0,
            "utilization_rate": util,
        })
    return result


def get_order_detail(db: Session, order_id: Optional[int] = None, order_no: Optional[str] = None) -> Optional[Dict]:
    q = db.query(Order)
    if order_id:
        q = q.filter(Order.id == order_id)
    elif order_no:
        q = q.filter(Order.order_no == order_no)
    else:
        return None
    order = q.first()
    if not order:
        return None
    room = db.query(Room).get(order.room_id)
    member = db.query(Member).get(order.member_id) if order.member_id else None
    items = []
    for it in order.items:
        s = db.query(Snack).get(it.snack_id)
        items.append({
            "snack_id": it.snack_id,
            "snack_name": s.name if s else "",
            "category": s.category if s else "",
            "quantity": it.quantity,
            "unit_price": it.unit_price,
            "unit_cost": it.unit_cost,
            "subtotal": it.subtotal,
            "profit": it.profit,
        })
    plays = []
    for p in order.plays:
        mv = db.query(Movie).get(p.movie_id)
        plays.append({
            "movie_id": p.movie_id,
            "title": mv.title if mv else "",
            "genre": mv.genre if mv else "",
            "play_time": str(p.play_time),
            "watched_minutes": p.watched_minutes,
        })
    return {
        "order_id": order.id,
        "order_no": order.order_no,
        "room_id": order.room_id,
        "room_name": room.name if room else "",
        "member_id": order.member_id,
        "member_name": member.name if member else None,
        "member_level": member.level if member else None,
        "is_member": order.is_member,
        "customer_type": order.customer_type,
        "start_time": str(order.start_time),
        "end_time": str(order.end_time),
        "hours": order.hours,
        "room_fee": order.room_fee,
        "items_total": order.items_total,
        "discount": order.discount,
        "total_amount": order.total_amount,
        "pay_method": order.pay_method,
        "status": order.status,
        "created_at": str(order.created_at),
        "items": items,
        "movies": plays,
    }


def get_order_list(db: Session, start_date: Optional[date] = None, end_date: Optional[date] = None,
                   customer_type: Optional[str] = None, room_id: Optional[int] = None,
                   member_id: Optional[int] = None, page: int = 1, page_size: int = 50) -> Dict:
    q = db.query(Order).filter(Order.status == "已完成")
    if start_date:
        q = q.filter(func.date(Order.start_time) >= _d(start_date))
    if end_date:
        q = q.filter(func.date(Order.start_time) <= _d(end_date))
    if customer_type:
        q = q.filter(Order.customer_type == customer_type)
    if room_id:
        q = q.filter(Order.room_id == room_id)
    if member_id:
        q = q.filter(Order.member_id == member_id)

    total = q.count()
    orders = q.order_by(Order.start_time.desc()).offset((page - 1) * page_size).limit(page_size).all()
    room_ids = list(set(o.room_id for o in orders))
    rooms = {r.id: r.name for r in db.query(Room).filter(Room.id.in_(room_ids)).all()}
    mem_ids = [o.member_id for o in orders if o.member_id]
    members = {m.id: m.name for m in db.query(Member).filter(Member.id.in_(mem_ids)).all()} if mem_ids else {}

    rows = []
    for o in orders:
        rows.append({
            "order_id": o.id,
            "order_no": o.order_no,
            "room_name": rooms.get(o.room_id, ""),
            "member_name": members.get(o.member_id) if o.member_id else None,
            "customer_type": o.customer_type,
            "start_time": str(o.start_time),
            "hours": o.hours,
            "room_fee": o.room_fee,
            "items_total": o.items_total,
            "discount": o.discount,
            "total_amount": o.total_amount,
            "pay_method": o.pay_method,
            "items_count": len(o.items),
            "movies_count": len(o.plays),
        })
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "orders": rows,
    }
