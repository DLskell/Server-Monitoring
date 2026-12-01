from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v1/memory-disk", tags=["memory-disk"])


@router.get("")
def read_memory_disk(request: Request) -> dict:
    return request.app.state.collector.get_memory_disk_tab()