from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from app.collector import SystemCollector
from app.routers import cpu, memory_disk, network, overview, processes, sensors

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.collector = SystemCollector()
    yield


app = FastAPI(title="Server Monitor API", lifespan=lifespan)
app.include_router(overview.router)
app.include_router(cpu.router)
app.include_router(memory_disk.router)
app.include_router(network.router)
app.include_router(processes.router)
app.include_router(sensors.router)


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")