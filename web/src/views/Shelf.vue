<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="kpis" v-if="s">
      <div class="kpi"><b>{{ s.episodes }}</b><i>期已发布 · 按期分榜</i></div>
      <div class="kpi"><b>{{ s.engine_files }}</b><i>引擎档案 · 许可可溯</i></div>
      <div class="kpi"><b>{{ s.cells_on_disk }}</b><i>在盘格 · 失败可见</i></div>
      <div class="kpi"><b>{{ (s.criteria || []).join(', ') || '—' }}</b><i>当前判据 · 版本锁定</i></div>
    </div>

    <h2>各期一行摘要</h2>
    <table class="data" v-if="eps.length">
      <tr><th>期</th><th>判据</th><th>日期</th><th>格数</th><th>失败</th></tr>
      <tr v-for="e in eps" :key="e.dir">
        <td><b>{{ e.episode }}</b></td>
        <td class="num">{{ e.criteria_ref || '—' }}</td>
        <td class="num">{{ e.date || '—' }}</td>
        <td class="num">{{ e.cells }}</td>
        <td><span class="pill" :class="e.fails_total ? 'warn' : 'ok'">{{ e.fails_total || 0 }}</span></td>
      </tr>
    </table>
    <p class="mut" v-if="source">source_commit: {{ source || '（待 scripts 写入 leaderboard.json）' }}</p>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { get, envelopeItems } from "../api.js";
const s = ref(null), eps = ref([]), err = ref(""), source = ref("");
onMounted(async () => {
  try {
    const sum = await get("/api/summary");
    s.value = envelopeItems(sum)[0];
    source.value = s.value.source_commit || "";
    eps.value = envelopeItems(await get("/api/episodes"));
  } catch (e) { err.value = String(e.message || e); }
});
</script>
