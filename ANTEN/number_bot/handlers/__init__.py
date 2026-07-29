from .start import router as start_router
from .buy_number import router as buy_router
from .deposit import router as deposit_router
from .account import router as account_router

__all__ = ['start_router', 'buy_router', 'deposit_router', 'account_router']