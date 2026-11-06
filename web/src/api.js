const MEMBER_KEY = "atrium_member";
const GUEST_KEY = "atrium_guest";

export function getToken() {
  return sessionStorage.getItem(GUEST_KEY) || localStorage.getItem(MEMBER_KEY);
}

export function saveSession(kind, token) {
  if (kind === "guest") {
    localStorage.removeItem(MEMBER_KEY);
    sessionStorage.setItem(GUEST_KEY, token);
    return;
  }
  sessionStorage.removeItem(GUEST_KEY);
  localStorage.setItem(MEMBER_KEY, token);
}

export function clearSession() {
  sessionStorage.removeItem(GUEST_KEY);
  localStorage.removeItem(MEMBER_KEY);
}

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(path, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    const message = typeof detail === "string" ? detail : "Something went wrong. Try again.";
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}
