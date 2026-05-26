const API_URL = process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function getToken(): Promise<string | null> {
  try {
    const SecureStore = require("expo-secure-store");
    return await SecureStore.getItemAsync("token");
  } catch {
    return null;
  }
}

export async function setToken(t: string) {
  try {
    const SecureStore = require("expo-secure-store");
    await SecureStore.setItemAsync("token", t);
  } catch {}
}

export async function clearToken() {
  try {
    const SecureStore = require("expo-secure-store");
    await SecureStore.deleteItemAsync("token");
  } catch {}
}

async function headers() {
  const t = await getToken();
  return {
    "Content-Type": "application/json",
    ...(t ? { Authorization: `Bearer ${t}` } : {}),
  };
}

export async function api<T = any>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { headers: await headers(), ...opts });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.json();
}
