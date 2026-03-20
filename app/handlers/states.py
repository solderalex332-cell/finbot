from aiogram.fsm.state import State, StatesGroup


class AddTransaction(StatesGroup):
    waiting_category = State()
    waiting_amount = State()
    waiting_description = State()


class SetBudget(StatesGroup):
    waiting_amount = State()


class AddCategory(StatesGroup):
    waiting_name = State()
