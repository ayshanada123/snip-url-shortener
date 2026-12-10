export async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(`/api${path}`, { headers: { "Content-Type": "application/json" }, ...options });
  } catch {
    throw new Error("Can't reach the server. Check your connection and try again.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(data?.error || "Something went wrong. Try again.");
    Object.assign(error, { field: data?.field, status: response.status });
    throw error;
  }
  return data;
}
