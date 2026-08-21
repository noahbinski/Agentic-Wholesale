"""Version 1 router assembly."""
from __future__ import annotations

from fastapi import APIRouter

from . import canonical, config, connections, markets, setup, sources, system, taxonomy

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(system.router)
api_router.include_router(setup.router)
api_router.include_router(taxonomy.router)
api_router.include_router(config.router)
api_router.include_router(markets.router)
api_router.include_router(sources.router)
api_router.include_router(connections.router)
api_router.include_router(canonical.router)
