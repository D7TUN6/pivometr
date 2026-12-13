STRINGS = {
    "ru": {
        "welcome": "привет! я pivometr - бот для подсчёта выпитого.\n\nнапиши \"хочу выпить [напиток]\" чтобы записать.\n\nвыбери язык / choose language:",
        "lang_chosen": "язык установлен: русский",
        "lang_set": "язык установлен: русский",
        "lang_invalid": "доступные языки: en, ru",
        "help": "команды:\nхочу выпить [напиток] - записать выпитое\n/top - топ пьющих\n/top [напиток] - топ по напитку\n/drinks - список напитков\n/add - добавить напиток\n/delete - удалить напиток\n/lang en/ru - выбрать язык",
        "drank": "@{username} выпил {amount} литров {drink}",
        "no_username": "-set username first-",
        "unknown_drink": "нет такого напитка! напиши /drinks чтобы посмотреть список.",
        "drink_added": "напиток \"{drink}\" добавлен!",
        "drink_already_exists": "такой напиток уже есть!",
        "drinks_title": "доступные напитки:",
        "drinks_empty": "нет напитков!",
        "top_title": "топ пьющих (литры):",
        "top_empty": "никто еще ничего не выпил!",
        "top_entry": "#{rank} {username} - {total} л",
        "top_drink_title": "топ по {drink} (литры):",
        "add_menu_title": "выбери напиток или напиши свой:",
        "add_custom_placeholder": "напиши название напитка...",
        "add_rate_limit": "лимит добавлений на сегодня: {count} из {limit}",
        "add_custom_success": "напиток \"{drink}\" добавлен!",
        "add_custom_empty": "название не может быть пустым!",
        "delete_menu_title": "выбери напиток для удаления:",
        "delete_done": "напиток \"{drink}\" удален!",
        "delete_not_found": "напиток не найден!",
        "delete_default": "нельзя удалить напиток по умолчанию!",
        "delete_forbidden": "только админы и создатель чата могут удалять напитки!",
        "delete_empty": "нет напитков для удаления!",
        "back": "назад",
    },
    "en": {
        "welcome": "hi! i'm pivometr - a drinking counter bot.\n\nwrite \"i want [drink]\" to log.\n\nchoose language / выбери язык:",
        "lang_chosen": "language set: english",
        "lang_set": "language set: english",
        "lang_invalid": "available languages: en, ru",
        "help": "commands:\ni want [drink] - log a drink\n/top - top drinkers\n/top [drink] - top by drink\n/drinks - list drinks\n/add - add a drink\n/delete - delete a drink\n/lang en/ru - set language",
        "drank": "@{username} drank {amount} liters of {drink}",
        "no_username": "-set username first-",
        "unknown_drink": "unknown drink! write /drinks to see the list.",
        "drink_added": "drink \"{drink}\" added!",
        "drink_already_exists": "this drink already exists!",
        "drinks_title": "available drinks:",
        "drinks_empty": "no drinks!",
        "top_title": "top drinkers (liters):",
        "top_empty": "nobody has drunk anything yet!",
        "top_entry": "#{rank} {username} - {total} l",
        "top_drink_title": "top by {drink} (liters):",
        "add_menu_title": "choose a drink or type your own:",
        "add_custom_placeholder": "type drink name...",
        "add_rate_limit": "add limit today: {count} of {limit}",
        "add_custom_success": "drink \"{drink}\" added!",
        "add_custom_empty": "name cannot be empty!",
        "delete_menu_title": "choose a drink to delete:",
        "delete_done": "drink \"{drink}\" deleted!",
        "delete_not_found": "drink not found!",
        "delete_default": "cannot delete default drink!",
        "delete_forbidden": "only admins and chat creator can delete drinks!",
        "delete_empty": "no drinks to delete!",
        "back": "back",
    },
}


def t(key, lang="ru"):
    return STRINGS.get(lang, STRINGS.get("ru", {})).get(key, STRINGS.get("ru", {}).get(key, key))


def t_fmt(key, lang, args=None):
    s = t(key, lang)
    if args:
        for k, v in args.items():
            s = s.replace(k, v)
    return s
