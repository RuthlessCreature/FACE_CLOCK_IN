<template>
  <div class="app">
    <header>
      <div>
        <strong>{{ t("app.title") }}</strong>
        <div style="font-size: 12px; color: #94a3b8;">{{ t("app.subtitle") }}</div>
      </div>
      <div class="form-row" style="margin: 0; align-items: center;">
        <label>{{ t("app.language") }}</label>
        <select :value="localeState.value" @change="onLocaleChange">
          <option v-for="locale in localeOptions" :key="locale" :value="locale">
            {{ t(`locale.${locale}`) }}
          </option>
        </select>
      </div>
      <nav>
        <button :class="{ active: tab === 'monitor' }" @click="tab = 'monitor'">
          {{ t("app.tab.monitor") }}
        </button>
        <button :class="{ active: tab === 'logs' }" @click="tab = 'logs'">
          {{ t("app.tab.logs") }}
        </button>
        <button :class="{ active: tab === 'admin' }" @click="tab = 'admin'">
          {{ t("app.tab.admin") }}
        </button>
      </nav>
    </header>
    <main>
      <Monitor v-if="tab === 'monitor'" />
      <Logs v-else-if="tab === 'logs'" />
      <Admin v-else />
    </main>
  </div>
</template>

<script setup>
import { ref } from "vue";
import Monitor from "./pages/Monitor.vue";
import Logs from "./pages/Logs.vue";
import Admin from "./pages/Admin.vue";
import { localeOptions, localeState, setLocale, t } from "./i18n";

const tab = ref("monitor");

function onLocaleChange(event) {
  setLocale(event.target.value);
}
</script>
