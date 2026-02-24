<template>
  <div>
    <h2>{{ t("monitor.title") }}</h2>
    <div v-if="error" class="card" style="margin-bottom: 12px; color: #f87171;">
      {{ error }}
    </div>
    <div v-if="!error && stations.length === 0" class="card" style="margin-bottom: 12px;">
      {{ t("monitor.empty") }}
    </div>
    <div class="grid">
      <StationCard v-for="station in stations" :key="station.id" :station="station" />
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import StationCard from "../components/StationCard.vue";
import { getStations } from "../services/api";
import { connectStationsWS } from "../services/ws";
import { t } from "../i18n";
import { filterVisibleStations, isSimStation } from "../utils/stations";

const stations = ref([]);
const error = ref("");
let ws;

onMounted(async () => {
  try {
    stations.value = filterVisibleStations(await getStations());
  } catch (err) {
    error.value = t("monitor.loadError");
    return;
  }
  ws = connectStationsWS((message) => {
    if (message.type === "station_update") {
      if (isSimStation(message.data)) {
        stations.value = stations.value.filter((s) => s.id !== message.data.id);
        return;
      }
      const idx = stations.value.findIndex((s) => s.id === message.data.id);
      if (idx >= 0) {
        stations.value[idx] = { ...stations.value[idx], ...message.data };
      } else {
        stations.value.push(message.data);
      }
    }
  });
});

onBeforeUnmount(() => {
  if (ws) ws.close();
});
</script>
