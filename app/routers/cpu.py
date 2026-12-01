# app/routers/cpu.py
from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v1/cpu", tags=["cpu"])


@router.get("")
def read_cpu(request: Request) -> dict:
    return request.app.state.collector.get_cpu_tab()