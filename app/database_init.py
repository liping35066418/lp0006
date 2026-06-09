from datetime import datetime, timedelta, date
import random
import uuid
from sqlalchemy.orm import Session
from app.models import (
    Base, engine, SessionLocal,
    Room, Movie, Snack, Member, Order, OrderItem, MoviePlay, MemberRecharge
)
from app.logger import logger
from app.config import config


MOVIES_DATA = [
    ("流浪地球2", "科幻", 173, 2023, 8.3, "中国"),
    ("满江红", "悬疑", 159, 2023, 7.8, "中国"),
    ("奥本海默", "传记", 180, 2023, 8.9, "美国"),
    ("芭比", "喜剧", 114, 2023, 7.5, "美国"),
    ("消失的她", "悬疑", 122, 2023, 7.4, "中国"),
    ("孤注一掷", "犯罪", 130, 2023, 7.3, "中国"),
    ("封神第一部", "奇幻", 148, 2023, 8.0, "中国"),
    ("碟中谍7", "动作", 163, 2023, 7.9, "美国"),
    ("蜘蛛侠：纵横宇宙", "动画", 140, 2023, 8.8, "美国"),
    ("热辣滚烫", "喜剧", 129, 2024, 7.6, "中国"),
    ("飞驰人生2", "喜剧", 128, 2024, 7.8, "中国"),
    ("第二十条", "剧情", 134, 2024, 7.7, "中国"),
    ("周处除三害", "犯罪", 134, 2024, 8.3, "中国台湾"),
    ("沙丘2", "科幻", 166, 2024, 8.6, "美国"),
    ("哥斯拉大战金刚2", "科幻", 115, 2024, 6.8, "美国"),
    ("功夫熊猫4", "动画", 93, 2024, 7.2, "美国"),
    ("疯狂动物城2", "动画", 108, 2024, 8.2, "美国"),
    ("死侍与金刚狼", "动作", 127, 2024, 8.0, "美国"),
    ("小丑2", "剧情", 134, 2024, 7.0, "美国"),
    ("毒液：最后一舞", "科幻", 109, 2024, 7.1, "美国"),
    ("长津湖", "战争", 176, 2021, 7.4, "中国"),
    ("你好，李焕英", "喜剧", 128, 2021, 7.9, "中国"),
    ("哪吒之魔童降世", "动画", 110, 2019, 8.4, "中国"),
    ("复仇者联盟4", "动作", 181, 2019, 8.5, "美国"),
    ("星际穿越", "科幻", 169, 2014, 9.4, "美国"),
    ("盗梦空间", "科幻", 148, 2010, 9.4, "美国"),
    ("泰坦尼克号", "爱情", 194, 1997, 9.5, "美国"),
    ("千与千寻", "动画", 125, 2001, 9.4, "日本"),
    ("哈利波特与魔法石", "奇幻", 152, 2001, 9.1, "英国"),
    ("海上钢琴师", "剧情", 165, 1998, 9.3, "意大利"),
]

SNACKS_DATA = [
    ("爆米花(大桶)", "食品", 8, 28, 100),
    ("爆米花(小桶)", "食品", 5, 18, 100),
    ("可乐(大杯)", "饮品", 4, 15, 100),
    ("可乐(中杯)", "饮品", 3, 12, 100),
    ("雪碧(大杯)", "饮品", 4, 15, 100),
    ("橙汁", "饮品", 6, 18, 100),
    ("柠檬茶", "饮品", 5, 16, 100),
    ("奶茶", "饮品", 8, 22, 100),
    ("咖啡(美式)", "饮品", 6, 20, 100),
    ("咖啡(拿铁)", "饮品", 8, 25, 100),
    ("薯条", "食品", 5, 18, 100),
    ("鸡米花", "食品", 7, 22, 100),
    ("烤翅(4只)", "食品", 10, 28, 100),
    ("热狗", "食品", 5, 18, 100),
    ("坚果拼盘", "食品", 12, 38, 50),
    ("水果拼盘", "食品", 15, 48, 50),
    ("哈根达斯", "食品", 18, 38, 50),
    ("薯片(大包)", "食品", 8, 25, 100),
    ("巧克力", "食品", 6, 18, 100),
    ("瓶装矿泉水", "饮品", 1, 8, 200),
]

MEMBER_NAMES = [
    "张伟", "王芳", "李娜", "刘洋", "陈静", "杨帆", "赵磊", "黄丽",
    "周杰", "吴敏", "徐鹏", "孙悦", "马超", "朱琳", "胡军", "郭敏",
    "何强", "高翔", "林燕", "罗宇", "郑爽", "谢丹", "韩雪", "唐亮",
    "冯磊", "董超", "萧然", "程凯", "曹颖", "袁浩",
]


def init_rooms(db: Session):
    if db.query(Room).count() > 0:
        return
    for r in config["business"]["rooms"]:
        room = Room(id=r["id"], name=r["name"], capacity=r["capacity"], hourly_rate=r["hourly_rate"])
        db.add(room)
    db.commit()
    logger.info("包间数据初始化完成")


def init_movies(db: Session):
    if db.query(Movie).count() > 0:
        return
    for title, genre, dur, year, rating, country in MOVIES_DATA:
        db.add(Movie(title=title, genre=genre, duration_min=dur, release_year=year, rating=rating, country=country))
    db.commit()
    logger.info("影片数据初始化完成")


def init_snacks(db: Session):
    if db.query(Snack).count() > 0:
        return
    for name, cat, cost, sale, stock in SNACKS_DATA:
        db.add(Snack(name=name, category=cat, cost_price=cost, sale_price=sale, stock=stock))
    db.commit()
    logger.info("商品数据初始化完成")


def init_members(db: Session, count: int = 120):
    if db.query(Member).count() > 0:
        return
    start_join = date.today() - timedelta(days=365 * 3)
    levels = ["普通", "普通", "普通", "银卡", "银卡", "金卡", "钻石"]
    for i in range(count):
        join_d = start_join + timedelta(days=random.randint(0, 365 * 3 - 30))
        last_v = join_d + timedelta(days=random.randint(0, (date.today() - join_d).days))
        total_visits = random.randint(1, 80)
        level = random.choice(levels)
        balance = round(random.uniform(0, 2000), 2) if random.random() > 0.2 else 0
        total_cons = round(random.uniform(100, 30000), 2)
        phone = f"1{random.choice([3,5,7,8,9])}{''.join([str(random.randint(0,9)) for _ in range(9)])}"
        m = Member(
            name=MEMBER_NAMES[i % len(MEMBER_NAMES)] + str(random.randint(1, 999)),
            phone=phone,
            gender=random.choice(["男", "女"]),
            join_date=join_d,
            level=level,
            balance=balance,
            total_consumption=total_cons,
            last_visit=last_v,
            total_visits=total_visits,
        )
        db.add(m)
    db.commit()
    logger.info(f"会员数据初始化完成，共{count}名会员")


def _gen_order_no():
    return "CIN" + datetime.now().strftime("%Y%m%d%H%M%S") + str(uuid.uuid4().hex[:6]).upper()


def generate_historical_orders(db: Session, days: int = 90):
    if db.query(Order).count() > 0:
        return
    today = date.today()
    rooms = db.query(Room).all()
    members = db.query(Member).all()
    movies = db.query(Movie).all()
    snacks = db.query(Snack).all()

    for d in range(days, 0, -1):
        current_date = today - timedelta(days=d)
        weekday = current_date.weekday()
        is_weekend = weekday >= 5
        base_orders = 6 if is_weekend else 3
        total_orders = base_orders + random.randint(0, 5)

        for _ in range(total_orders):
            hour_weights = [
                (9, 0.02), (10, 0.05), (11, 0.08), (12, 0.10), (13, 0.10),
                (14, 0.08), (15, 0.08), (16, 0.08), (17, 0.06), (18, 0.08),
                (19, 0.10), (20, 0.10), (21, 0.05), (22, 0.02),
            ]
            hours = [h for h, _ in hour_weights]
            weights = [w for _, w in hour_weights]
            start_h = random.choices(hours, weights=weights, k=1)[0]
            start_m = random.choice([0, 15, 30, 45])
            start_dt = datetime(current_date.year, current_date.month, current_date.day, start_h, start_m)
            hours_rented = random.choice([1.5, 2, 2, 2.5, 3, 3, 4, 5])
            end_dt = start_dt + timedelta(hours=hours_rented)

            is_mem = random.random() < 0.45
            member = None
            if is_mem and members:
                member = random.choice(members)
                cust_type = "会员"
            else:
                cust_type = "散客"

            room = random.choice(rooms)
            room_fee = round(room.hourly_rate * hours_rented, 2)
            discount = 0
            if is_mem and member:
                if member.level == "银卡":
                    discount = round(room_fee * 0.1, 2)
                elif member.level == "金卡":
                    discount = round(room_fee * 0.15, 2)
                elif member.level == "钻石":
                    discount = round(room_fee * 0.25, 2)

            num_items = random.choices([0, 1, 2, 3, 4, 5], weights=[0.15, 0.25, 0.25, 0.2, 0.1, 0.05], k=1)[0]
            order_items_data = []
            items_total = 0
            for _ in range(num_items):
                snack = random.choice(snacks)
                qty = random.randint(1, 4)
                sub = round(snack.sale_price * qty, 2)
                prof = round((snack.sale_price - snack.cost_price) * qty, 2)
                order_items_data.append({
                    "snack": snack,
                    "quantity": qty,
                    "unit_price": snack.sale_price,
                    "unit_cost": snack.cost_price,
                    "subtotal": sub,
                    "profit": prof,
                })
                items_total += sub

            total_amount = round(room_fee + items_total - discount, 2)
            pay_method = random.choices(
                ["微信", "支付宝", "会员卡", "现金"],
                weights=[0.45, 0.30, 0.20 if is_mem else 0.02, 0.05],
                k=1
            )[0]

            order = Order(
                order_no=_gen_order_no(),
                room_id=room.id,
                member_id=member.id if member else None,
                is_member=is_mem,
                customer_type=cust_type,
                start_time=start_dt,
                end_time=end_dt,
                hours=hours_rented,
                room_fee=room_fee,
                items_total=items_total,
                discount=discount,
                total_amount=total_amount,
                pay_method=pay_method,
                status="已完成",
                created_at=start_dt - timedelta(minutes=random.randint(1, 10)),
            )
            db.add(order)
            db.flush()

            for oid in order_items_data:
                db.add(OrderItem(
                    order_id=order.id,
                    snack_id=oid["snack"].id,
                    quantity=oid["quantity"],
                    unit_price=oid["unit_price"],
                    unit_cost=oid["unit_cost"],
                    subtotal=oid["subtotal"],
                    profit=oid["profit"],
                ))

            num_movies = random.choices([0, 1, 2, 3], weights=[0.05, 0.45, 0.35, 0.15], k=1)[0]
            played_set = set()
            for idx in range(num_movies):
                movie = random.choice(movies)
                if movie.id in played_set:
                    continue
                played_set.add(movie.id)
                play_offset = int(hours_rented / (num_movies + 1) * (idx + 1) * 60)
                play_t = start_dt + timedelta(minutes=play_offset)
                watched = min(movie.duration_min or 120, int(hours_rented * 60 / num_movies * 0.9))
                db.add(MoviePlay(
                    order_id=order.id,
                    movie_id=movie.id,
                    play_time=play_t,
                    watched_minutes=watched,
                ))

            if is_mem and member:
                member.total_consumption += total_amount
                member.total_visits += 1
                if pay_method == "会员卡":
                    member.balance = max(0, member.balance - total_amount)
                if member.last_visit < current_date:
                    member.last_visit = current_date

    db.commit()

    if db.query(MemberRecharge).count() == 0:
        for member in members:
            if member.level in ["普通"]:
                continue
            num_recs = random.randint(1, 10)
            for _ in range(num_recs):
                rec_date = member.join_date + timedelta(days=random.randint(0, (today - member.join_date).days))
                amount = random.choice([100, 200, 300, 500, 500, 1000, 2000])
                bonus = round(amount * random.choice([0, 0.05, 0.1, 0.15, 0.2]), 2)
                pay = random.choice(["微信", "支付宝", "现金"])
                db.add(MemberRecharge(
                    member_id=member.id,
                    recharge_date=datetime(rec_date.year, rec_date.month, rec_date.day,
                                           random.randint(10, 22), random.randint(0, 59)),
                    amount=amount,
                    bonus=bonus,
                    pay_method=pay,
                    operator="系统",
                ))
        db.commit()

    logger.info(f"历史数据生成完成，覆盖{days}天")


def init_database(generate_sample: bool = True):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_rooms(db)
        init_movies(db)
        init_snacks(db)
        init_members(db)
        if generate_sample:
            generate_historical_orders(db)
    finally:
        db.close()
