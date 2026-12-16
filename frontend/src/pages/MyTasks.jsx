import React, { useEffect, useState } from "react";
import { request } from "../api/client";
import { Composition, Status, today, validDate } from "../components/Feeding";

export default function MyTasks() {
  const [date, setDate] = useState(today);
  const [tasks, setTasks] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(null);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!validDate(date)) return;
    let current = true;
    setLoading(true);
    setError("");
    request("/my/tasks?date=" + date)
      .then(rows => { if (current) setTasks(rows); })
      .catch(error => {
        if (current) setError(error.status === 403 ? "Недостаточно прав" : "Не удалось загрузить задания");
      })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [date, revision]);

  async function complete(id) {
    setSaving(id);
    setNotice("");
    try {
      const comment = drafts[id]?.trim();
      const saved = await request("/tasks/" + id + "/complete", "POST", comment ? { comment } : {});
      setTasks(rows => rows.map(row => row.id === id
        ? { ...row, status: saved.status, comment: saved.comment } : row));
    } catch (error) {
      if ([403, 404, 409].includes(error.status)) {
        setNotice(error.status === 409 ? "Кормление уже выполнено" : "Назначение изменилось. Проверьте список заданий.");
        // Пока форма была открыта, задание могли переназначить или выполнить в другом окне.
        setRevision(n => n + 1);
      } else {
        setNotice("Не удалось сохранить отметку");
      }
    } finally {
      setSaving(null);
    }
  }

  const invalid = !validDate(date);
  return <section className="schedule my-tasks">
    <h1>Мои кормления</h1>
    <div className="personal-date">
      <div>
        <label htmlFor="my-date">Дата</label>
        <input id="my-date" type="date" value={date} disabled={saving !== null}
          aria-invalid={invalid} aria-describedby={invalid ? "date-error" : undefined}
          onChange={event => {
            setDate(event.target.value);
            setDrafts({});
            setTasks([]);
            setNotice("");
          }} />
      </div>
      <button className="secondary" disabled={invalid || loading || saving !== null}
        onClick={() => { setNotice(""); setRevision(n => n + 1); }}>Обновить</button>
    </div>
    {invalid && <small id="date-error" role="alert">Укажите корректную дату</small>}
    {notice && <small role="alert">{notice}</small>}
    {!invalid && error && <small role="alert">{error}</small>}
    <div className="scroll card">
      <table>
        <thead><tr>
          {["Время", "Животное", "Вольер", "Рацион", "Статус", "Комментарий", "Действие"]
            .map(title => <th key={title}>{title}</th>)}
        </tr></thead>
        <tbody>
          {!invalid && !error && (loading
            ? <tr><td className="empty" colSpan="7">Загрузка…</td></tr>
            : tasks.length ? tasks.map(row => {
              const done = row.status === "completed";
              return <tr key={row.id}>
                <td>{row.planned_time}</td>
                <td>{row.species} {row.animal_name}</td>
                <td>{row.enclosure}</td>
                <td><Composition row={row} /></td>
                <td><Status value={row.status} /></td>
                <td className="comment">{done ? row.comment || "—" :
                  <input aria-label={"Комментарий к кормлению " + row.animal_name + " в " + row.planned_time}
                    disabled={saving === row.id} value={drafts[row.id] || ""}
                    onChange={event => setDrafts({ ...drafts, [row.id]: event.target.value })} />}</td>
                <td><button disabled={done || saving !== null} onClick={() => complete(row.id)}>
                  {saving === row.id ? "Сохраняем…" : "Выполнено"}
                </button></td>
              </tr>;
            }) : <tr><td className="empty" colSpan="7">На эту дату заданий нет</td></tr>)}
        </tbody>
      </table>
    </div>
  </section>;
}
