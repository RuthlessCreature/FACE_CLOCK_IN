from fastapi import APIRouter

from app.api.routes import (
    alerts,
    auth,
    checkins,
    health,
    rules,
    simulator,
    stations,
    storage,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(stations.router)
api_router.include_router(simulator.router)
api_router.include_router(storage.router)
api_router.include_router(checkins.router)
api_router.include_router(alerts.router)
api_router.include_router(rules.router)
api_router.include_router(health.router)
