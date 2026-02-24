<template>
  <div class="card">
    <div style="display: flex; justify-content: space-between;">
      <strong>{{ station.name }}</strong>
      <span class="status">
        <span :class="['status-dot', statusClass]"></span>
        {{ statusLabel }}
      </span>
    </div>

    <div
      style="margin-top: 8px; height: 110px; border-radius: 6px; overflow: hidden; background: #0b1220; border: 1px solid #1e293b;"
    >
      <img
        v-if="thumbnailUrl && !streamDisconnected"
        :src="thumbnailUrl"
        :alt="station.name"
        style="width: 100%; height: 100%; object-fit: cover; display: block;"
      />
      <div
        v-else
        style="width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; color: #94a3b8; font-size: 12px;"
      >
        {{ t("stationCard.disconnected") }}
      </div>
    </div>

    <div style="margin-top: 8px; font-size: 12px; color: #94a3b8;">
      {{ t("stationCard.lastCheckin", { value: station.last_checkin_time || t("common.na") }) }}
    </div>
    <div style="margin-top: 4px; font-size: 12px; color: #94a3b8;">
      {{ t("stationCard.lastSeen", { value: station.last_seen_time || t("common.na") }) }}
    </div>
    <div style="margin-top: 8px; display: flex; align-items: center; gap: 8px;">
      <button class="primary" style="padding: 4px 8px; font-size: 12px;" :disabled="flashLoading" @click="onFlashFace">
        {{ flashLoading ? t("stationCard.flashing") : t("stationCard.flashFace") }}
      </button>
      <span
        v-if="flashNotice"
        :style="{ fontSize: '12px', color: flashNoticeError ? '#fca5a5' : '#86efac' }"
      >
        {{ flashNotice }}
      </span>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { flashStation, getStationThumbnail } from "../services/api";
import { t } from "../i18n";

const props = defineProps({
  station: {
    type: Object,
    required: true
  }
});

const thumbnailUrl = ref("");
const streamDisconnected = ref(false);
const failedFetches = ref(0);
const flashLoading = ref(false);
const flashNotice = ref("");
const flashNoticeError = ref(false);
const refreshIntervalMs = 2000;
let timer = null;
let kickoffTimer = null;
let flashNoticeTimer = null;
let active = true;
let inFlight = false;

const statusClass = computed(() => {
  if (props.station.status === "LOCKED") return "locked";
  if (props.station.status === "OFFLINE") return "offline";
  return "normal";
});

const statusLabel = computed(() => {
  const status = props.station.status || "UNKNOWN";
  const key = `status.${status}`;
  const translated = t(key);
  return translated === key ? status : translated;
});

function clearThumbnail() {
  if (thumbnailUrl.value) {
    window.URL.revokeObjectURL(thumbnailUrl.value);
    thumbnailUrl.value = "";
  }
}

async function refreshThumbnail() {
  try {
    const blob = await getStationThumbnail(props.station.id);
    clearThumbnail();
    thumbnailUrl.value = window.URL.createObjectURL(blob);
    failedFetches.value = 0;
    streamDisconnected.value = false;
  } catch {
    failedFetches.value += 1;
    if (failedFetches.value >= 4) {
      streamDisconnected.value = true;
    }
  }
}

function setFlashNotice(text, isError = false) {
  flashNotice.value = text;
  flashNoticeError.value = isError;
  if (flashNoticeTimer) clearTimeout(flashNoticeTimer);
  flashNoticeTimer = window.setTimeout(() => {
    flashNotice.value = "";
    flashNoticeError.value = false;
    flashNoticeTimer = null;
  }, 2200);
}

async function onFlashFace() {
  if (flashLoading.value) return;
  flashLoading.value = true;
  try {
    await flashStation(props.station.id);
    setFlashNotice(t("stationCard.flashSuccess"));
  } catch {
    setFlashNotice(t("stationCard.flashFailed"), true);
  } finally {
    flashLoading.value = false;
  }
}

function startRefreshLoop() {
  active = true;
  if (timer) clearInterval(timer);
  if (kickoffTimer) clearTimeout(kickoffTimer);
  inFlight = false;

  const runRefresh = async () => {
    if (!active || inFlight) return;
    inFlight = true;
    try {
      await refreshThumbnail();
    } finally {
      inFlight = false;
      if (active) {
        timer = window.setTimeout(runRefresh, refreshIntervalMs);
      }
    }
  };

  const initialDelayMs = (props.station.id % 10) * 180;
  kickoffTimer = window.setTimeout(() => {
    runRefresh();
    kickoffTimer = null;
  }, initialDelayMs);
}

onMounted(() => {
  startRefreshLoop();
});

watch(
  () => props.station.camera_url,
  () => {
    failedFetches.value = 0;
    streamDisconnected.value = false;
    startRefreshLoop();
  }
);

onBeforeUnmount(() => {
  active = false;
  if (timer) clearTimeout(timer);
  if (kickoffTimer) clearTimeout(kickoffTimer);
  if (flashNoticeTimer) clearTimeout(flashNoticeTimer);
  clearThumbnail();
});
</script>
