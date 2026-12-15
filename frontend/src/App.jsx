import React, { useEffect, useState } from "react";
import { request } from "./api/client";
import { roles } from "./components/Field";
import Login from "./pages/Login";
import Employees from "./pages/Employees";
import Animals from "./pages/Animals";
import Feeds from "./pages/Feeds";
import Ration from "./pages/Ration";
import Schedule from "./pages/Schedule";
import MyTasks from "./pages/MyTasks";
import History from "./pages/History";
import "./style.css";

export default function App() {
  const [user, setUser] = useState();
  const [page, setPage] = useState("home");
  const [error, setError] = useState("");
  const admin = user?.role === "zootechnician";
  const home = admin ? "График кормления" : "Мои кормления";

  function changeUser(person) {
    setUser(person);
    setError("");
    if (person?.role !== "zootechnician") setPage("home");
  }

  useEffect(() => {
    const clear = () => changeUser(null);
    const restore = () => request("/auth/me").then(changeUser).catch(clear);
    const back = event => { if (event.persisted) restore(); };
    restore();
    window.addEventListener("signed-out", clear);
    window.addEventListener("pageshow", back);
    return () => {
      window.removeEventListener("signed-out", clear);
      window.removeEventListener("pageshow", back);
    };
  }, []);

  async function logout() {
    try {
      await request("/auth/logout", "POST");
      changeUser(null);
    } catch {
      setError("Не удалось выйти. Попробуйте ещё раз.");
    }
  }

  return <>
    <header>
      <strong><svg viewBox="0 0 32 32" width="30" height="30" fill="currentColor" aria-hidden="true">
        <ellipse cx="5" cy="12" rx="3.2" ry="4.3" transform="rotate(-24 5 12)" />
        <ellipse cx="12" cy="7" rx="3.3" ry="4.6" />
        <ellipse cx="21" cy="7" rx="3.3" ry="4.6" />
        <ellipse cx="27" cy="12" rx="3.2" ry="4.3" transform="rotate(24 27 12)" />
        <path d="M5 24C5 21 9 19 11 16Q16 10 21 16C23 19 27 21 27 24Q27 30 20 28Q16 26 12 28Q5 30 5 24" />
      </svg>График кормления</strong>
      {user && <span>{roles[user.role]}</span>}
    </header>
    {user === null && <Login onLogin={changeUser} />}
    {user && <div className="layout">
      <nav>
        {admin && <button aria-current={page === "staff"} onClick={() => setPage("staff")}>Сотрудники</button>}
        <button aria-current={page === "home"} onClick={() => setPage("home")}>{home}</button>
        {admin && <>
          <button aria-current={page === "animals"} onClick={() => setPage("animals")}>Животные</button>
          <button aria-current={page === "feeds"} onClick={() => setPage("feeds")}>Корма</button>
          <button aria-current={page === "ration"} onClick={() => setPage("ration")}>Рацион</button>
        </>}
        <button aria-current={page === "history"} onClick={() => setPage("history")}>История</button>
        <button className="secondary exit" onClick={logout}>Выход</button>
        {error && <small role="alert">{error}</small>}
      </nav>
      <main className="content" key={user.id}>
        {page === "home" && (admin ? <Schedule /> : <MyTasks />)}
        {page === "history" && <History />}
        {admin && page === "staff" && <Employees />}
        {admin && page === "animals" && <Animals />}
        {admin && page === "feeds" && <Feeds />}
        {admin && page === "ration" && <Ration />}
      </main>
    </div>}
  </>;
}
