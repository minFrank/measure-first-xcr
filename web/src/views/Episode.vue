<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="ctl" v-if="eps.length">
      <div class="seg">
        <span v-for="e in eps" :key="e.dir" :class="{on: cur===e.dir}" @click="cur=e.dir">{{ e.episode }}</span>
      </div>
      <select class="ctl-sel" v-model="engineFilter">
        <option value="">engine: 全部</option>
        <option v-for="(n, k) in engines" :key="k" :value="k">{{ k }} ({{ n }})</option>
      </select>
    </div>

    <template v-if="curEp">
      <h2>{{ curEp.episode }} · 期元数据</h2>
      <table class="data">
        <tr><td style="width:150px" class="mut">date / criteria</td><td class="num">{{ curEp.date || '—' }} · <b>{{ curEp.criteria_ref || '—' }}</b></td></tr>
        <tr><td class="mut">title</td><td>{{ curEp.title || '—' }}</td></tr>
        <tr><td class="mut">格数 / 失败</td><td class="num">{{ curEp.cells }} / {{ curEp.fails_total }}</td></tr>
        <tr><td class="mut">状态分布</td><td class="num">{{ Object.entries(curEp.status || {}).map(([k,v]) => k + ':' + v).join('  ') }}</td></tr>
      </table>

      <h2>失败清单 <span class="mut" style="font-size:12px">（image_path 指向期目录正本，只读引用）</span></h2>
      <table class="data" v-if="fails.length">
        <tr><th>cell</th><th>引擎</th><th>状态</th><th>错误</th></tr>
        <tr v-for="(f, i) in fails" :key="i">
          <td class="num" style="font-size:11.5px">{{ f.cell }}</td>
          <td>{{ f.engine }}</td>
          <td><span class="pill warn">{{ f.status }}</span></td>
          <td class="num" style="font-size:11.5px">{{ f.err || '—' }}</td>
        </tr>
      </table>
      <p class="mut" v-else>当前过滤下无失败。</p>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { get, envelopeItems } from "../api.js";
const eps = ref([]), cur = ref(""), engineFilter = ref(""), err = ref("");
const curEp = computed(() => eps.value.find(e => e.dir === cur.value));
const engines = ref({});
const fails = ref([]);
async function loadFails() {
  if (!cur.value) return;
  try {
    const q = engineFilter.value ? `?engine=${encodeURIComponent(engineFilter.value)}` : "";
    const d = await get(`/api/episode/${cur.value}/cells${q}`);
    const dig = envelopeItems(d)[0] || {};
    fails.value = dig.fails || [];
    engines.value = dig.engines || {};
  } catch (e) { err.value = String(e.message || e); }
}
import { watch } from "vue";
watch([cur, engineFilter], loadFails);
onMounted(async () => {
  try {
    eps.value = envelopeItems(await get("/api/episodes"));
    if (eps.value.length) { cur.value = eps.value[eps.value.length - 1].dir; }
  } catch (e) { err.value = String(e.message || e); }
});
</script>
