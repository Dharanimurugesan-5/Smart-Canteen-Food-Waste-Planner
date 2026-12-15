const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

export function getToken() {
  return localStorage.getItem("ml05_token") || "";
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("ml05_token", token);
  } else {
    localStorage.removeItem("ml05_token");
  }
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && !path.startsWith("/auth/login")) {
    setToken("");
    window.dispatchEvent(new Event("ml05-unauthorized"));
  }

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || data.message || `Request failed (${response.status})`);
    }
    return data;
  }

  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`);
  }
  return response;
}

export async function downloadReportFile(reportType, format) {
  const token = getToken();
  const response = await fetch(`${API_BASE}/reports/${reportType}?format=${format}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!response.ok) {
    let msg = `Export failed (${response.status})`;
    try {
      const err = await response.json();
      msg = err.error || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `ml05_${reportType}_report.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
