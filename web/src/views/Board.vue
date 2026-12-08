<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="ctl">
      <div class="seg">
        <span :class="{on: dim==='episode'}" @click="dim='episode'">按期维度</span>
        <span :class="{on: dim==='model'}" @click="dim='model'">按模型维度</span>
      </div>
      <div class="seg">
        <span v-for="v in views" :key="v.k" :class="{on: view===v.k}" @click="view=v.k">{{ v.t }}</span>
      </div>
      <select class="ctl-sel" v-model="sortKey">
        <option value="cer_median">排序：CER 中位 ↑</option>
        <option value="wall_median_s">排序：wall 中位 ↑</option>
      </select>
    </div>

    <table class="data" v-if="dim==='episode' && boards.length">
      <tr><th>期</th><th>#</th><th>引擎</th><th>CER 中位</th><th>wall 中位 (s)</th><th>峰值内存 (MB)</th><th>有效格</th></tr>
      <template v-for="b in boards" :key="b.episode">
        <tr v-for="(r, i) in sorted(b.rows)" :key="b.episode + r.engine">
          <td v-if="i===0" :rowspan="b.rows.length"><b>{{ b.episode }}</b><br><span class="mut" style="font-size:11px">{{ b.date }}</span></td>
          <td class="num">{{ i + 1 }}</td>
          <td>{{ r.engine }} <span class="pill" v-if="!r.weights_sha" title="该引擎缺权重哈希（weights_sha），跨期可比四元组不完整——对比口径存疑，仅供参考">口径存疑?</span></td>
          <td class="num">{{ fmt(r.cer_median) }}</td>
          <td class="num">{{ fmt(r.wall_median_s) }}</td>
          <td class="num">{{ fmt(r.peak_mem_mb ?? r.peak_rss_mb_median) }}</td>
          <td><span class="pill" :class="(r.cells_ok===r.cells)?'ok':'warn'">{{ r.cells_ok }}/{{ r.cells }}</span></td>
        </tr>
      </template>
      <tr><td colspan="7" class="mut">按期分榜 · 四元组（引擎+权重+判据+环境）一致才可跨期并列；缺权重标「口径?」</td></tr>
    </table>

    <table class="data" v-if="dim==='model' && engines.length">
      <tr><th>引擎</th><th v-for="ep in episodes" :key="ep">{{ ep }}</th></tr>
      <tr v-for="e in engines" :key="e.engine">
        <td><b>{{ e.engine }}</b></td>
        <td class="num" v-for="ep in episodes" :key="ep">
          <template v-if="e.episodes[ep]">{{ fmt(cell(e, ep)) }}</template>
          <span v-else class="mut">—</span>
        </td>
      </tr>
      <tr><td :colspan="episodes.length + 1" class="mut">跨期可比仅限四元组一致的行；ep11/12 与 ep13 的速度/内存口径不同，CER 三期可比</td></tr>
    </table>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { get } from "../api.js";
const boards = ref([]), engines = ref([]), err = ref("");
const dim = ref("episode"), view = ref("cer"), sortKey = ref("cer_median");
const views = [{ k: "cer", t: "最准" }, { k: "wall", t: "最快" }, { k: "mem", t: "最省内存" }];
const episodes = computed(() => {
  const set = new Set();
  boards.value.forEach(b => set.add(b.episode));
  return [...set];
});
function fmt(v) { return v === null || v === undefined ? "—" : Number(v).toFixed(4); }
function sorted(rows) {
  const key = sortKey.value;
  return [...rows].sort((a, b) => (a[key] ?? 1e9) - (b[key] ?? 1e9));
}
function cell(e, ep) {
  const p = e.episodes[ep];
  if (!p) return null;
  if (view.value === "wall") return p.wall_median_s;
  if (view.value === "mem") return p.peak_mem_mb ?? p.peak_rss_mb_median;
  return p.cer_median;
}
onMounted(async () => {
  try {
    const d = await get("/api/leaderboard");
    boards.value = d.boards || [];
    engines.value = d.by_engine || [];
  } catch (e) { err.value = String(e.message || e); }
});
</script>
