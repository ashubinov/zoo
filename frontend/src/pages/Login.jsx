import React, { useState } from "react";
import Field, { required } from "../components/Field";
import { request } from "../api/client";

export default function Login({ onLogin }) {
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const missing = required(data);
    setErrors(missing);
    if (Object.keys(missing).length) return;
    setBusy(true);
    try {
      onLogin(await request("/auth/login", "POST", data));
    } catch (error) {
      setErrors({ [error.field || "form"]: error.status === 401
        ? error.message : "Не удалось войти. Попробуйте ещё раз." });
    } finally {
      setBusy(false);
    }
  }

  return <main className="entry">
    <form className="card login" onSubmit={submit} noValidate>
      <h1>Вход</h1>
      <div className="fields">
        <Field label="Логин" name="login" autoComplete="username" error={errors.login} />
        <Field label="Пароль" name="password" type="password" autoComplete="current-password" error={errors.password} />
        {errors.form && <small role="alert">{errors.form}</small>}
        <button disabled={busy}>{busy ? "Входим…" : "Войти"}</button>
      </div>
    </form>
  </main>;
}
