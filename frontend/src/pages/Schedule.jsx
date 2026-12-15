import React, { useEffect, useRef, useState } from "react";
import { request } from "../api/client";
import { Composition, Status, statuses, today, validDate } from "../components/Feeding";

const sorts = { datetime: "По дате и времени", animal: "По животному", keeper: "По смотрителю" };
const filtersFor = date => ({ date, animal_id: "", keeper_id: "", status: "", sort: "datetime" });
const animalOptions = animals => animals.map(a => [a.id, a.species + " " + a.name + " · " + a.enclosure]);
const keeperOptions = keepers => keepers.map(k => [k.id, k.full_name]);

function Control({ id, label, value, onChange, error, options, prompt, ...props }) {
  const attrs = {
    id, value, onChange: event => onChange(event.target.value),
    "aria-invalid": !!error, "aria-describedby": error ? id + "-error" : undefined, ...props,
  };
  return <div>
    <label htmlFor={id}>{label}</label>
    {options ? <select {...attrs}>
      {prompt && <option value="">{prompt}</option>}
      {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
    </select> : <input {...attrs} />}
    {error && <small id={id + "-error"} role="alert">{error}</small>}
  </div>;
}

function TaskEditor({ task, animals, keepers, onSaved, onCancel }) {
  const form = useRef(null);
  const active = keepers.filter(k => k.is_active);
  const [values, setValues] = useState({
    date: task.date, planned_time: task.planned_time || "", animal_id: task.animal_id || "",
    ration_id: task.ration_id || "", keeper_id: active.find(k => k.id === task.keeper_id)?.id || "",
  });
  const [rations, setRations] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState({});
  const animal = animals.find(a => a.id === Number(values.animal_id));

  useEffect(() => {
    form.current.scrollIntoView?.({ block: "nearest" });
  }, []);

  useEffect(() => {
    if (!values.animal_id) return;
    let current = true;
    setLoading(true);
    request("/rations?animal_id=" + values.animal_id)
      .then(rows => { if (current) setRations(rows); })
      .catch(() => {
        if (current) setErrors({ ration_id: "Не удалось загрузить рационы. Выберите животное ещё раз." });
      })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [values.animal_id]);

  function field(key) {
    return {
      id: "task-" + key, value: values[key], error: errors[key], disabled: saving,
      onChange(value) {
        const next = { ...values, [key]: value };
        if (key === "animal_id") {
          next.ration_id = "";
          setRations([]);
          setLoading(false);
        }
        setValues(next);
        setErrors({});
      },
    };
  }

  async function save(event) {
    event.preventDefault();
    const invalid = {};
    if (!validDate(values.date)) invalid.date = "Укажите корректную дату";
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(values.planned_time)) invalid.planned_time = "Введите время в формате ЧЧ:ММ";
    if (!animal) invalid.animal_id = "Выберите животное";
    if (!rations.some(r => r.id === Number(values.ration_id))) invalid.ration_id = "Выберите рацион";
    if (!values.keeper_id) invalid.keeper_id = "Выберите смотрителя";
    setErrors(invalid);
    if (Object.keys(invalid).length) return;
    setSaving(true);
    try {
      const data = { ...values, animal_id: animal.id, ration_id: Number(values.ration_id), keeper_id: Number(values.keeper_id) };
      const saved = task.id ? await request("/tasks/" + task.id, "PUT", data) : await request("/tasks", "POST", data);
      onSaved(saved.date);
    } catch (error) {
      setErrors(error.field ? { [error.field]: error.message }
        : { form: error.status === 409 ? "Кормление уже выполнено" : "Не удалось сохранить задание" });
      setSaving(false);
    }
  }

  return <form ref={form} className="card editor task-editor" aria-label="Задание" onSubmit={save} noValidate>
    <h2>{task.id ? "Редактирование задания" : "Новое задание"}</h2>
    {!animals.length && <p>Добавьте животное в разделе «Животные» и составьте для него рацион.</p>}
    {!active.length && <p>Добавьте действующего смотрителя в разделе «Сотрудники».</p>}
    {animal && !loading && !rations.length && !errors.ration_id &&
      <p>Сначала составьте рацион для этого животного в разделе «Рацион».</p>}
    <div className="task-fields">
      <Control label="Дата" type="date" {...field("date")} />
      <Control label="Время" placeholder="ЧЧ:ММ" {...field("planned_time")} />
      <Control label="Животное" options={animalOptions(animals)} prompt="Выберите животное" {...field("animal_id")} />
      <div>
        <label htmlFor="enclosure">Вольер</label>
        <input id="enclosure" readOnly value={animal?.enclosure || ""} />
      </div>
      <Control label="Рацион" options={rations.map(r => [r.id, "Рацион №" + r.id])}
        prompt={loading ? "Загрузка…" : animal && !rations.length ? "Нет рационов" : "Выберите рацион"}
        {...field("ration_id")} disabled={saving || loading || !animal} />
      <Control label="Смотритель" options={keeperOptions(active)} prompt="Выберите смотрителя" {...field("keeper_id")} />
    </div>
    {errors.form && <small role="alert">{errors.form}</small>}
    <div className="actions">
      <button disabled={saving || loading}>Сохранить задание</button>
      <button type="button" className="secondary" disabled={saving} onClick={onCancel}>Отмена</button>
    </div>
  </form>;
}

export default function Schedule() {
  const [animals, setAnimals] = useState([]);
  const [keepers, setKeepers] = useState([]);
  const [filters, setFilters] = useState(() => filtersFor(today()));
  const [applied, setApplied] = useState(filters);
  const [tasks, setTasks] = useState([]);
  const [editor, setEditor] = useState(null);
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let current = true;
    const params = new URLSearchParams(Object.entries(applied).filter(([, value]) => value));
    Promise.all([request("/animals"), request("/employees"), request("/tasks?" + params)])
      .then(([animals, employees, rows]) => {
        if (!current) return;
        setAnimals(animals);
        setKeepers(employees.filter(e => e.role === "keeper"));
        setTasks(rows);
      })
      .catch(error => {
        if (current) setErrors(error.field ? { [error.field]: error.message } : { form: "Не удалось загрузить график" });
      })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [applied]);

  function filter(key) {
    return {
      id: "filter-" + key, value: filters[key], error: errors[key], disabled: loading || !!editor,
      onChange: value => setFilters({ ...filters, [key]: value }),
    };
  }

  function load(next, message = "") {
    setNotice(message);
    if (!validDate(next.date)) {
      setErrors({ date: "Укажите корректную дату" });
      return;
    }
    setErrors({});
    setEditor(null);
    setLoading(true);
    setFilters(next);
    setApplied({ ...next });
  }

  function open(task) {
    setNotice("");
    setEditor(task);
  }

  return <section className="schedule">
    <h1>График кормления</h1>
    <form onSubmit={event => { event.preventDefault(); load(filters); }} noValidate>
      <div className="task-filters">
        <Control label="Дата" type="date" {...filter("date")} />
        <Control label="Животное" prompt="Все животные" options={animalOptions(animals)} {...filter("animal_id")} />
        <Control label="Смотритель" prompt="Все смотрители" options={keeperOptions(keepers)} {...filter("keeper_id")} />
        <Control label="Статус" prompt="Все статусы" options={Object.entries(statuses)} {...filter("status")} />
      </div>
      <div className="task-tools">
        <Control label="Сортировка" options={Object.entries(sorts)} {...filter("sort")} />
        <button className="secondary" disabled={loading || !!editor}>Применить</button>
        <button type="button" disabled={loading || !!editor || !!errors.form}
          onClick={() => open({ date: filters.date })}>Создать новое задание</button>
      </div>
    </form>
    {errors.form && <small role="alert">{errors.form}</small>}
    {notice && <p className="notice" role="status">{notice}</p>}
    <div className="scroll card">
      <table>
        <thead><tr>
          {["Время", "Животное", "Вольер", "Рацион", "Смотритель", "Статус", "Действие"].map(t => <th key={t}>{t}</th>)}
        </tr></thead>
        <tbody>
          {loading ? <tr><td colSpan="7" className="empty">Загрузка…</td></tr>
            : !Object.keys(errors).length && (tasks.length ? tasks.map(row => <tr key={row.id}>
              <td>{row.planned_time}</td>
              <td>{row.species} {row.animal_name}</td>
              <td>{row.enclosure}</td>
              <td><Composition row={row} /></td>
              <td>{row.keeper_name}</td>
              <td><Status value={row.status} /></td>
              <td>{row.status !== "completed" &&
                <button className="link" disabled={!!editor} onClick={() => open(row)}>Редактировать</button>}</td>
            </tr>) : <tr><td colSpan="7" className="empty">Заданий нет</td></tr>)}
        </tbody>
      </table>
    </div>
    {editor && <TaskEditor task={editor} animals={animals} keepers={keepers}
      onCancel={() => setEditor(null)} onSaved={date => load(filtersFor(date), "Задание сохранено")} />}
  </section>;
}
