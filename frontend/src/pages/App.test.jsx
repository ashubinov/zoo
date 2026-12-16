import React from "react";
import { afterEach, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import App from "../App";
import { request } from "../api/client";

vi.mock("../api/client", () => ({ request: vi.fn() }));
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  request.mockReset();
});

const change = (label, value) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const click = text => fireEvent.click(screen.getByText(text));
const admin = { id: 1, full_name: "Анна", role: "zootechnician", login: "anna", is_active: true };
const keeper = { id: 2, full_name: "Иван", login: "ivan", role: "keeper", is_active: true };

function openAdminHome() {
  request.mockResolvedValueOnce(admin)
    .mockResolvedValueOnce([]) // Животные
    .mockResolvedValueOnce([]) // Сотрудники
    .mockResolvedValueOnce([]); // График
}

test("A01–A03. Ошибки входа, меню смотрителя и выход", async () => {
  request.mockRejectedValueOnce({ status: 401 })
    .mockRejectedValueOnce({ status: 401, message: "Неверный логин или пароль" })
    .mockResolvedValueOnce(keeper)
    .mockResolvedValueOnce([]);
  render(<App />);
  await screen.findByText("Войти");
  click("Войти");
  expect(screen.getAllByText("Заполните поле")).toHaveLength(2);
  change("Логин", "ivan");
  change("Пароль", "test");
  click("Войти");
  await screen.findByText("Неверный логин или пароль");
  click("Войти");
  await screen.findByRole("heading", { name: "Мои кормления" });
  await screen.findByText("На эту дату заданий нет");
  expect(screen.getByText("История")).toBeTruthy();
  for (const name of ["Сотрудники", "Животные", "Корма", "Рацион", "График кормления"]) {
    expect(screen.queryByRole("button", { name })).toBeNull();
  }
  click("Выход");
  await screen.findByText("Войти");
  expect(request).toHaveBeenLastCalledWith("/auth/logout", "POST");
});

test("A04–A05. Создание, конфликт логина и правка без пароля", async () => {
  openAdminHome();
  request.mockResolvedValueOnce([])
    .mockRejectedValueOnce({ status: 409, message: "Логин уже занят", field: "login" })
    .mockResolvedValueOnce(keeper).mockResolvedValueOnce({ ...keeper, full_name: "Иванов" });
  render(<App />);
  await screen.findByRole("heading", { name: "График кормления" });
  click("Сотрудники");
  await screen.findByText("ФИО");
  click("Добавить сотрудника");
  click("Сохранить");
  expect(screen.getAllByText("Заполните поле")).toHaveLength(4);
  change("ФИО", "Иван");
  change("Логин", "anna");
  change("Роль", "keeper");
  change("Пароль", "test");
  click("Сохранить");
  await screen.findByText("Логин уже занят");
  expect(screen.getByLabelText("ФИО").value).toBe("Иван");
  change("Логин", "ivan");
  click("Сохранить");
  await screen.findByText("Редактировать");
  click("Редактировать");
  expect(screen.queryByLabelText("Пароль")).toBeNull();
  change("ФИО", "Иванов");
  click("Сохранить");
  await screen.findByText("Иванов");
  expect(request).toHaveBeenLastCalledWith("/employees/2", "PUT",
    { full_name: "Иванов", login: "ivan", role: "keeper" });
});

test("A06–A07. Только активному смотрителю доступны действия в списке", async () => {
  openAdminHome();
  request.mockResolvedValueOnce([admin, keeper])
    .mockResolvedValueOnce({ ...keeper, is_active: false });
  vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
  render(<App />);
  await screen.findByText("Сотрудники");
  click("Сотрудники");
  await screen.findByText("Иван");
  expect(screen.getAllByText("Редактировать")).toHaveLength(1);
  click("Деактивировать");
  expect(request).toHaveBeenCalledTimes(5);
  click("Деактивировать");
  await screen.findByText("Деактивирована");
  expect(request).toHaveBeenLastCalledWith("/employees/2/deactivate", "POST", undefined);
  expect(screen.queryByText("Редактировать")).toBeNull();
  expect(screen.queryByText("Деактивировать")).toBeNull();
});

test("B01. Карточка животного, проверка полей, сбой и повторная правка", async () => {
  const animal = { id: 5, name: "Боня", species: "Слон", enclosure: "В-2" };
  openAdminHome();
  request.mockResolvedValueOnce([])
    .mockResolvedValueOnce(animal).mockRejectedValueOnce({ status: 500 })
    .mockResolvedValueOnce({ ...animal, enclosure: "В-3" });
  render(<App />);
  await screen.findByText("Животные");
  click("Животные");
  await screen.findByText("Животных пока нет");
  click("Добавить животное");
  for (const [label, value] of [["Вид", "Слон"], ["Кличка", "Боня"], ["Вольер", "В-2"]]) {
    click("Сохранить");
    expect(screen.getByLabelText(label).getAttribute("aria-invalid")).toBe("true");
    change(label, value);
  }
  click("Сохранить");
  await screen.findByText("Боня");
  click("Редактировать");
  expect(screen.getByLabelText("Вольер").value).toBe("В-2");
  change("Вольер", "В-3");
  click("Сохранить");
  await screen.findByText("Не удалось сохранить запись");
  expect(screen.getByLabelText("Вольер").value).toBe("В-3");
  expect(screen.getByText("В-2")).toBeTruthy();
  click("Сохранить");
  await screen.findByText("В-3");
  expect(request).toHaveBeenLastCalledWith("/animals/5", "PUT",
    { species: "Слон", name: "Боня", enclosure: "В-3" });
  expect(screen.queryByText("В-2")).toBeNull();
});

test("B01. Нулевой символ в кличке отклоняется до отправки", async () => {
  openAdminHome();
  request.mockResolvedValueOnce([]);
  render(<App />);
  await screen.findByText("Животные");
  click("Животные");
  await screen.findByText("Животных пока нет");
  click("Добавить животное");
  change("Вид", "Слон");
  change("Кличка", "Бо\0ня");
  change("Вольер", "В-2");
  click("Сохранить");
  expect(screen.getByText("Удалите нулевой символ из поля")).toBeTruthy();
  expect(screen.getByLabelText("Кличка").getAttribute("aria-invalid")).toBe("true");
  expect(request).toHaveBeenLastCalledWith("/animals");
});

test("B02. Корм с обязательной единицей, без редактирования", async () => {
  const feed = { name: "Сено", unit: "кг" };
  openAdminHome();
  request.mockResolvedValueOnce([])
    .mockResolvedValueOnce({ ...feed, id: 1 });
  render(<App />);
  await screen.findByText("Корма");
  click("Корма");
  await screen.findByText("Кормов пока нет");
  click("Добавить корм");
  change("Название", "  ");
  click("Сохранить");
  expect(screen.getAllByText("Заполните поле")).toHaveLength(2);
  change("Название", "Сено");
  click("Сохранить");
  expect(screen.getAllByText("Заполните поле")).toHaveLength(1);
  change("Единица измерения", "кг");
  click("Сохранить");
  await screen.findByText("Сено");
  expect(request).toHaveBeenLastCalledWith("/feeds", "POST", feed);
  expect(screen.getByText("кг")).toBeTruthy();
  expect(screen.queryByText("Редактировать")).toBeNull();
});
