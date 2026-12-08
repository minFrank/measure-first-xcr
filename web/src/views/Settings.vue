<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>

    <h2>平台状态</h2>
    <table class="data" v-if="health">
      <tr><td class="mut" style="width:170px">ok</td><td><span class="pill" :class="health.ok ? 'ok' : 'warn'">{{ health.ok }}</span></td></tr>
      <tr><td class="mut">kb</td><td class="num" style="font-size:12px">{{ health.kb }}</td></tr>
      <tr><td class="mut">bench</td><td class="num" style="font-size:12px">{{ health.bench }}</td></tr>
      <tr><td class="mut">db (process state)</td><td class="num" style="font-size:12px">{{ health.db }}</td></tr>
      <tr><td class="mut">uptime</td><td class="num">{{ Math.round(health.uptime_s) }}s</td></tr>
    </table>

    <h2>判据与主题</h2>
    <table class="data" v-if="s">
      <tr><td class="mut" style="width:170px">当前判据</td><td class="num">{{ (s.criteria || []).join(', ') || '—' }}</td></tr>
      <tr><td class="mut">默认主题</td><td>{{ (th.default || '').toUpperCase() }}<template v-if="th.name"> · {{ th.name }}</template></td></tr>
      <tr><td class="mut">三主题</td><td>{{ (th.themes || []).map(t => String(t).toUpperCase()).join(' / ') }}</td></tr>
      <tr><td class="mut">source_commit</td><td class="num">{{ s.source_commit || '（待 scripts 写入）' }}</td></tr>
    </table>

    <h2>设计文档 <span class="mut" style="font-size:12px">（在仓库 plans/，只读视图不托管）</span></h2>
    <table class="data">
      <tr><td class="mut" style="width:170px">产品需求文档</td><td class="num">plans/OCR专题-产品方案-v3.1.html</td></tr>
      <tr><td class="mut">高保真设计</td><td class="num">plans/OCR测试平台-高保真设计.html（25 屏）</td></tr>
      <tr><td class="mut">系统设计</td><td class="num">plans/OCR测试平台-系统设计-v1.html</td></tr>
      <tr><td class="mut">API 契约</td><td class="num">plans/api-contract.yaml（破坏性变更升 ?v=2）</td></tr>
    </table>

    <p class="mut">三层闸门：doc_audit 11 项 · 契约测试 15 项 · 冒烟 10 项（scripts/ 下）。</p>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { get, envelopeItems } from "../api.js";
const health = ref(null), s = ref(null), th = ref({}), err = ref("");
onMounted(async () => {
  try {
    health.value = await get("/api/health");
    s.value = envelopeItems(await get("/api/summary"))[0];
    const thEnv = await get("/api/theme");
    th.value = (thEnv.items && thEnv.items[0]) || thEnv;
  } catch (e) { err.value = String(e.message || e); }
});
</script>
