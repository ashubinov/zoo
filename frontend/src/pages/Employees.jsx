import React, { useEffect, useState } from "react";
import Field, { required, roles } from "../components/Field";
import { request } from "../api/client";

export default function Employees() {
  const [rows, setRows] = useState(null);
  const [edit, setEdit] = useState(null);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    request("/employees").then(setRows).catch(error =>
      setErrors({ form: error.status === 403 ? error.message : "Не удалось загрузить список" }));
  }, []);

  function open(row) {
    setErrors({});
    setEdit(row);
  }

  async function submit(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const missing = required(data);
    setErrors(missing);
    if (Object.keys(missing).length) return;
    if (edit.id) {
      await save("/employees/" + edit.id, "PUT", data);
    } else {
      await save("/employees", "POST", data);
    }
  }

  function deactivate(row) {
    if (window.confirm("Деактивировать учётную запись «" + row.login + "»? Все сеансы смотрителя завершатся.")) {
      save("/employees/" + row.id + "/deactivate", "POST");
    }
  }

  async function save(path, method, data) {
    setBusy(true);
    try {
      const result = await request(path, method, data);
      setRows(rows => [...rows.filter(row => row.id !== result.id), result]
        .sort((a, b) => a.full_name.localeCompare(b.full_name, "ru")));
      open(null);
    } catch (error) {
      setErrors({ [error.field || "form"]: error.status < 500 ? error.message : "Не удалось сохранить запись" });
    } finally {
      setBusy(false);
    }
  }

  return <>
    <div className="bar">
      <h1>Сотрудники</h1>
      <button disabled={!rows || busy} onClick={() => open({})}>Добавить сотрудника</button>
    </div>
    {rows && <div className="card scroll"><table>
      <thead><tr><th>ФИО</th><th>Логин</th><th>Роль</th><th>Учётная запись</th><th>Действия</th></tr></thead>
      <tbody>{rows.map(row => <tr key={row.id}>
        <td>{row.full_name}</td><td>{row.login}</td><td>{roles[row.role]}</td>
        <td>{row.is_active ? "Активна" : "Деактивирована"}</td>
        <td>{row.role === "keeper" && row.is_active ? <div className="actions row-actions">
          <button className="link" disabled={busy} onClick={() => open(row)}>Редактировать</button>
          <button className="link danger" disabled={busy || !!edit} onClick={() => deactivate(row)}>Деактивировать</button>
        </div> : "—"}</td>
      </tr>)}</tbody>
    </table></div>}
    {edit && <form key={edit.id || "new"} className="card editor" onSubmit={submit} noValidate>
      <h2>{edit.id ? "Редактирование сотрудника" : "Новый сотрудник"}</h2>
      <div className="fields">
        <Field label="ФИО" name="full_name" value={edit.full_name} error={errors.full_name} />
        <Field label="Логин" name="login" value={edit.login} error={errors.login} autoComplete="off" />
        <Field label="Роль" name="role" value={edit.role} error={errors.role} />
        {!edit.id && <Field label="Пароль" name="password" type="password" autoComplete="new-password" error={errors.password} />}
      </div>
      <div className="actions">
        <button disabled={busy}>Сохранить</button>
        <button type="button" className="secondary" disabled={busy} onClick={() => open(null)}>Отмена</button>
      </div>
    </form>}
    {errors.form && <small role="alert">{errors.form}</small>}
  </>;
}
