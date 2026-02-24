<template>
  <div>
    <h2>{{ t("admin.title") }}</h2>
    <div
      v-if="notice.text"
      class="card"
      :style="{ marginBottom: '12px', color: notice.error ? '#fca5a5' : '#86efac' }"
    >
      {{ notice.text }}
    </div>

    <div class="card" style="max-width: 760px; margin-bottom: 16px;">
      <h3>{{ t("admin.login.title") }}</h3>
      <div class="form-row">
        <input v-model="credentials.employee_id" :placeholder="t('admin.login.employeeId')" />
        <input
          v-model="credentials.password"
          type="password"
          :placeholder="t('admin.login.password')"
        />
        <button class="primary" @click="doLogin">{{ t("admin.login.submit") }}</button>
      </div>
    </div>

    <div v-if="loggedIn" class="card" style="margin-bottom: 16px;">
      <h3>{{ t("admin.rules.title") }}</h3>
      <div class="form-row">
        <label>{{ t("admin.rules.checkinInterval") }}</label>
        <input v-model.number="rules.checkin_interval_minutes" type="number" />
      </div>
      <div class="form-row">
        <label>{{ t("admin.rules.lockTimeout") }}</label>
        <input v-model.number="rules.lock_timeout_seconds" type="number" />
      </div>
      <div class="form-row">
        <label>{{ t("admin.rules.similarityThreshold") }}</label>
        <input v-model.number="rules.similarity_threshold" type="number" step="0.01" />
      </div>
      <button class="primary" @click="saveRules">{{ t("admin.rules.save") }}</button>
    </div>

    <div v-if="loggedIn" class="card" style="margin-bottom: 16px;">
      <h3>{{ t("admin.storage.title") }}</h3>
      <div class="form-row">
        <label>{{ t("admin.storage.videoPath") }}</label>
        <input
          v-model="storage.video_storage_path"
          :placeholder="t('admin.storage.videoPath')"
          style="min-width: 380px;"
        />
      </div>
      <div class="form-row">
        <label>{{ t("admin.storage.retentionDays") }}</label>
        <input v-model.number="storage.video_retention_days" type="number" />
      </div>
      <div class="form-row">
        <label>{{ t("admin.storage.segmentSeconds") }}</label>
        <input v-model.number="storage.segment_seconds" type="number" />
      </div>
      <div class="form-row">
        <label>{{ t("admin.storage.snapshotEnabled") }}</label>
        <select v-model="storage.snapshot_enabled">
          <option :value="true">{{ t("common.true") }}</option>
          <option :value="false">{{ t("common.false") }}</option>
        </select>
      </div>
      <button class="primary" @click="saveStorage">{{ t("admin.storage.save") }}</button>
    </div>

    <div v-if="loggedIn" class="card" style="margin-bottom: 16px;">
      <h3>{{ t("admin.personnel.title") }}</h3>

      <div class="form-row">
        <input v-model="userForm.name" :placeholder="t('admin.user.name')" />
        <input v-model="userForm.employee_id" :placeholder="t('admin.user.employeeId')" />
        <input
          v-model="userForm.password"
          :placeholder="t('admin.user.password')"
          type="password"
        />
        <select v-model="userForm.role">
          <option v-for="role in roleOptions" :key="role" :value="role">
            {{ displayRole(role) }}
          </option>
        </select>
        <select v-model="userForm.status">
          <option v-for="status in userStatusOptions" :key="status" :value="status">
            {{ displayUserStatus(status) }}
          </option>
        </select>
        <button class="primary" @click="addUser">{{ t("admin.user.add") }}</button>
      </div>

      <div class="form-row">
        <select v-model.number="faceBind.user_id">
          <option :value="0">{{ t("admin.face.userSelect") }}</option>
          <option v-for="u in users" :key="u.id" :value="u.id">
            {{ u.id }} - {{ u.name }} ({{ u.employee_id }})
          </option>
        </select>
        <input type="file" accept="image/*" @change="onFaceFile" />
        <button class="primary" @click="bindFaceImage">{{ t("admin.face.bindImage") }}</button>
        <button class="primary" @click="bindMockEmbedding">
          {{ t("admin.face.bindEmbedding") }}
        </button>
      </div>

      <div class="card" style="margin-bottom: 12px;">
        <h4>{{ t("admin.import.userCsv.title") }}</h4>
        <div class="form-row">
          <button class="primary" @click="downloadUsersTemplate">
            {{ t("admin.import.userCsv.downloadTemplate") }}
          </button>
          <label>{{ t("admin.import.overwrite") }}</label>
          <select v-model="overwriteUsers">
            <option :value="false">{{ t("common.false") }}</option>
            <option :value="true">{{ t("common.true") }}</option>
          </select>
        </div>
        <div class="form-row">
          <label>{{ t("admin.import.userCsv.fileInput") }}</label>
          <input type="file" accept=".csv,text/csv" @change="onUserCsvFile" />
          <button class="primary" @click="importUsersCsv">
            {{ t("admin.import.userCsv.import") }}
          </button>
        </div>
      </div>

      <div v-if="userImportReport.length" class="card" style="margin-bottom: 12px;">
        <h4>{{ t("admin.report.userTitle") }}</h4>
        <table class="table">
          <thead>
            <tr>
              <th>{{ t("admin.report.line") }}</th>
              <th>{{ t("admin.report.item") }}</th>
              <th>{{ t("admin.report.result") }}</th>
              <th>{{ t("admin.report.message") }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in userImportReport" :key="`user-${row.line}-${row.item}`">
              <td>{{ row.line }}</td>
              <td>{{ row.item }}</td>
              <td>{{ resultLabel(row.result) }}</td>
              <td>{{ row.message }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <table class="table">
        <thead>
          <tr>
            <th>{{ t("admin.userTable.id") }}</th>
            <th>{{ t("admin.userTable.name") }}</th>
            <th>{{ t("admin.userTable.employeeId") }}</th>
            <th>{{ t("admin.userTable.role") }}</th>
            <th>{{ t("admin.userTable.status") }}</th>
            <th>{{ t("admin.userTable.faceBound") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in users" :key="u.id">
            <td>{{ u.id }}</td>
            <td>{{ u.name }}</td>
            <td>{{ u.employee_id }}</td>
            <td>{{ displayRole(u.role) }}</td>
            <td>{{ displayUserStatus(u.status) }}</td>
            <td>{{ u.has_face_embedding ? t("common.yes") : t("common.no") }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="loggedIn" class="card" style="margin-bottom: 16px;">
      <h3>{{ t("admin.station.title") }}</h3>
      <div class="form-row">
        <input v-model="stationForm.name" :placeholder="t('admin.station.name')" />
        <input
          v-model="stationForm.camera_url"
          :placeholder="t('admin.station.cameraUrl')"
          style="min-width: 360px;"
        />
        <button class="primary" @click="addStation">{{ t("admin.station.add") }}</button>
      </div>

      <div class="form-row">
        <input v-model="autoStations.name_prefix" :placeholder="t('admin.station.autoPrefix')" />
        <input
          v-model="autoStations.url_template"
          :placeholder="t('admin.station.autoTemplate')"
          style="min-width: 380px;"
        />
        <input
          v-model.number="autoStations.count"
          type="number"
          min="1"
          max="256"
          :placeholder="t('admin.station.autoCount')"
        />
        <button class="primary" @click="createNStations">{{ t("admin.station.createN") }}</button>
      </div>

      <div class="card" style="margin-bottom: 12px;">
        <h4>{{ t("admin.import.stationCsv.title") }}</h4>
        <div class="form-row">
          <button class="primary" @click="downloadStationsTemplate">
            {{ t("admin.import.stationCsv.downloadTemplate") }}
          </button>
          <label>{{ t("admin.import.overwrite") }}</label>
          <select v-model="overwriteStations">
            <option :value="false">{{ t("common.false") }}</option>
            <option :value="true">{{ t("common.true") }}</option>
          </select>
        </div>
        <div class="form-row">
          <label>{{ t("admin.import.stationCsv.fileInput") }}</label>
          <input type="file" accept=".csv,text/csv" @change="onStationCsvFile" />
          <button class="primary" @click="importStationsCsv">
            {{ t("admin.import.stationCsv.import") }}
          </button>
        </div>
      </div>

      <div v-if="stationImportReport.length" class="card" style="margin-bottom: 12px;">
        <h4>{{ t("admin.report.stationTitle") }}</h4>
        <table class="table">
          <thead>
            <tr>
              <th>{{ t("admin.report.line") }}</th>
              <th>{{ t("admin.report.item") }}</th>
              <th>{{ t("admin.report.result") }}</th>
              <th>{{ t("admin.report.message") }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in stationImportReport" :key="`station-${row.line}-${row.item}`">
              <td>{{ row.line }}</td>
              <td>{{ row.item }}</td>
              <td>{{ resultLabel(row.result) }}</td>
              <td>{{ row.message }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <table class="table">
        <thead>
          <tr>
            <th>{{ t("admin.stationTable.id") }}</th>
            <th>{{ t("admin.stationTable.name") }}</th>
            <th>{{ t("admin.stationTable.cameraUrl") }}</th>
            <th>{{ t("admin.stationTable.status") }}</th>
            <th>{{ t("admin.stationTable.lastSeen") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in stations" :key="s.id">
            <td>{{ s.id }}</td>
            <td>{{ s.name }}</td>
            <td>{{ s.camera_url }}</td>
            <td>{{ displayStationStatus(s.status) }}</td>
            <td>{{ s.last_seen_time || t("common.na") }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import {
  createStation,
  createStationsBatch,
  createUser,
  createUsersBatch,
  getRules,
  getStations,
  getStorageConfig,
  getUsers,
  login,
  updateRules,
  updateStorageConfig,
  uploadUserEmbedding,
  uploadUserFaceImage
} from "../services/api";
import { t } from "../i18n";
import { filterVisibleStations } from "../utils/stations";

const roleOptions = ["USER", "OPERATOR", "ADMIN"];
const userStatusOptions = ["ACTIVE", "DISABLED"];

const rules = ref({
  checkin_interval_minutes: 120,
  lock_timeout_seconds: 240,
  similarity_threshold: 0.4
});

const storage = ref({
  video_storage_path: "./data/video",
  video_retention_days: 90,
  segment_seconds: 3600,
  snapshot_enabled: true
});

const credentials = ref({
  employee_id: "",
  password: ""
});

const userForm = ref({
  name: "",
  employee_id: "",
  password: "",
  role: "USER",
  status: "ACTIVE"
});

const faceBind = ref({
  user_id: 0,
  file: null
});

const stationForm = ref({
  name: "",
  camera_url: ""
});

const autoStations = ref({
  name_prefix: "LINE",
  url_template: "rtsp://127.0.0.1:8554/cam{n}",
  count: 4
});

const users = ref([]);
const stations = ref([]);
const userCsvFile = ref(null);
const stationCsvFile = ref(null);
const userImportReport = ref([]);
const stationImportReport = ref([]);
const overwriteUsers = ref(false);
const overwriteStations = ref(false);
const loggedIn = ref(!!localStorage.getItem("token"));
const notice = ref({ text: "", error: false });

function assignStations(rows) {
  stations.value = filterVisibleStations(rows);
}

function setNotice(text, error = false) {
  notice.value = { text, error };
}

function readError(err) {
  return err?.response?.data?.detail || err?.message || t("common.unknownError");
}

function translateByPrefix(prefix, value) {
  const key = `${prefix}.${value ?? "UNKNOWN"}`;
  const translated = t(key);
  return translated === key ? value : translated;
}

function displayRole(role) {
  return translateByPrefix("role", role);
}

function displayUserStatus(status) {
  return translateByPrefix("user_status", status);
}

function displayStationStatus(status) {
  return translateByPrefix("status", status);
}

function resultLabel(result) {
  return t(`result.${result}`);
}

function makeReport(line, item, result, message) {
  return { line, item, result, message };
}

function summarizeReport(report) {
  return report.reduce(
    (acc, row) => {
      if (row.result === "ok") acc.ok += 1;
      if (row.result === "skipped") acc.skipped += 1;
      if (row.result === "error") acc.error += 1;
      return acc;
    },
    { ok: 0, skipped: 0, error: 0 }
  );
}

function normalizeHeader(value) {
  return String(value || "")
    .trim()
    .toLowerCase()
    .replace(/\s+/g, "_");
}

function parseCsv(content) {
  const rows = [];
  let row = [];
  let field = "";
  let inQuotes = false;

  for (let i = 0; i < content.length; i += 1) {
    const char = content[i];
    if (char === "\"") {
      if (inQuotes && content[i + 1] === "\"") {
        field += "\"";
        i += 1;
      } else {
        inQuotes = !inQuotes;
      }
      continue;
    }

    if (char === "," && !inQuotes) {
      row.push(field);
      field = "";
      continue;
    }

    if ((char === "\n" || char === "\r") && !inQuotes) {
      if (char === "\r" && content[i + 1] === "\n") {
        i += 1;
      }
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
      continue;
    }

    field += char;
  }

  if (field.length || row.length) {
    row.push(field);
    rows.push(row);
  }

  if (rows.length && rows[0].length) {
    rows[0][0] = rows[0][0].replace(/^\uFEFF/, "");
  }
  return rows;
}

function csvEscape(value) {
  const text = String(value ?? "");
  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, "\"\"")}"`;
  }
  return text;
}

function downloadCsv(fileName, rows) {
  const content = rows.map((row) => row.map(csvEscape).join(",")).join("\n");
  const blob = new Blob([content], { type: "text/csv;charset=utf-8;" });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", fileName);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

function isEmptyRow(row) {
  return row.every((cell) => String(cell || "").trim() === "");
}

function isUserHeader(row) {
  const first = normalizeHeader(row[0]);
  const second = normalizeHeader(row[1]);
  const third = normalizeHeader(row[2]);
  return first === "name" && second === "employee_id" && third === "password";
}

function isStationHeader(row) {
  const first = normalizeHeader(row[0]);
  const second = normalizeHeader(row[1]);
  return (
    first === "name" &&
    ["camera_url", "cameraurl", "rtsp_url", "rtsp", "url"].includes(second)
  );
}

function readFileAsText(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(reader.error || new Error(t("common.unknownError")));
    reader.readAsText(file, "utf-8");
  });
}

function onUserCsvFile(event) {
  const [file] = event.target.files || [];
  userCsvFile.value = file || null;
}

function onStationCsvFile(event) {
  const [file] = event.target.files || [];
  stationCsvFile.value = file || null;
}

function downloadUsersTemplate() {
  downloadCsv(t("admin.import.userCsv.templateName"), [
    ["name", "employee_id", "password", "role", "status"],
    [t("template.user.sampleName1"), "E1001", "pass123", "USER", "ACTIVE"],
    [t("template.user.sampleName2"), "E1002", "pass123", "OPERATOR", "ACTIVE"]
  ]);
}

function downloadStationsTemplate() {
  downloadCsv(t("admin.import.stationCsv.templateName"), [
    ["name", "camera_url"],
    [t("template.station.sampleName1"), "rtsp://127.0.0.1:8554/cam1"],
    [t("template.station.sampleName2"), "rtsp://127.0.0.1:8554/cam2"]
  ]);
}

async function loadAll() {
  users.value = await getUsers();
  assignStations(await getStations());
  rules.value = await getRules();
  storage.value = await getStorageConfig();
}

async function doLogin() {
  try {
    await login(credentials.value.employee_id, credentials.value.password);
    loggedIn.value = true;
    await loadAll();
    setNotice(t("notice.loginSuccess"));
  } catch (err) {
    setNotice(t("notice.loginFailed", { error: readError(err) }), true);
  }
}

async function saveRules() {
  try {
    await updateRules(rules.value);
    setNotice(t("notice.rulesUpdated"));
  } catch (err) {
    setNotice(t("notice.rulesSaveFailed", { error: readError(err) }), true);
  }
}

async function saveStorage() {
  try {
    storage.value = await updateStorageConfig(storage.value);
    setNotice(t("notice.storageUpdated"));
  } catch (err) {
    setNotice(t("notice.storageSaveFailed", { error: readError(err) }), true);
  }
}

async function addUser() {
  try {
    await createUser(userForm.value);
    userForm.value = { name: "", employee_id: "", password: "", role: "USER", status: "ACTIVE" };
    users.value = await getUsers();
    setNotice(t("notice.userCreated"));
  } catch (err) {
    setNotice(t("notice.userCreateFailed", { error: readError(err) }), true);
  }
}

function onFaceFile(event) {
  const [file] = event.target.files || [];
  faceBind.value.file = file || null;
}

async function bindFaceImage() {
  try {
    if (!faceBind.value.user_id || !faceBind.value.file) {
      setNotice(t("notice.faceSelectUserAndImage"), true);
      return;
    }
    await uploadUserFaceImage(faceBind.value.user_id, faceBind.value.file);
    users.value = await getUsers();
    setNotice(t("notice.faceBound"));
  } catch (err) {
    setNotice(t("notice.faceBindFailed", { error: readError(err) }), true);
  }
}

function randomEmbedding512() {
  return Array.from({ length: 512 }, () => Number((Math.random() * 2 - 1).toFixed(6)));
}

async function bindMockEmbedding() {
  try {
    if (!faceBind.value.user_id) {
      setNotice(t("notice.embeddingSelectUser"), true);
      return;
    }
    await uploadUserEmbedding(faceBind.value.user_id, randomEmbedding512());
    users.value = await getUsers();
    setNotice(t("notice.embeddingBound"));
  } catch (err) {
    setNotice(t("notice.embeddingBindFailed", { error: readError(err) }), true);
  }
}

async function importUsersCsv() {
  if (!userCsvFile.value) {
    setNotice(t("notice.userCsvNoFile"), true);
    return;
  }

  let csvText = "";
  try {
    csvText = await readFileAsText(userCsvFile.value);
  } catch (err) {
    setNotice(t("notice.userCsvReadFailed", { error: readError(err) }), true);
    return;
  }

  const rows = parseCsv(csvText);
  const report = [];
  const validRows = [];
  const seenEmployeeIds = new Set();
  const startIndex = rows.length && isUserHeader(rows[0]) ? 1 : 0;

  for (let i = startIndex; i < rows.length; i += 1) {
    const row = rows[i].map((cell) => String(cell || "").trim());
    if (isEmptyRow(row)) {
      continue;
    }

    const line = i + 1;
    const [name, employeeId, password, roleRaw, statusRaw] = row;
    const item = employeeId || name || String(line);

    if (!name || !employeeId || !password) {
      report.push(makeReport(line, item, "error", t("report.user.missingRequired")));
      continue;
    }

    if (seenEmployeeIds.has(employeeId)) {
      report.push(makeReport(line, item, "skipped", t("report.user.duplicateEmployeeId")));
      continue;
    }

    seenEmployeeIds.add(employeeId);
    validRows.push({
      line,
      item: employeeId,
      payload: {
        name,
        employee_id: employeeId,
        password,
        role: roleRaw || "USER",
        status: statusRaw || "ACTIVE"
      }
    });
  }

  if (!validRows.length) {
    userImportReport.value = report;
    setNotice(t("notice.userCsvNoValidRows"), true);
    return;
  }

  try {
    const savedUsers = await createUsersBatch({
      overwrite_existing: overwriteUsers.value,
      users: validRows.map((row) => row.payload)
    });
    const savedIds = new Set(savedUsers.map((row) => row.employee_id));

    for (const row of validRows) {
      if (savedIds.has(row.payload.employee_id)) {
        report.push(makeReport(row.line, row.item, "ok", t("result.ok")));
      } else {
        report.push(makeReport(row.line, row.item, "skipped", t("report.user.skippedBackend")));
      }
    }

    report.sort((a, b) => a.line - b.line);
    userImportReport.value = report;
    users.value = await getUsers();

    const summary = summarizeReport(report);
    setNotice(t("notice.userCsvImported", summary));
  } catch (err) {
    setNotice(t("notice.userCsvImportFailed", { error: readError(err) }), true);
  }
}

async function addStation() {
  try {
    await createStation(stationForm.value);
    stationForm.value = { name: "", camera_url: "" };
    assignStations(await getStations());
    setNotice(t("notice.stationCreated"));
  } catch (err) {
    setNotice(t("notice.stationCreateFailed", { error: readError(err) }), true);
  }
}

function resolveTemplate(template, n) {
  const nn = String(n).padStart(2, "0");
  return template.replaceAll("{nn}", nn).replaceAll("{n}", String(n));
}

async function createNStations() {
  try {
    const count = Number(autoStations.value.count || 0);
    if (!count || count < 1) {
      setNotice(t("notice.autoCountInvalid"), true);
      return;
    }
    const stationsPayload = [];
    for (let i = 1; i <= count; i += 1) {
      const name = `${autoStations.value.name_prefix}-${String(i).padStart(2, "0")}`;
      stationsPayload.push({
        name,
        camera_url: resolveTemplate(autoStations.value.url_template, i)
      });
    }
    await createStationsBatch({
      stations: stationsPayload,
      overwrite_existing: overwriteStations.value
    });
    assignStations(await getStations());
    setNotice(t("notice.channelsCreated", { count }));
  } catch (err) {
    setNotice(t("notice.channelsCreateFailed", { error: readError(err) }), true);
  }
}

async function importStationsCsv() {
  if (!stationCsvFile.value) {
    setNotice(t("notice.stationCsvNoFile"), true);
    return;
  }

  let csvText = "";
  try {
    csvText = await readFileAsText(stationCsvFile.value);
  } catch (err) {
    setNotice(t("notice.stationCsvReadFailed", { error: readError(err) }), true);
    return;
  }

  const rows = parseCsv(csvText);
  const report = [];
  const validRows = [];
  const seenStationNames = new Set();
  const startIndex = rows.length && isStationHeader(rows[0]) ? 1 : 0;

  for (let i = startIndex; i < rows.length; i += 1) {
    const row = rows[i].map((cell) => String(cell || "").trim());
    if (isEmptyRow(row)) {
      continue;
    }

    const line = i + 1;
    const [name, cameraUrl] = row;
    const item = name || cameraUrl || String(line);

    if (!name || !cameraUrl) {
      report.push(makeReport(line, item, "error", t("report.station.missingRequired")));
      continue;
    }

    if (seenStationNames.has(name)) {
      report.push(makeReport(line, item, "skipped", t("report.station.duplicateName")));
      continue;
    }

    seenStationNames.add(name);
    validRows.push({
      line,
      item: name,
      payload: { name, camera_url: cameraUrl }
    });
  }

  if (!validRows.length) {
    stationImportReport.value = report;
    setNotice(t("notice.stationCsvNoValidRows"), true);
    return;
  }

  try {
    const savedStations = await createStationsBatch({
      overwrite_existing: overwriteStations.value,
      stations: validRows.map((row) => row.payload)
    });
    const savedNames = new Set(savedStations.map((row) => row.name));

    for (const row of validRows) {
      if (savedNames.has(row.payload.name)) {
        report.push(makeReport(row.line, row.item, "ok", t("result.ok")));
      } else {
        report.push(makeReport(row.line, row.item, "skipped", t("report.station.skippedBackend")));
      }
    }

    report.sort((a, b) => a.line - b.line);
    stationImportReport.value = report;
    assignStations(await getStations());

    const summary = summarizeReport(report);
    setNotice(t("notice.stationCsvImported", summary));
  } catch (err) {
    setNotice(t("notice.stationCsvImportFailed", { error: readError(err) }), true);
  }
}

onMounted(async () => {
  if (!loggedIn.value) return;
  try {
    await loadAll();
  } catch {
    loggedIn.value = false;
    localStorage.removeItem("token");
    setNotice(t("notice.tokenExpired"), true);
  }
});
</script>
