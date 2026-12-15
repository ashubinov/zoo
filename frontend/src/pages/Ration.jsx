import React, { useEffect, useState } from "react";
import { request } from "../api/client";

const blank = { feed_id: "", quantity: "" };

export default function Ration() {
  const [animals, setAnimals] = useState([]);
  const [feeds, setFeeds] = useState([]);
  const [animal, setAnimal] = useState("");
  const [rations, setRations] = useState([]);
  const [current, setCurrent] = useState("");
  const [rows, setRows] = useState([blank]);
  const [errors, setErrors] = useState({});
  const [notice, setNotice] = useState("Загрузка…");
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    Promise.all([request("/animals"), request("/feeds")]).then(([animals, feeds]) => {
      setAnimals(animals);
      setFeeds(feeds);
      setNotice("");
    }).catch(() => setErrors({ form: "Не удалось загрузить справочники" }))
      .finally(() => setBusy(false));
  }, []);

  function open(ration) {
    setCurrent(ration?.id || "");
    setRows(ration?.items || [blank]);
    setErrors({});
    setNotice("");
  }

  async function selectAnimal(id) {
    setAnimal(id);
    setRations([]);
    open();
    if (!id) return;
    setBusy(true);
    try {
      const list = await request("/rations?animal_id=" + id);
      setRations(list);
      open(list[0]);
    } catch {
      setAnimal("");
      setErrors({ animal_id: "Не удалось открыть рацион. Выберите животное ещё раз." });
    } finally {
      setBusy(false);
    }
  }

  function changeRows(next) {
    setRows(next);
    setErrors({});
    setNotice("");
  }

  function update(index, field, value) {
    changeRows(rows.map((row, i) => i === index ? { ...row, [field]: value } : row));
  }

  async function save(event) {
    event.preventDefault();
    const invalid = {};
    const items = rows.map((row, i) => {
      const text = String(row.quantity).trim().replace(",", ".");
      const quantity = Number(text);
      if (!row.feed_id) invalid["items[" + i + "].feed_id"] = "Выберите корм";
      if (!/^(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(text) || !Number.isFinite(quantity) || quantity <= 0) {
        invalid["items[" + i + "].quantity"] = "Количество должно быть больше нуля";
      }
      return { feed_id: Number(row.feed_id), quantity };
    });
    if (Object.keys(invalid).length) {
      setErrors(invalid);
      return;
    }
    setBusy(true);
    try {
      const data = { animal_id: Number(animal), items };
      const saved = current
        ? await request("/rations/" + current, "PUT", data)
        : await request("/rations", "POST", data);
      setRations(current ? rations.map(r => r.id === current ? saved : r) : [...rations, saved]);
      open(saved);
      setNotice("Рацион сохранён");
    } catch (error) {
      setErrors(error.field ? { [error.field]: error.message } : { form: "Не удалось сохранить рацион" });
    } finally {
      setBusy(false);
    }
  }

  return <>
    <h1>Рацион</h1>
    <div className="ration-selectors">
      <div>
        <label htmlFor="animal">Животное</label>
        <select id="animal" value={animal} disabled={busy || !animals.length}
          onChange={event => selectAnimal(event.target.value)}>
          <option value="">Выберите животное</option>
          {animals.map(a => <option key={a.id} value={a.id}>{a.species} {a.name} · {a.enclosure}</option>)}
        </select>
        {errors.animal_id && <small role="alert">{errors.animal_id}</small>}
      </div>
      {!!rations.length && <div>
        <label htmlFor="ration">Рацион животного</label>
        <select id="ration" value={current} disabled={busy}
          onChange={event => open(rations.find(r => r.id === Number(event.target.value)))}>
          {rations.map(r => <option key={r.id} value={r.id}>Рацион №{r.id}</option>)}
          <option value="">Новый рацион</option>
        </select>
      </div>}
    </div>
    {!busy && !errors.form && !animals.length && <p>Сначала добавьте животное в разделе «Животные».</p>}
    {!busy && !errors.form && !!animals.length && !feeds.length && <p>Сначала добавьте корм в разделе «Корма».</p>}
    {animal && !!feeds.length && <form className="card editor ration" onSubmit={save} noValidate>
      <h2>Состав</h2>
      {rows.map((row, i) => {
        const feedError = errors["items[" + i + "].feed_id"];
        const quantityError = errors["items[" + i + "].quantity"];
        const feed = feeds.find(f => f.id === Number(row.feed_id));
        return <div key={i} className="ingredient">
          <div>
            <label htmlFor={"feed-" + i}>Корм</label>
            <select id={"feed-" + i} value={row.feed_id} aria-invalid={!!feedError} disabled={busy}
              onChange={event => update(i, "feed_id", event.target.value)}>
              <option value="">Выберите корм</option>
              {feeds.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
            {feedError && <small role="alert">{feedError}</small>}
          </div>
          <div>
            <label htmlFor={"quantity-" + i}>Количество</label>
            <input id={"quantity-" + i} inputMode="decimal" value={row.quantity} disabled={busy}
              aria-invalid={!!quantityError} onChange={event => update(i, "quantity", event.target.value)} />
            {quantityError && <small role="alert">{quantityError}</small>}
          </div>
          <span className="unit">{feed?.unit || "—"}</span>
          {rows.length > 1 && <button type="button" className="link danger" disabled={busy}
            aria-label={"Убрать строку " + (i + 1)}
            onClick={() => changeRows(rows.filter((_, n) => n !== i))}>Убрать</button>}
        </div>;
      })}
      <div className="bar">
        <button type="button" className="secondary" disabled={busy}
          onClick={() => changeRows([...rows, blank])}>Добавить корм</button>
        <button disabled={busy}>Сохранить рацион</button>
      </div>
    </form>}
    {errors.form && <small role="alert">{errors.form}</small>}
    {notice && !errors.form && <p className="notice" role="status">{notice}</p>}
  </>;
}
