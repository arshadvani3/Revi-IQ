"""Revi IQ FastAPI app. Loads the synthetic dataset + foundation once at
startup, then serves the three revenue-lever endpoints (upsell, churn/
campaign, discovery) plus read-only catalog endpoints for the frontend.
"""

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from app.routers import catalog, churn, discovery, upsell
from app.state import load_state


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_state()
    yield


app = FastAPI(title="Revi IQ API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://localhost:\d+|https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalog.router, tags=["catalog"])
app.include_router(upsell.router, tags=["upsell"])
app.include_router(churn.router, tags=["churn"])
app.include_router(discovery.router, tags=["discovery"])


@app.get("/health")
def health():
    return {"status": "ok"}
