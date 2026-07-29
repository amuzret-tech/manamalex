from aiogram.fsm.state import State, StatesGroup

class UserState(StatesGroup):
    language = State()
    captcha = State()
    main_menu = State()

    # خرید شماره
    waiting_for_action = State()
    waiting_link = State()
    waiting_quantity = State()
    confirm_order = State()
    waiting_sms = State()