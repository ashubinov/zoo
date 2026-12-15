import React from "react";
import { afterEach, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import Schedule from "./Schedule";
import { request } from "../api/client";

vi.mock("../api/client", () => ({ request: vi.fn() }));
afterEach(() => {
  cleanup();
  request.mockReset();
});

const animals = [
  { id: 2, species: "Слон", name: "Боня", enclosure: "В-2" },
  { id: 3, species: "Манул", name: "Тимофей", enclosure: "В-3" },
];
const employees = [
  { id: 1, full_name: "Иванов", role: "keeper", is_active: true },
  { id: 4, full_name: "Петрова", role: "keeper", is_active: true },
  { id: 5, full_name: "Орлов", role: "keeper", is_active: false },
  { id: 6, full_name: "Зоотехник", role: "zootechnician", is_active: true },
];
const data = { date: "2026-12-02", planned_time: "11:00", animal_id: 2, ration_id: 7, keeper_id: 1 };
const task = { ...data, id: 9, animal_name: "Боня", species: "Слон", enclosure: "В-2",
  composition: [{ name: "Сено", quantity: 10, unit: "кг" }], keeper_name: "Иванов", status: "overdue" };
const editor = () => within(screen.getByRole("form", { name: "Задание" }));
const change = (label, value, scope = screen) => fireEvent.change(scope.getByLabelText(label), { target: { value } });
const click = name => fireEvent.click(screen.getByRole("button", { name }));
const save = () => click("Сохранить задание");

async function start(rows = []) {
  request.mockImplementation(async path => {
    if (path === "/animals") return animals;
    if (path === "/employees") return employees;
    if (path === "/rations?animal_id=2") return [{ id: 7 }];
    if (path === "/rations?animal_id=3") return [{ id: 8 }];
    if (path.startsWith("/tasks?")) return rows;
    throw new Error(path);
  });
  render(<Schedule />);
  await screen.findByText("Все животные");
  await waitFor(() => expect(screen.getByLabelText("Дата").disabled).toBe(false));
}

test("D01. Дата из фильтра, создание, смена смотрителя и открытие дня задания", async () => {
  const rows = [];
  await start(rows);
  change("Дата", data.date);
  click("Создать новое задание");
  expect(editor().getByLabelText("Дата").value).toBe(data.date);
  change("Время", "11:00", editor());
  change("Животное", "2", editor());
  await editor().findByText("Рацион №7");
  change("Рацион", "7", editor());
  change("Смотритель", "1", editor());
  rows.push(task);
  request.mockResolvedValueOnce(task);
  save();
  await screen.findByText("11:00");
  expect(request).toHaveBeenCalledWith("/tasks", "POST", data);
  expect(screen.getByText("Сено 10 кг")).toBeTruthy();
  click("Редактировать");
  await editor().findByText("Рацион №7");
  expect(editor().getByLabelText("Время").value).toBe("11:00");
  expect(editor().getByLabelText("Рацион").value).toBe("7");
  change("Смотритель", "4", editor());
  change("Дата", "2026-12-03", editor());
  const changed = { ...data, date: "2026-12-03", keeper_id: 4 };
  request.mockResolvedValueOnce(changed);
  save();
  await waitFor(() => expect(request).toHaveBeenLastCalledWith("/tasks?date=2026-12-03&sort=datetime"));
  expect(request).toHaveBeenCalledWith("/tasks/9", "PUT", changed);
});

test("D02–D03. Обязательные поля, ручное время, доступные смотрители и смена животного", async () => {
  await start();
  click("Создать новое задание");
  change("Дата", "", editor());
  save();
  for (const label of ["Дата", "Время", "Животное", "Рацион", "Смотритель"]) {
    expect(editor().getByLabelText(label).getAttribute("aria-invalid")).toBe("true");
  }
  expect(editor().queryByText("Орлов")).toBeNull();
  expect(editor().queryByText("Зоотехник")).toBeNull();
  change("Дата", data.date, editor());
  change("Животное", "2", editor());
  await editor().findByText("Рацион №7");
  change("Рацион", "7", editor());
  expect(editor().getByLabelText("Вольер").readOnly).toBe(true);
  expect(editor().getByLabelText("Вольер").value).toBe("В-2");
  change("Животное", "3", editor());
  await editor().findByText("Рацион №8");
  expect(editor().getByLabelText("Вольер").value).toBe("В-3");
  expect(editor().getByLabelText("Рацион").value).toBe("");
  expect(editor().queryByText("Рацион №7")).toBeNull();
  change("Рацион", "8", editor());
  change("Смотритель", "4", editor());
  change("Время", "24:00", editor());
  save();
  expect(editor().getByText("Введите время в формате ЧЧ:ММ")).toBeTruthy();
  expect(request).toHaveBeenCalledTimes(5);
  change("Время", "23:30", editor());
  request.mockRejectedValueOnce({ field: "keeper_id", message: "Выберите активного смотрителя" })
    .mockRejectedValueOnce({ status: 500 });
  save();
  await editor().findByText("Выберите активного смотрителя");
  save();
  await editor().findByText("Не удалось сохранить задание");
  expect(editor().getByLabelText("Время").value).toBe("23:30");
  click("Отмена");
  expect(screen.queryByLabelText("Время")).toBeNull();
});

test("D02. Правка без каждого из обязательных полей не отправляется", async () => {
  await start([task]);
  for (const label of ["Дата", "Время", "Животное", "Рацион", "Смотритель"]) {
    click("Редактировать");
    await editor().findByText("Рацион №7");
    change(label, "", editor());
    save();
    expect(editor().getByLabelText(label).getAttribute("aria-invalid")).toBe("true");
    click("Отмена");
  }
  expect(request.mock.calls.some(([, method]) => method === "PUT")).toBe(false);
});

test("E07. В общем графике выполненное задание доступно только для просмотра", async () => {
  await start([{ ...task, status: "completed" }]);
  expect(screen.getByRole("cell", { name: "Выполнено" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Редактировать" })).toBeNull();
});

test("D04–D05. Фильтры и сортировка, пустая таблица, ошибки параметров", async () => {
  await start();
  change("Дата", "");
  click("Применить");
  expect(screen.getByText("Укажите корректную дату")).toBeTruthy();
  change("Дата", data.date);
  change("Животное", "2");
  change("Смотритель", "1");
  change("Статус", "overdue");
  change("Сортировка", "keeper");
  click("Применить");
  await screen.findByText("Заданий нет");
  expect(screen.getAllByRole("columnheader")).toHaveLength(7);
  expect(request).toHaveBeenLastCalledWith("/tasks?date=2026-12-02&animal_id=2&keeper_id=1&status=overdue&sort=keeper");
  request.mockResolvedValueOnce(animals).mockResolvedValueOnce(employees)
    .mockRejectedValueOnce({ field: "sort", message: "Неверная сортировка" });
  click("Применить");
  await screen.findByText("Неверная сортировка");
  expect(screen.queryByText("Заданий нет")).toBeNull();
});
