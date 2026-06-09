from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from sqlalchemy.orm import Session
from typing import Optional

from app.config import config
from app.logger import logger
from app.models import get_db
from app.database_init import init_database
from app.analytics import (
    parse_date,
    get_overview,
    get_daily_summary,
    get_traffic_by_hour,
    get_traffic_by_weekday,
    get_traffic_weekend_vs_workday,
    get_movie_ranking,
    get_movie_genre_stats,
    get_snack_stats,
    get_snack_category_stats,
    get_member_overview,
    get_member_ranking,
    get_room_stats,
    get_order_detail,
    get_order_list,
)
from app.export import export_report
from app.schemas import (
    ApiResponse, DateRange, TrafficQuery, MovieQuery,
    SnackQuery, MemberQuery, OrderListQuery, ExportQuery
)

app = FastAPI(
    title="私人影吧经营分析系统",
    description="整合包间订单、影片点播、零食售卖、会员消费等全量数据的经营分析体系",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    logger.info("启动数据分析服务...")
    init_database(generate_sample=True)
    logger.info(f"服务启动完成，监听 {config['server']['host']}:{config['server']['port']}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("服务关闭")


@app.get("/", response_model=ApiResponse)
async def root():
    return ApiResponse(data={
        "service": "私人影吧经营分析系统",
        "version": "1.0.0",
        "port": config["server"]["port"],
        "docs": "/docs",
    })


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "cinema-analytics", "port": config["server"]["port"]}


@app.get("/api/overview", response_model=ApiResponse)
async def api_overview(
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_overview(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"概览查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/daily", response_model=ApiResponse)
async def api_daily(
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_daily_summary(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"每日经营查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/traffic/hour", response_model=ApiResponse)
async def api_traffic_hour(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_traffic_by_hour(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"时段客流查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/traffic/weekday", response_model=ApiResponse)
async def api_traffic_weekday(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_traffic_by_weekday(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"周客流查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/traffic/weekend", response_model=ApiResponse)
async def api_traffic_weekend(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_traffic_weekend_vs_workday(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"周末/工作日对比查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/traffic/full", response_model=ApiResponse)
async def api_traffic_full(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = {
            "by_hour": get_traffic_by_hour(db, sd, ed),
            "by_weekday": get_traffic_by_weekday(db, sd, ed),
            "weekend_vs_workday": get_traffic_weekend_vs_workday(db, sd, ed),
        }
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"客流全量查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/movie/ranking", response_model=ApiResponse)
async def api_movie_ranking(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    top_n: int = Query(20, ge=1, le=200),
    genre: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_movie_ranking(db, sd, ed, top_n=top_n, genre=genre)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"影片排行查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/movie/genres", response_model=ApiResponse)
async def api_movie_genres(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_movie_genre_stats(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"影片类型统计查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/snack/stats", response_model=ApiResponse)
async def api_snack_stats(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_snack_stats(db, sd, ed, category=category)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"商品统计查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/snack/categories", response_model=ApiResponse)
async def api_snack_categories(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_snack_category_stats(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"商品分类统计查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/member/overview", response_model=ApiResponse)
async def api_member_overview(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_member_overview(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"会员概览查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/member/ranking", response_model=ApiResponse)
async def api_member_ranking(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    top_n: int = Query(50, ge=1, le=500),
    sort_by: str = Query("amount", description="amount/count/recharge/visits"),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_member_ranking(db, sd, ed, top_n=top_n, sort_by=sort_by)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"会员排行查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/room/stats", response_model=ApiResponse)
async def api_room_stats(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_room_stats(db, sd, ed)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"包间统计查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/orders", response_model=ApiResponse)
async def api_order_list(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    customer_type: Optional[str] = Query(None, description="散客/会员"),
    room_id: Optional[int] = Query(None),
    member_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = get_order_list(db, sd, ed, customer_type, room_id, member_id, page, page_size)
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"订单列表查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/orders/{order_id}", response_model=ApiResponse)
async def api_order_detail(
    order_id: int,
    db: Session = Depends(get_db),
):
    try:
        data = get_order_detail(db, order_id=order_id)
        if not data:
            raise HTTPException(status_code=404, detail="订单不存在")
        return ApiResponse(data=data)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"订单详情查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/orders/by_no/{order_no}", response_model=ApiResponse)
async def api_order_detail_by_no(
    order_no: str,
    db: Session = Depends(get_db),
):
    try:
        data = get_order_detail(db, order_no=order_no)
        if not data:
            raise HTTPException(status_code=404, detail="订单不存在")
        return ApiResponse(data=data)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"订单详情查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard", response_model=ApiResponse)
async def api_dashboard(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        data = {
            "overview": get_overview(db, sd, ed),
            "daily": get_daily_summary(db, sd, ed),
            "traffic_hour": get_traffic_by_hour(db, sd, ed),
            "top_movies": get_movie_ranking(db, sd, ed, top_n=10),
            "top_snacks": get_snack_stats(db, sd, ed)[:10],
            "member_overview": get_member_overview(db, sd, ed),
            "room_stats": get_room_stats(db, sd, ed),
        }
        return ApiResponse(data=data)
    except Exception as e:
        logger.exception(f"仪表盘查询失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/export")
async def api_export(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    module: str = Query("overview", description="overview/daily/traffic/movie/snack/member/room/orders"),
    format: str = Query("xlsx", description="xlsx/csv"),
    db: Session = Depends(get_db),
):
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        path = export_report(db, module, format, sd, ed)
        logger.info(f"报表导出成功: {path}")
        return FileResponse(
            path=str(path),
            filename=path.name,
            media_type=(
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                if format == "xlsx" else "text/csv"
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"报表导出失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/drilldown/order_from_daily")
async def api_drilldown_daily(
    date: str = Query(..., description="日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        d = parse_date(date)
        return api_order_list(
            start_date=date,
            end_date=date,
            customer_type=None,
            room_id=None,
            member_id=None,
            page=1,
            page_size=500,
            db=db,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/drilldown/movie_orders")
async def api_drilldown_movie(
    movie_id: int = Query(...),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    from app.models import MoviePlay, Order
    try:
        sd = parse_date(start_date)
        ed = parse_date(end_date)
        q = db.query(Order).join(MoviePlay).filter(
            MoviePlay.movie_id == movie_id,
            Order.status == "已完成",
        )
        if sd:
            from sqlalchemy import func
            q = q.filter(func.date(Order.start_time) >= sd.strftime("%Y-%m-%d"))
        if ed:
            from sqlalchemy import func
            q = q.filter(func.date(Order.start_time) <= ed.strftime("%Y-%m-%d"))
        total = q.count()
        orders = q.order_by(Order.start_time.desc()).offset((page - 1) * page_size).limit(page_size).all()
        from app.analytics import get_order_detail
        rows = []
        for o in orders:
            od = get_order_detail(db, order_id=o.id)
            rows.append(od)
        return ApiResponse(data={
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "orders": rows,
        })
    except Exception as e:
        logger.exception(f"影片下钻失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
