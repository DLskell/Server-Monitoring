from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v1/sensors", tags=["sensors"])


@router.get("")
def read_sensors(request: Request) -> dict:
    return request.app.state.collector.get_sensors_tab()