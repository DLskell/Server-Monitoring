# app/routers/network.py
from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v1/network", tags=["network"])


@router.get("")
def read_network(request: Request) -> dict:
    return request.app.state.collector.get_network_tab()