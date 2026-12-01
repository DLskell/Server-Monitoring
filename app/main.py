import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import FileResponse
from app.collector import SystemCollector
from app.routers import cpu, memory_disk, network, overview, processes, sensors

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

MONITOR_USER = os.environ["MONITOR_USER"].encode()
MONITOR_PASSWORD = os.environ["MONITOR_PASSWORD"].encode()
security = HTTPBasic()


def require_auth(credentials: HTTPBasicCredentials = Depends(security)) -> None:
    user_ok = secrets.compare_digest(credentials.username.encode(), MONITOR_USER)
    pass_ok = secrets.compare_digest(credentials.password.encode(), MONITOR_PASSWORD)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Non autorisé",
            headers={"WWW-Authenticate": "Basic"},
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.collector = SystemCollector()
    yield


app = FastAPI(
    title="Server Monitor API",
    lifespan=lifespan,
    dependencies=[Depends(require_auth)],
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.include_router(overview.router)
app.include_router(cpu.router)
app.include_router(memory_disk.router)
app.include_router(network.router)
app.include_router(processes.router)
app.include_router(sensors.router)


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "home.html")


@app.get("/monitor", include_in_schema=False)
def monitor() -> FileResponse:
    return FileResponse(STATIC_DIR / "monitor.html")