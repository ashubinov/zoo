from fastapi.responses import JSONResponse


def error(status, message, field=None):
    return JSONResponse({"message": message, "field": field}, status_code=status)


async def http_error(request, exc):
    if isinstance(exc.detail, dict):
        return error(exc.status_code, **exc.detail)
    return error(exc.status_code, exc.detail)


async def invalid_input(request, exc):
    issue = exc.errors()[0]
    messages = {
        "missing": "Заполните поле",
        "string_too_short": "Заполните поле",
        "value_error": "Заполните поле",
        "literal_error": "Выберите допустимое значение",
        "extra_forbidden": "Недопустимое поле",
    }
    field = ""
    for part in issue["loc"][1:]:
        field += f"[{part}]" if isinstance(part, int) else ("." if field else "") + part
    message = messages.get(issue["type"], "Проверьте значение")
    if field == "date":
        message = "Укажите корректную дату"
    elif field == "planned_time":
        message = "Введите время в формате ЧЧ:ММ"
    elif issue["type"] == "string_pattern_mismatch" and "\x00" in issue["input"]:
        message = "Удалите нулевой символ из поля"
    elif field == "role" and issue["type"] == "literal_error":
        message = "Выберите роль"
    elif field.endswith(".quantity"):
        message = "Количество должно быть больше нуля"
    elif field == "items":
        message = "Добавьте хотя бы один корм"
    return error(422, message, field or None)


async def database_error(request, exc):
    return error(500, "Ошибка работы с базой данных")
