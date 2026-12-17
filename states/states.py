from aiogram.filters.state import StatesGroup, State

class LoadSchedule(StatesGroup):
    schedule = State()

class CourseSettings(StatesGroup):
    waiting_for_code = State()
    waiting_for_notify_time = State()
