<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>
    <template v-if="e">
      <h2>{{ e.name || e.file }}</h2>
      <table class="data">
        <tr><td class="mut" style="width:150px">file</td><td class="num">{{ e.file }}</td></tr>
        <tr><td class="mut">owner</td><td>{{ e.owner || '—' }}</td></tr>
        <tr><td class="mut">lineage / star</td><td>{{ e.lineage || '—' }}<template v-if="e.star_at"> · ★{{ e.star_at }}</template></td></tr>
        <tr><td class="mut">first / last tested</td><td class="num">{{ e.first_tested || '—' }} → {{ e.last_tested || '—' }}</td></tr>
        <tr><td class="mut">license</td><td class="num">{{ e.license || '—' }}</td></tr>
        <tr><td class="mut">license_evidence</td><td style="font-size:12px">{{ e.license_evidence || '—' }}</td></tr>
        <tr><td class="mut">weights_ref</td><td style="font-size:12px">{{ e.weights_ref || '—' }}</td></tr>
        <tr><td class="mut">identity</td><td>
          <span class="pill" :class="e.identity_verified ? 'ok' : 'warn'">{{ e.identity_verified ? 'identity ✓' : 'degraded' }}</span>
          <span class="mut" v-if="e.degraded_reasons"> {{ e.degraded_reasons }}</span>
        </td></tr>
        <tr><td class="mut">first_tested_in</td><td>{{ (e.first_tested_in || []).join(', ') || '—' }}</td></tr>
      </table>

      <h2>分期表现 <span class="mut" style="font-size:12px">（四元组一致才可跨期并列）</span></h2>
      <table class="data" v-if="cross.length">
        <tr><th>期</th><th>CER 中位</th><th>wall 中位 (s)</th><th>峰值内存 (MB)</th><th>有效格</th><th>weights_sha</th></tr>
        <tr v-for="r in cross" :key="r.episode">
          <td>{{ r.episode }}</td>
          <td class="num">{{ fmt(r.cer_median) }}</td>
          <td class="num">{{ fmt(r.wall_median_s) }}</td>
          <td class="num">{{ fmt(r.peak_rss_mb_median ?? r.peak_mem_mb) }}</td>
          <td class="num">{{ r.cells_ok }}/{{ r.cells }}</td>
          <td class="num" style="font-size:11px">{{ (r.weights_sha || '—').slice(0, 12) }}</td>
        </tr>
      </table>
      <p class="mut" v-else>该引擎未出现在已发布榜单。</p>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { get, envelopeItems } from "../api.js";
const props = defineProps({ file: { type: String, required: true } });
const e = ref(null), lb = ref(null), err = ref("");
const cross = computed(() => {
  if (!lb.value || !e.value) return [];
  const name = (e.value.name || e.value.file).toLowerCase();
  const out = [];
  for (const b of lb.value.boards || []) {
    const hit = (b.rows || []).find(r => String(r.engine).toLowerCase() === name
      || String(r.engine).toLowerCase().includes(name.replace(/\.md$/, "")));
    if (hit) out.push({ episode: b.episode, ...hit });
  }
  return out;
});
function fmt(v) { return v === null || v === undefined ? "—" : Number(v).toFixed(4); }
onMounted(async () => {
  try {
    const d = await get("/api/engines?file=" + encodeURIComponent(props.file));
    e.value = envelopeItems(d)[0] || null;
    lb.value = await get("/api/leaderboard");
    if (!e.value) err.value = "engine not found: " + props.file;
  } catch (ex) { err.value = String(ex.message || ex); }
});
</script>
