"""API routers."""

from .users import router as users_router
from .recommendations import router as recommendations_router
from .leaderboard import router as leaderboard_router

__all__ = ["users_router", "recommendations_router", "leaderboard_router"]
