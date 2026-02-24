<template>
  <div>
    <h2>{{ t("logs.title") }}</h2>
    <div class="form-row">
      <input v-model="filters.station_id" :placeholder="t('logs.filter.stationId')" />
      <input v-model="filters.user_id" :placeholder="t('logs.filter.userId')" />
      <button class="primary" @click="load">{{ t("logs.search") }}</button>
      <button class="primary" @click="exportCsv">{{ t("logs.exportCsv") }}</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>{{ t("logs.table.id") }}</th>
          <th>{{ t("logs.table.user") }}</th>
          <th>{{ t("logs.table.station") }}</th>
          <th>{{ t("logs.table.time") }}</th>
          <th>{{ t("logs.table.similarity") }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in logs" :key="row.id">
          <td>{{ row.id }}</td>
          <td>{{ row.user_id }}</td>
          <td>{{ row.station_id }}</td>
          <td>{{ row.timestamp }}</td>
          <td>{{ row.similarity.toFixed(3) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { exportCheckins, getCheckins } from "../services/api";
import { t } from "../i18n";

const logs = ref([]);
const filters = ref({ station_id: "", user_id: "" });

async function load() {
  const params = {};
  if (filters.value.station_id) params.station_id = Number(filters.value.station_id);
  if (filters.value.user_id) params.user_id = Number(filters.value.user_id);
  logs.value = await getCheckins(params);
}

async function exportCsv() {
  const params = {};
  if (filters.value.station_id) params.station_id = Number(filters.value.station_id);
  if (filters.value.user_id) params.user_id = Number(filters.value.user_id);
  const blob = await exportCheckins(params);
  const url = window.URL.createObjectURL(new Blob([blob]));
  const link = document.createElement("a");
  link.href = url;
  link.setAttribute("download", t("logs.fileName"));
  document.body.appendChild(link);
  link.click();
  link.remove();
}

load();
</script>
