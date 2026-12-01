import type { Order, SimulationRun, SimulationState } from "./types";

export type SimulationAction = "start" | "pause" | "resume" | "stop" | "step" | "reset";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as
      | { detail?: string | Array<{ msg?: string }> }
      | null;
    const detail = Array.isArray(body?.detail)
      ? body?.detail.map((item) => item.msg).filter(Boolean).join("；")
      : body?.detail;
    throw new Error(detail || `请求失败（HTTP ${response.status}）`);
  }
  return (await response.json()) as T;
}

export const api = {
  getState: () => request<SimulationState>("/api/state"),
  createOrder: (pickupCode: string, dropoffCode: string, priority: number) =>
    request<Order>("/api/orders", {
      method: "POST",
      body: JSON.stringify({
        pickup_code: pickupCode,
        dropoff_code: dropoffCode,
        priority,
      }),
    }),
  control: (action: SimulationAction) =>
    request<SimulationState>(`/api/simulation/${action}`, { method: "POST" }),
  setSpeed: (speed: number) =>
    request<SimulationState>("/api/simulation/speed", {
      method: "PUT",
      body: JSON.stringify({ speed }),
    }),
  saveRun: () =>
    request<SimulationRun>("/api/simulation/save", { method: "POST" }),
};
