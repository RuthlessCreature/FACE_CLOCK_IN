export function connectStationsWS(onMessage) {
  const url = import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws/stations";
  const ws = new WebSocket(url);
  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage?.(data);
    } catch (err) {
      console.error("WS parse error", err);
    }
  };
  return ws;
}
