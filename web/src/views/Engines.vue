<template>
  <div>
    <!-- 档案与期数据合并（2026-11-29 用户要求）：分段切换 -->
    <div class="seg" style="margin-bottom:12px">
      <span :class="{on: sub==='engines'}" @click="sub='engines'">引擎档案</span>
      <span :class="{on: sub==='episodes'}" @click="sub='episodes'">期数据</span>
    </div>
    <template v-if="sub==='engines'">
    <div v-if="err" class="err">{{ err }}</div>
    <div class="ctl" v-if="items.length">
      <div class="seg">
        <span :class="{on: filter==='all'}" @click="filter='all'">全部 {{ items.length }}</span>
        <span :class="{on: filter==='ok'}" @click="filter='ok'">身份已核</span>
        <span :class="{on: filter==='deg'}" @click="filter='deg'">降级</span>
      </div>
      <span class="mut" v-if="(errors || []).length">{{ errors.length }} 条降级提示</span>
    </div>
    <div class="cards">
      <div class="card" v-for="e in shown" :key="e.file" style="cursor:pointer" @click="router.push('/engines/' + encodeURIComponent(e.file))">
        <b>{{ e.name || e.h1 || e.file }}</b>
        <div class="meta">{{ e.owner || '—' }} · {{ e.lineage || '' }}</div>
        <div class="meta">首测 {{ e.first_tested || '—' }} · 末测 {{ e.last_tested || '—' }}<template v-if="e.star_at"> · ★{{ e.star_at }}</template></div>
        <span class="lic">{{ e.license || '许可未填' }}<template v-if="e.license_evidence"> · {{ short(e.license_evidence) }}</template></span>
        <span class="pill" :class="e.identity_verified ? 'ok' : 'warn'" style="margin-left:6px">
          {{ e.identity_verified ? '身份已核验' : '身份待核验' }}</span>
        <span v-if="!e.identity_verified" class="mut" style="margin-left:4px;font-size:11px" title="degraded（降级展示）：引擎名/版本/权重未核到权威来源（MANIFEST / engines.yaml / 模型 config），从严不虚标——展示降级为待核验，数字照常可参考">（降级展示）</span>
      </div>
    </div>
    <p class="mut" v-if="!items.length && !err">加载中或无数据…</p>
    </template>
    <Episode v-else />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import Episode from "./Episode.vue";
const sub = ref("engines");
import { useRouter } from "vue-router";
import { get, envelopeItems } from "../api.js";
const items = ref([]), errors = ref([]), err = ref(""), filter = ref("all");
const router = useRouter();
const shown = computed(() => {
  if (filter.value === "ok") return items.value.filter(e => e.identity_verified);
  if (filter.value === "deg") return items.value.filter(e => e.degraded);
  return items.value;
});
function short(s) { return String(s).length > 42 ? String(s).slice(0, 42) + "…" : s; }
onMounted(async () => {
  try {
    const d = await get("/api/engines");
    items.value = envelopeItems(d);
    errors.value = d.errors || [];
  } catch (e) { err.value = String(e.message || e); }
});
</script>
