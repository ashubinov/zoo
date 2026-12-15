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
        "literal_error": "Выберите роль",
        "extra_forbidden": "Недопустимое поле",
    }
    return error(422, messages.get(issue["type"], "Проверьте значение"), issue["loc"][-1])


async def database_error(request, exc):
    return error(500, "Ошибка работы с базой данных")
