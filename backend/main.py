from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from routers import execute, schema, compile, examples, projects, pipeline_nodes, scripts, versions, agent
from routers.nodes import router as nodes_router
from routers.graph import router as graph_router
from pathlib import Path

# Import new node modules so they register on startup
import engine.nodes_pandas
import engine.nodes_numpy
import engine.nodes_streamlit
import engine.nodes_openai
import engine.nodes_polars
import engine.nodes_datasets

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
app.include_router(pipeline_nodes.router, prefix="/api", tags=["pipeline-nodes"])
app.include_router(scripts.router)
app.include_router(versions.router)
app.include_router(agent.router)
app.include_router(nodes_router)
app.include_router(graph_router)

# Serve example data files as static
examples_dir = Path(__file__).parent / "examples" / "data"
if examples_dir.exists():
    app.mount("/api/examples/data", StaticFiles(directory=str(examples_dir)), name="example-data")

@app.get("/api/health")
def health():
    return {"status": "ok"}