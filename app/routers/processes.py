from fastapi import APIRouter, Query, Request

router = APIRouter(prefix="/api/v1/processes", tags=["processes"])


@router.get("")
def read_processes(
    request: Request,
    limit: int = Query(default=30, ge=1, le=200),
    sort_by: str = Query(default="cpu", pattern="^(cpu|mem)$"),
) -> dict:
    return request.app.state.collector.get_processes_tab(limit=limit, sort_by=sort_by)