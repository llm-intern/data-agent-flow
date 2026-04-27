from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from routers import execute, schema, compile, examples, projects
from pathlib import Path

app = FastAPI(title="Data Agent Flow Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(execute.router, prefix="/api", tags=["execute"])
app.include_router(schema.router, prefix="/api", tags=["schema"])
app.include_router(compile.router, prefix="/api", tags=["compile"])
app.include_router(examples.router, prefix="/api", tags=["examples"])
app.include_router(projects.router, prefix="/api", tags=["projects"])

# Serve example data files as static
examples_dir = Path(__file__).parent / "examples" / "data"
if examples_dir.exists():
    app.mount("/api/examples/data", StaticFiles(directory=str(examples_dir)), name="example-data")

@app.get("/api/health")
def health():
    return {"status": "ok"}
