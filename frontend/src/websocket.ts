import type { SimulationMessage, SimulationState } from "./types";

export type ConnectionState = "connecting" | "connected" | "disconnected";

export function connectSimulationSocket(
  onState: (state: SimulationState) => void,
  onConnectionChange: (state: ConnectionState) => void,
): () => void {
  let socket: WebSocket | null = null;
  let retryTimer: number | null = null;
  let stopped = false;

  const connect = () => {
    if (stopped) return;
    onConnectionChange("connecting");
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    socket = new WebSocket(`${protocol}//${window.location.host}/ws/simulation`);

    socket.onopen = () => onConnectionChange("connected");
    socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data) as SimulationMessage;
        if (message.type === "simulation_state") onState(message.data);
      } catch (error) {
        console.error("无法解析仿真状态消息", error);
      }
    };
    socket.onerror = () => socket?.close();
    socket.onclose = () => {
      onConnectionChange("disconnected");
      if (!stopped) retryTimer = window.setTimeout(connect, 2000);
    };
  };

  connect();
  return () => {
    stopped = true;
    if (retryTimer !== null) window.clearTimeout(retryTimer);
    socket?.close();
  };
}
