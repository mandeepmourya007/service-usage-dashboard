export async function loadUsage(filters = {}) {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  const response = await fetch(`/api/usage?${query}`);
  if (!response.ok) throw new Error(`Could not load usage data (${response.status})`);
  return response.json();
}
