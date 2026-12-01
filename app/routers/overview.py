from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v1/overview", tags=["overview"])


@router.get("")
def read_overview(request: Request) -> dict:
    return request.app.state.collector.get_overview_tab()