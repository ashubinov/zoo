import React, { useEffect, useState } from "react";
import "./style.css";

export default function App() {
  const [state, setState] = useState("pending");
  useEffect(() => {
    fetch("/api/health", { signal: AbortSignal.timeout(10000) })
      .then(response => response.json())
      .then(data => setState(data.database === "zoo_test" ? "ok" : "error"))
      .catch(() => setState("error"));
  }, []);
  return <main>
    <p>ЗООПАРК · ЭТАП 1</p>
    <h1>График кормления</h1>
    <div role="status" className={state}>
      {state === "pending" && "Проверяем подключение…"}
      {state === "ok" && "Сервер и тестовая база PostgreSQL доступны"}
      {state === "error" && "Нет связи с сервером или тестовой базой"}
    </div>
    <a href="/docs">Описание API стенда →</a>
  </main>;
}
