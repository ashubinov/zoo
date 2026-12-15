import React from "react";
import { afterEach, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import Ration from "./Ration";
import { request } from "../api/client";

vi.mock("../api/client", () => ({ request: vi.fn() }));
afterEach(() => {
  cleanup();
  request.mockReset();
});

const animals = [{ id: 2, species: "Слон", name: "Боня", enclosure: "В-2" }];
const feeds = [{ id: 3, name: "Сено", unit: "кг" }, { id: 4, name: "Молоко", unit: "л" }];
const items = [{ feed_id: 3, quantity: 10 }, { feed_id: 4, quantity: 1.5 }];
const ration = { id: 7, animal_id: 2, items };
const change = (label, value, i = 0) => fireEvent.change(screen.getAllByLabelText(label)[i], { target: { value } });
const click = name => fireEvent.click(screen.getByRole("button", { name }));

async function selectAnimal(list) {
  request.mockResolvedValueOnce(animals).mockResolvedValueOnce(feeds).mockResolvedValueOnce(list);
  render(<Ration />);
  await screen.findByText("Слон Боня · В-2");
  change("Животное", "2");
  await waitFor(() => expect(screen.getByLabelText("Животное").disabled).toBe(false));
  expect(request).toHaveBeenLastCalledWith("/rations?animal_id=2");
}

test("C01. Состав из двух кормов, единицы и выбор сохранённого рациона", async () => {
  await selectAnimal([]);
  expect(screen.queryByText("Время")).toBeNull();
  change("Корм", "3");
  change("Количество", "10");
  click("Добавить корм");
  change("Корм", "4", 1);
  change("Количество", "1,5", 1);
  expect(screen.getByText("кг")).toBeTruthy();
  expect(screen.getByText("л")).toBeTruthy();
  request.mockResolvedValueOnce(ration);
  click("Сохранить рацион");
  await screen.findByText("Рацион сохранён");
  expect(request).toHaveBeenLastCalledWith("/rations", "POST", { animal_id: 2, items });
  change("Рацион животного", "");
  expect(screen.getAllByLabelText("Корм")).toHaveLength(1);
  change("Рацион животного", "7");
  expect(screen.getAllByLabelText("Количество")[1].value).toBe("1.5");
  click("Убрать строку 2");
  expect(screen.queryByText("л")).toBeNull();
});

test("C02. Строка без корма или с неверным количеством не отправляется", async () => {
  await selectAnimal([]);
  click("Сохранить рацион");
  expect(screen.getByLabelText("Корм").getAttribute("aria-invalid")).toBe("true");
  change("Корм", "3");
  for (const value of ["", "0", "-2", "текст"]) {
    change("Количество", value);
    click("Сохранить рацион");
    expect(screen.getByText("Количество должно быть больше нуля")).toBeTruthy();
  }
  expect(request).toHaveBeenCalledTimes(3);
});

test("C03. Ошибка второй строки и сбой записи сохраняют введённые значения", async () => {
  await selectAnimal([ration]);
  change("Количество", "12");
  request.mockRejectedValueOnce({ field: "items[1].feed_id", message: "Корм не найден" })
    .mockRejectedValueOnce({ status: 500 })
    .mockResolvedValueOnce({ ...ration, items: [{ feed_id: 3, quantity: 12 }, items[1]] });
  click("Сохранить рацион");
  await screen.findByText("Корм не найден");
  expect(screen.getAllByLabelText("Корм")[1].getAttribute("aria-invalid")).toBe("true");
  click("Сохранить рацион");
  await screen.findByText("Не удалось сохранить рацион");
  expect(screen.getAllByLabelText("Количество")[0].value).toBe("12");
  click("Сохранить рацион");
  await screen.findByText("Рацион сохранён");
  expect(request).toHaveBeenLastCalledWith("/rations/7", "PUT",
    { animal_id: 2, items: [{ feed_id: 3, quantity: 12 }, items[1]] });
});
