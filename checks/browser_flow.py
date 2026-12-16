"""F04. Isolated browser smoke test against compose.test.yml."""
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


def exercise(browser, name):
    key = uuid4().hex[:6]
    login = "keeper-" + key
    employee = "Иванов " + key
    animal = "Боня " + key
    option = f"Слон {animal} · В-2"
    hay, veg = "Сено " + key, "Овощи " + key
    page = browser.new_page(locale="ru-RU", viewport={"width": 1280, "height": 800})
    page.set_default_timeout(10000)
    failures = []
    page.on("pageerror", lambda error: failures.append(str(error)))
    assert page.request.get("http://app:8000/api/health").json() == {"database": "zoo_test"}
    page.goto("http://app:8000/")

    def click(title, root=page):
        root.get_by_role("button", name=title, exact=True).click()

    def field(label, root=page):
        return root.get_by_label(label, exact=True)

    def shown(text):
        expect(page.get_by_text(text, exact=True)).to_be_visible()

    def capture(screen):
        assert page.locator("body").evaluate("(el) => el.scrollWidth <= window.innerWidth")
        page.screenshot(path=f"/shots/{name}-{screen}.png", full_page=True)

    def enter(user, password):
        field("Логин").fill(user)
        field("Пароль").fill(password)
        click("Войти")
        expect(page.get_by_role("navigation")).to_be_visible()

    def add_feed(title):
        click("Добавить корм")
        field("Название").fill(title)
        field("Единица измерения").fill("кг")
        click("Сохранить")
        shown(title)

    click("Войти")
    for label in ["Логин", "Пароль"]:
        expect(field(label)).to_have_attribute("aria-invalid", "true")
        expect(field(label)).to_have_accessible_description("Заполните поле")
    expect(page.get_by_text("Заполните поле", exact=True)).to_have_count(2)
    capture(1)
    enter("tester", "zoo-demo-123")
    click("Сотрудники")
    click("Добавить сотрудника")
    field("ФИО").fill(employee)
    field("Логин").fill(login)
    field("Пароль").fill("test-keeper")
    field("Роль").select_option(label="Смотритель")
    click("Сохранить")
    shown(employee)
    capture(2)

    click("Животные")
    click("Добавить животное")
    field("Вид").fill("Слон")
    field("Кличка").fill(animal)
    click("Сохранить")
    shown("Заполните поле")
    field("Вольер").fill("В-2")
    click("Сохранить")
    shown(animal)
    capture(3)
    click("Корма")
    add_feed(hay)
    add_feed(veg)
    capture(4)

    click("Рацион")
    field("Животное").select_option(label=option)
    field("Корм").select_option(label=hay)
    field("Количество").fill("10")
    click("Добавить корм")
    field("Корм").nth(1).select_option(label=veg)
    field("Количество").nth(1).fill("0")
    click("Сохранить рацион")
    shown("Количество должно быть больше нуля")
    field("Количество").nth(1).fill("1,25")
    click("Сохранить рацион")
    shown("Рацион сохранён")
    capture(5)

    click("График кормления")
    field("Дата").fill("2026-12-02")
    click("Создать новое задание")
    form = page.get_by_role("form", name="Задание")
    field("Животное", form).select_option(label=option)
    expect(field("Вольер", form)).to_have_value("В-2")
    field("Рацион", form).select_option(index=1)
    field("Смотритель", form).select_option(label=employee)
    field("Время", form).fill("11:00")
    capture(6)
    click("Сохранить задание")
    shown("Задание сохранено")
    field("Животное").select_option(label=option)
    field("Смотритель").select_option(label=employee)
    field("Статус").select_option(label="Просрочено")
    field("Сортировка").select_option(label="По смотрителю")
    with page.expect_response(lambda r: "/api/tasks?" in r.url and "sort=keeper" in r.url):
        click("Применить")
    expect(page.locator("tbody tr")).to_have_count(1)
    shown("Слон " + animal)
    click("Выход")

    enter(login, "test-keeper")
    expect(page.get_by_role("button", name="Сотрудники")).to_have_count(0)
    field("Дата").fill("2026-12-01")
    shown("На эту дату заданий нет")
    field("Дата").fill("2026-12-02")
    shown("Просрочено")
    with page.expect_response(lambda r: "/api/my/tasks?date=2026-12-02" in r.url):
        click("Обновить")
    expect(page.locator("tbody tr")).to_have_count(1)
    shown("Слон " + animal)
    page.locator("summary").click()
    shown(veg + " 1,25 кг")
    page.get_by_role("textbox", name="Комментарий", exact=False).fill("Без замечаний")
    click("Выполнено")
    shown("Без замечаний")
    expect(page.get_by_role("button", name="Выполнено")).to_be_disabled()
    capture(7)
    click("Выход")
    enter(login, "test-keeper")
    field("Дата").fill("2026-12-02")
    shown("Без замечаний")
    expect(page.get_by_role("button", name="Выполнено")).to_be_disabled()
    click("История")
    field("Животное").select_option(label=option)
    shown("Без замечаний")
    shown(employee)
    shown(hay + " 10 кг")
    capture(8)
    click("Выход")
    enter("tester", "zoo-demo-123")
    field("Дата").fill("2026-12-02")
    field("Животное").select_option(label=option)
    field("Статус").select_option(label="Выполнено")
    click("Применить")
    shown("Слон " + animal)
    expect(page.locator("tbody tr")).to_have_count(1)
    expect(page.get_by_role("button", name="Редактировать")).to_have_count(0)
    click("Выход")
    page.reload()
    expect(page.get_by_role("heading", name="Вход")).to_be_visible()
    assert not failures, failures
    print(name, browser.version, "OK: UserFlow 1–6, история, выход")
    page.close()


if __name__ == "__main__":
    Path("/shots").mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        for engine in [playwright.chromium, playwright.firefox]:
            instance = engine.launch()
            try:
                exercise(instance, engine.name)
            finally:
                instance.close()
