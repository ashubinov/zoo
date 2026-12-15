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

test("A01–A03. Ошибки входа, меню смотрителя и выход", async () => {
  request.mockRejectedValueOnce({ status: 401 })
    .mockRejectedValueOnce({ status: 401, message: "Неверный логин или пароль" })
    .mockResolvedValueOnce({ role: "keeper" });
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
  expect(screen.queryByText("Сотрудники")).toBeNull();
  click("Выход");
  await screen.findByText("Войти");
  expect(request).toHaveBeenLastCalledWith("/auth/logout", "POST");
});

test("A04–A05. Создание, конфликт логина и правка без пароля", async () => {
  request.mockResolvedValueOnce(admin).mockResolvedValueOnce([])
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
  request.mockResolvedValueOnce(admin).mockResolvedValueOnce([admin, keeper])
    .mockResolvedValueOnce({ ...keeper, is_active: false });
  vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
  render(<App />);
  await screen.findByText("Сотрудники");
  click("Сотрудники");
  await screen.findByText("Иван");
  expect(screen.getAllByText("Редактировать")).toHaveLength(1);
  click("Деактивировать");
  expect(request).toHaveBeenCalledTimes(2);
  click("Деактивировать");
  await screen.findByText("Деактивирована");
  expect(request).toHaveBeenLastCalledWith("/employees/2/deactivate", "POST", undefined);
  expect(screen.queryByText("Редактировать")).toBeNull();
  expect(screen.queryByText("Деактивировать")).toBeNull();
});
