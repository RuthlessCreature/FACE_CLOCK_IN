import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || "http://localhost:8000/api/v1"
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function login(employee_id, password) {
  const res = await api.post("/auth/login", { employee_id, password });
  localStorage.setItem("token", res.data.access_token);
  return res.data;
}

export async function getStations() {
  const res = await api.get("/stations/");
  return res.data;
}

export async function getStationThumbnail(stationId) {
  const res = await api.get(`/stations/${stationId}/thumbnail`, {
    responseType: "blob",
    params: { t: Date.now() }
  });
  return res.data;
}

export async function flashStation(stationId, similarity = 0.95) {
  const res = await api.post(`/sim/stations/${stationId}/flash`, { similarity });
  return res.data;
}

export async function createStation(payload) {
  const res = await api.post("/stations/", payload);
  return res.data;
}

export async function createStationsBatch(payload) {
  const res = await api.post("/stations/batch", payload);
  return res.data;
}

export async function updateStation(stationId, payload) {
  const res = await api.patch(`/stations/${stationId}`, payload);
  return res.data;
}

export async function getUsers() {
  const res = await api.get("/users/");
  return res.data;
}

export async function createUser(payload) {
  const res = await api.post("/users/", payload);
  return res.data;
}

export async function createUsersBatch(payload) {
  const res = await api.post("/users/batch", payload);
  return res.data;
}

export async function uploadUserFaceImage(userId, file) {
  const form = new FormData();
  form.append("file", file);
  const res = await api.post(`/users/${userId}/face-image`, form, {
    headers: { "Content-Type": "multipart/form-data" }
  });
  return res.data;
}

export async function uploadUserEmbedding(userId, embedding) {
  const res = await api.post(`/users/${userId}/embedding`, { embedding });
  return res.data;
}

export async function getCheckins(params = {}) {
  const res = await api.get("/checkins/", { params });
  return res.data;
}

export async function exportCheckins(params = {}) {
  const res = await api.get("/checkins/export", { params, responseType: "blob" });
  return res.data;
}

export async function getRules() {
  const res = await api.get("/rules/");
  return res.data;
}

export async function updateRules(payload) {
  const res = await api.put("/rules/", payload);
  return res.data;
}

export async function getStorageConfig() {
  const res = await api.get("/storage/");
  return res.data;
}

export async function updateStorageConfig(payload) {
  const res = await api.put("/storage/", payload);
  return res.data;
}
