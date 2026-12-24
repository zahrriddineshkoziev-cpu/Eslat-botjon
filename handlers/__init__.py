from aiogram import Router

from . import birthday, daily, important, manage, medicine, prayer, start


def get_router() -> Router:
    """Barcha bo'lim routerlarini bitta routerga yig'adi.
    Tartib muhim: manage (umumiy 'fallback') eng oxirida turishi kerak."""
    root = Router()
    root.include_routers(
        start.router,
        daily.router,
        prayer.router,
        medicine.router,
        birthday.router,
        important.router,
        manage.router,
    )
    return root
