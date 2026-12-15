import React from "react";
import { afterEach, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { request } from "../api/client";
import MyTasks from "./MyTasks";
import History from "./History";
import App from "../App";

vi.mock("../api/client", () => ({ request: vi.fn() }));
afterEach(() => {
  cleanup();
  request.mockReset();
});

const row = {
  id: 8, planned_time: "11:00", animal_name: "Боня", species: "Слон", enclosure: "В-2",
  status: "overdue", ration_id: 7, composition: [{ name: "Сено", quantity: 10.5, unit: "кг" }],
};
const late = { ...row, id: 9, planned_time: "15:00", status: "pending" };
const done = { ...row, status: "completed", comment: "Без замечаний" };
const animals = [
  { id: 2, species: "Слон", name: "Боня", enclosure: "В-2" },
  { id: 3, species: "Лев", name: "Симба", enclosure: "В-1" },
];
const fact = {
  task_id: 8, completed_at: "2026-12-02T07:01:02Z", full_name: "Иванов",
  ration_id: 7, composition: row.composition, comment: done.comment,
};
const change = (field, value) => fireEvent.change(field, { target: { value } });
const action = (scope = screen) => scope.getByRole("button", { name: "Выполнено" });

test("E01. Выбор даты, пустой день, очистка и устаревший ответ", async () => {
  let finish;
  request.mockResolvedValueOnce([row]).mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }))
    .mockResolvedValueOnce([]);
  render(<MyTasks />);
  await screen.findByText("Слон Боня");
  expect(request.mock.calls[0][0]).toMatch(/^\/my\/tasks\?date=\d{4}-\d{2}-\d{2}$/);
  const date = screen.getByLabelText("Дата");
  change(date, "2024-01-02");
  change(date, "2024-01-03");
  await screen.findByText("На эту дату заданий нет");
  expect(request).toHaveBeenLastCalledWith("/my/tasks?date=2024-01-03");
  finish([late]);
  await waitFor(() => expect(screen.queryByText("15:00")).toBeNull());
  change(date, "");
  expect(screen.getByText("Укажите корректную дату")).toBeTruthy();
  expect(screen.queryByText("На эту дату заданий нет")).toBeNull();
  expect(request).toHaveBeenCalledTimes(3);
});

test("E02. Переназначенное задание исчезает после отказа", async () => {
  request.mockResolvedValueOnce([row]).mockRejectedValueOnce({ status: 403 }).mockResolvedValueOnce([]);
  render(<MyTasks />);
  await screen.findByText("11:00");
  fireEvent.click(action());
  await screen.findByText("На эту дату заданий нет");
  expect(screen.getByText(/Назначение изменилось/)).toBeTruthy();
  expect(screen.queryByText("11:00")).toBeNull();
});

test("E03–E05. Состав, комментарий, ошибка записи, успех и блокировка повтора", async () => {
  request.mockResolvedValueOnce([row, late]).mockRejectedValueOnce({ status: 500 })
    .mockResolvedValueOnce(done).mockResolvedValueOnce({ status: "completed", comment: null });
  render(<MyTasks />);
  await screen.findByText("Просрочено");
  const early = within(screen.getByRole("row", { name: /11:00/ }));
  const future = within(screen.getByRole("row", { name: /15:00/ }));
  expect(future.getByText("Ожидает")).toBeTruthy();
  fireEvent.click(early.getByText("Рацион №7"));
  expect(early.getByText("Сено 10,5 кг")).toBeTruthy();
  const comment = early.getByRole("textbox");
  change(comment, "Без замечаний");
  fireEvent.click(action(early));
  await screen.findByText("Не удалось сохранить отметку");
  expect(comment.value).toBe("Без замечаний");
  expect(action(early).disabled).toBe(false);
  fireEvent.click(action(early));
  await screen.findByText("Без замечаний");
  expect(request).toHaveBeenLastCalledWith("/tasks/8/complete", "POST", { comment: done.comment });
  expect(action(early).disabled).toBe(true);
  expect(early.queryByRole("textbox")).toBeNull();
  fireEvent.click(action(future));
  await future.findByText("—");
  expect(request).toHaveBeenLastCalledWith("/tasks/9/complete", "POST", {});
});

test("E04. При повторе выводится первая отметка с сервера", async () => {
  request.mockResolvedValueOnce([row]).mockRejectedValueOnce({ status: 409 }).mockResolvedValueOnce([done]);
  render(<MyTasks />);
  await screen.findByText("11:00");
  fireEvent.click(action());
  await screen.findByText("Без замечаний");
  expect(screen.getByText("Кормление уже выполнено")).toBeTruthy();
  expect(action().disabled).toBe(true);
});

test.each(["keeper", "zootechnician"])("E06. Переход к истории, время Екатеринбурга и состав для %s", async role => {
  request.mockResolvedValueOnce({ id: 1, role }).mockResolvedValueOnce([]);
  if (role === "zootechnician") request.mockResolvedValueOnce([]).mockResolvedValueOnce([]);
  request.mockResolvedValueOnce(animals).mockResolvedValueOnce([fact]);
  render(<App />);
  fireEvent.click(await screen.findByText("История"));
  await screen.findByText("Слон Боня · В-2");
  change(screen.getByLabelText("Животное"), "2");
  await screen.findByText("Иванов");
  expect(request).toHaveBeenLastCalledWith("/animals/2/history");
  expect(screen.getByText(/02\.12\.2026.*12:01:02/)).toBeTruthy();
  expect(screen.getByText("Без замечаний")).toBeTruthy();
  expect(screen.getByText("Сено 10,5 кг")).toBeTruthy();
  expect(screen.queryByText("Редактировать")).toBeNull();
});

test("E06. Пустая история отличается от ошибки выбора", async () => {
  request.mockResolvedValueOnce(animals).mockResolvedValueOnce([]).mockRejectedValueOnce({ status: 404 });
  render(<History />);
  await screen.findByText("Лев Симба · В-1");
  const selector = screen.getByLabelText("Животное");
  expect(screen.queryByText("История пуста")).toBeNull();
  change(selector, "3");
  await screen.findByText("История пуста");
  change(selector, "2");
  await screen.findByText(/Животное не найдено/);
  expect(screen.queryByText("История пуста")).toBeNull();
});
