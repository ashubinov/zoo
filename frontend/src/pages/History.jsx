import React, { useEffect, useState } from "react";
import { request } from "../api/client";
import { Composition, zone } from "../components/Feeding";

const stamp = new Intl.DateTimeFormat("ru-RU", {
  timeZone: zone, dateStyle: "short", timeStyle: "medium",
});

export default function History() {
  const [animals, setAnimals] = useState([]);
  const [animal, setAnimal] = useState("");
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let current = true;
    setLoading(true);
    setError("");
    const path = animal ? "/animals/" + animal + "/history" : "/animals";
    request(path).then(list => {
      if (!current) return;
      if (animal) setRows(list);
      else setAnimals(list);
    }).catch(error => {
      if (!current) return;
      if (error.status === 404) setError("Животное не найдено. Выберите другое животное.");
      else if (error.status === 403) setError("Недостаточно прав");
      else setError(animal ? "Не удалось загрузить историю" : "Не удалось загрузить животных");
    }).finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [animal]);

  return <section className="schedule history">
    <h1>История кормлений</h1>
    <div className="history-animal">
      <label htmlFor="history-animal">Животное</label>
      <select id="history-animal" value={animal} disabled={!animals.length}
        aria-invalid={!!error} onChange={event => { setAnimal(event.target.value); setRows([]); }}>
        <option value="">Выберите животное</option>
        {animals.map(a => <option key={a.id} value={a.id}>{a.species} {a.name} · {a.enclosure}</option>)}
      </select>
      {error && <small role="alert">{error}</small>}
    </div>
    {loading && <p role="status">Загрузка…</p>}
    {!loading && !error && !animals.length && <p>В справочнике пока нет животных.</p>}
    {animal && !loading && !error && <div className="scroll card">
      <table>
        <thead><tr>
          <th>Дата и время выполнения</th><th>Рацион</th><th>Смотритель</th><th>Комментарий</th>
        </tr></thead>
        <tbody>
          {rows.length ? rows.map(row => <tr key={row.task_id}>
            <td><time dateTime={row.completed_at}>{stamp.format(new Date(row.completed_at))}</time></td>
            <td><Composition row={row} expanded /></td>
            <td>{row.full_name}</td>
            <td className="comment">{row.comment || "—"}</td>
          </tr>) : <tr><td colSpan="4" className="empty">История пуста</td></tr>}
        </tbody>
      </table>
    </div>}
  </section>;
}
