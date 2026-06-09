from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field


class DateRange(BaseModel):
    start_date: Optional[str] = Field(None, description="开始日期 YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="结束日期 YYYY-MM-DD")


class TrafficQuery(DateRange):
    period: Optional[str] = Field("hour", description="时段维度: hour/weekday/weekend")


class MovieQuery(DateRange):
    top_n: int = Field(20, ge=1, le=200)
    genre: Optional[str] = None


class SnackQuery(DateRange):
    category: Optional[str] = None


class MemberQuery(DateRange):
    top_n: int = Field(50, ge=1, le=500)
    sort_by: str = Field("amount", description="排序: amount/count/recharge/visits")


class OrderListQuery(DateRange):
    customer_type: Optional[str] = None
    room_id: Optional[int] = None
    member_id: Optional[int] = None
    page: int = 1
    page_size: int = 50


class ExportQuery(DateRange):
    format: str = Field("xlsx", description="导出格式: xlsx/csv")
    module: str = Field("overview", description="模块: overview/daily/traffic/movie/snack/member/room/orders")


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Any = None
