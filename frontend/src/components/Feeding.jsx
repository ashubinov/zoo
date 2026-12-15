import React from "react";

export const zone = "Asia/Yekaterinburg";
export const today = () => new Intl.DateTimeFormat("sv-SE", { timeZone: zone }).format(new Date());
export const validDate = date => /^\d{4}-\d{2}-\d{2}$/.test(date) && !date.startsWith("0000");
export const statuses = { pending: "Ожидает", overdue: "Просрочено", completed: "Выполнено" };

export function Status({ value }) {
  return <span className={"status " + value}>{statuses[value]}</span>;
}

export function Composition({ row, expanded = false }) {
  return <details open={expanded}>
    <summary>Рацион №{row.ration_id}</summary>
    {row.composition.map((item, i) => <div key={i}>
      {item.name} {String(item.quantity).replace(".", ",")} {item.unit}
    </div>)}
  </details>;
}
