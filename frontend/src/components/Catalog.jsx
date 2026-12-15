import React, { useEffect, useState } from "react";
import { request } from "../api/client";
import Field, { required } from "./Field";

export default function Catalog({ title, path, add, fields, empty, editable = false }) {
  const [rows, setRows] = useState(null);
  const [edit, setEdit] = useState(null);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const columns = Object.entries(fields);

  useEffect(() => {
    request(path).then(setRows).catch(() => setErrors({ form: "Не удалось загрузить список" }));
  }, [path]);

  function open(row) {
    setEdit(row);
    setErrors({});
  }

  async function submit(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const missing = required(data);
    setErrors(missing);
    if (Object.keys(missing).length) return;
    setBusy(true);
    try {
      const saved = edit.id
        ? await request(path + "/" + edit.id, "PUT", data)
        : await request(path, "POST", data);
      setRows(edit.id ? rows.map(row => row.id === saved.id ? saved : row) : [...rows, saved]);
      open(null);
    } catch (error) {
      if (error.status === 404) {
        setRows(rows.filter(row => row.id !== edit.id));
        setEdit(null);
      }
      setErrors({ [error.field || "form"]: error.status < 500 ? error.message : "Не удалось сохранить запись" });
    } finally {
      setBusy(false);
    }
  }

  return <>
    <div className="bar">
      <h1>{title}</h1>
      <button disabled={!rows || busy} onClick={() => open({})}>{add}</button>
    </div>
    {rows && <div className="card scroll">
      <table className={editable ? "catalog editable" : "catalog"}>
        <thead><tr>
          {columns.map(([key, label]) => <th key={key}>{label}</th>)}
          {editable && <th>Действие</th>}
        </tr></thead>
        <tbody>
          {!rows.length && <tr><td className="empty" colSpan={columns.length + Number(editable)}>{empty}</td></tr>}
          {rows.map(row => <tr key={row.id}>
            {columns.map(([key]) => <td key={key}>{row[key]}</td>)}
            {editable && <td><button className="link" disabled={busy}
              onClick={() => open(row)}>Редактировать</button></td>}
          </tr>)}
        </tbody>
      </table>
    </div>}
    {edit && <form key={edit.id || "new"} className="card editor" onSubmit={submit} noValidate>
      <h2>{edit.id ? "Редактирование карточки" : add}</h2>
      <div className="fields">
        {columns.map(([key, label]) => <Field key={key} name={key} label={label}
          value={edit[key]} error={errors[key]} />)}
      </div>
      <div className="actions">
        <button disabled={busy}>Сохранить</button>
        <button disabled={busy} className="secondary" type="button" onClick={() => open(null)}>Отмена</button>
      </div>
    </form>}
    {errors.form && <small role="alert">{errors.form}</small>}
  </>;
}
