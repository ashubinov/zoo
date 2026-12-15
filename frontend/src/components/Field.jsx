import React from "react";

export const roles = { zootechnician: "Зоотехник", keeper: "Смотритель" };

export function required(data) {
  return Object.fromEntries(Object.keys(data)
    .filter(key => !data[key].trim())
    .map(key => [key, "Заполните поле"]));
}

export default function Field({ label, name, error, value, ...props }) {
  const attrs = { name, defaultValue: value, required: true,
    "aria-invalid": !!error, "aria-describedby": error ? name + "-error" : undefined };
  return <div className="field">
    <label htmlFor={name}>{label}</label>
    {name === "role"
      ? <select id={name} {...attrs}>
          <option value="">Выберите роль</option>
          {Object.entries(roles).map(([id, title]) => <option key={id} value={id}>{title}</option>)}
        </select>
      : <input id={name} {...attrs} {...props} />}
    {error && <small id={name + "-error"}>{error}</small>}
  </div>;
}
