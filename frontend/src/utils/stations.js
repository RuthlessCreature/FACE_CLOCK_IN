export function isSimStation(station) {
  if (!station || typeof station !== "object") return false;
  const cameraUrl = String(station.camera_url || "").toLowerCase();
  const name = String(station.name || "").toUpperCase();
  return cameraUrl.startsWith("sim://") || name.startsWith("SIM-");
}

export function filterVisibleStations(stations) {
  return (stations || []).filter((station) => !isSimStation(station));
}
