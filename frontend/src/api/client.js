export async function request(path, method = "GET", data) {
  const response = await fetch("/api" + path, {
    method,
    headers: data && { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (response.status === 204) return;
  if (!response.ok) {
    if (response.status === 401 && path !== "/auth/login") {
      window.dispatchEvent(new Event("signed-out"));
    }
    const error = await response.json().catch(() => ({}));
    throw Object.assign(new Error(error.message || "Ошибка сервера"), {
      field: error.field, status: response.status,
    });
  }
  return response.json();
}
