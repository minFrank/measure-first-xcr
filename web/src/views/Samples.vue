<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="ctl">
      <div class="seg">
        <span :class="{on: view==='lib'}" @click="view='lib'">数据集</span>
        <span :class="{on: view==='matrix'}" @click="view='matrix'">成绩矩阵</span>
      </div>
      <template v-if="view==='lib'">
        <div class="seg">
          <span :class="{on: !fScene}" @click="fScene=''">全部 {{ total }}</span>
          <span v-for="s in scenes" :key="s" :class="{on: fScene===s}" @click="fScene=s">{{ sceneCn(s) }}</span>
        </div>
        <select class="ctl-sel" v-model="fAttr">
          <option value="">属性: 全部</option>
          <option v-for="a in attrs" :key="a" :value="a">{{ a }}</option>
        </select>
        <select class="ctl-sel" v-model="fEpisode">
          <option value="">期引用: 全部</option>
          <option value="ep11">ep11</option>
          <option value="ep12">ep12</option>
          <option value="ep13">ep13</option>
        </select>
      </template>
      <template v-else>
        <div class="seg">
          <span v-for="e in episodes" :key="e.dir" :class="{on: cur===e.dir}" @click="cur=e.dir">{{ e.episode }}</span>
        </div>
        <select class="ctl-sel" v-model="engine">
          <option value="">引擎: 全部</option>
          <option v-for="k in Object.keys(mEngines)" :key="k" :value="k">{{ k }}</option>
        </select>
        <label class="mut" style="font-size:12.5px"><input type="checkbox" v-model="onlyFail" /> 只看失败</label>
      </template>
    </div>

    <!-- ============ 数据集视图：卡片墙 + 预览 ============ -->
    <template v-if="view==='lib'">
      <div v-if="sel" class="card" style="margin-bottom:12px">
        <div style="display:flex;gap:12px;flex-wrap:wrap">
          <div style="flex:1;min-width:240px">
            <img :src="`/api/samples/${sel.sample_id}/img`" alt="sample"
                 style="width:100%;max-height:340px;object-fit:contain;border:1px solid var(--line);border-radius:8px;background:#fff" />
          </div>
          <div style="flex:1;min-width:240px">
            <div class="kv"><b>{{ sel.sample_id }}</b>
              <span class="pill warn" v-if="sel.gt_missing">GT（真值）缺失</span>
              <span class="pill" v-else>GT（真值）✓</span>
            </div>
            <div class="mut" style="font-family:Consolas,monospace;font-size:11.5px;margin:6px 0">
              sha256 {{ (sel.sha256 || '').slice(0, 16) }}…<template v-if="sel.gt_sha256"><br>gt_sha {{ sel.gt_sha256.slice(0, 16) }}…</template>
            </div>
            <div style="font-size:12.5px">
              场景 <b>{{ sel.scene }}</b><template v-if="sel.attrs && sel.attrs.length"> · 属性 {{ sel.attrs.join(' / ') }}</template><br>
              来源 {{ sel.source_detail || '—' }}<br>
              许可 {{ sel.license || '—' }}<br>
              引用 <b>{{ (sel.episode_refs || []).join(' · ') || '（未被期引用）' }}</b>
            </div>
            <div v-if="sel.note" class="mut" style="font-size:11.5px;margin-top:4px">备注：{{ sel.note }}</div>
            <div style="margin-top:8px">
              <div class="mut" style="font-size:11px;margin-bottom:4px">GT 文本（与图对照）</div>
              <pre style="max-height:180px;overflow:auto;border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:11.5px;white-space:pre-wrap">{{ gtText || '（GT 未留存）' }}</pre>
            </div>
            <button class="ctl-sel" style="margin-top:6px" @click="sel=null">收起预览</button>
          </div>
        </div>
      </div>

      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px">
        <div v-for="s in filtered" :key="s.sample_id" class="card" style="cursor:pointer;padding:10px 12px" @click="pick(s)">
          <img :src="`/api/samples/${s.sample_id}/img`" alt=""
               style="width:100%;height:96px;object-fit:cover;border-radius:6px;background:#fff" loading="lazy" />
          <div style="font-family:Consolas,monospace;font-size:11px;margin-top:6px">{{ s.sample_id }}</div>
          <div class="mut" style="font-size:11px">场景:{{ sceneCn(s.scene) }}<template v-if="s.attrs && s.attrs.length"> · {{ s.attrs.join('/') }}</template></div>
          <div style="font-size:11px;margin-top:2px">
            <span class="pill warn" v-if="s.gt_missing">GT 缺失</span>
            <span class="pill" v-else>GT ✓</span>
            <span class="mut" style="margin-left:4px">{{ (s.episode_refs || []).join('·') || '未引用' }}</span>
          </div>
          <div class="mut" style="font-size:10.5px">{{ s.license || '—' }}</div>
        </div>
      </div>
      <p class="mut" v-if="!filtered.length && !err" style="margin-top:10px">没有符合过滤条件的样本。</p>
      <p class="mut" style="margin-top:10px">全局样本 {{ total }} · GT 齐 {{ gtOk }} / 缺 {{ total - gtOk }} · 一样本多期只存一份（PRD §17.1）· 图 GT 只读引用正本</p>
    </template>

    <!-- ============ 成绩矩阵视图（原有能力保留） ============ -->
    <template v-else>
      <table class="data" v-if="matrix.length">
        <tr><th>样本</th><th v-for="k in engineCols" :key="k">{{ k }} · CER（字符错误率）</th></tr>
        <tr v-for="m in matrix" :key="m.sample">
          <td class="num" style="font-size:11.5px">{{ m.sample }}</td>
          <td v-for="k in engineCols" :key="k" class="num">
            <template v-if="m.cells[k]">
              <span :class="{err: m.cells[k].status !== 'complete'}">{{ fmt(m.cells[k].cer) }}</span>
              <span class="pill warn" v-if="m.cells[k].status !== 'complete'" style="margin-left:4px">{{ statusCn(m.cells[k].status) }}</span>
            </template>
            <span v-else class="mut">—</span>
          </td>
        </tr>
      </table>
      <p class="mut" v-else-if="!err">加载中或该期无明细（ep11/12 为迁移数据，无逐次明细）。</p>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue";
import { get, envelopeItems } from "../api.js";

// ---- 数据集视图 ----
const samples = ref([]), sel = ref(null), gtText = ref("");
const fScene = ref(""), fAttr = ref(""), fEpisode = ref("");
const scenes = computed(() => [...new Set(samples.value.map(s => s.scene).filter(Boolean))].sort());
// 场景中文映射（数据值仍为英文标识，仅显示层翻译——2026-11-29 中文化）
const SCENE_CN = { book: "书籍", doc: "文档", contract: "合同", invoice: "票据", form: "表单",
  table: "表格", menu: "菜单", poster: "海报", paper: "论文", resume: "简历",
  mixed: "混排", shot: "截图", formula: "公式", hand: "手写" };
const sceneCn = v => SCENE_CN[v] || v;
// 跑测状态中文映射（显示层翻译）
const STATUS_CN = { complete: "完成", fail: "失败", timeout: "超时", error: "出错", skipped: "跳过" };
const statusCn = v => STATUS_CN[v] || v;
const attrs = computed(() => [...new Set(samples.value.flatMap(s => s.attrs || []))].sort());
const total = computed(() => samples.value.length);
const gtOk = computed(() => samples.value.filter(s => !s.gt_missing).length);
const filtered = computed(() => samples.value.filter(s =>
  (!fScene.value || s.scene === fScene.value) &&
  (!fAttr.value || (s.attrs || []).includes(fAttr.value)) &&
  (!fEpisode.value || (s.episode_refs || []).includes(fEpisode.value))
));
async function pick(s) {
  sel.value = s;
  gtText.value = "";
  if (!s.gt_missing) {
    try {
      const r = await fetch(`/api/samples/${s.sample_id}/gt`);
      gtText.value = r.ok ? await r.text() : "";
    } catch { /* ignore */ }
  }
}

// ---- 成绩矩阵（保留原逻辑） ----
const episodes = ref([]), cur = ref(""), engine = ref(""), onlyFail = ref(false);
const rows = ref([]), mEngines = ref({}), err = ref("");
const view = ref("lib");
const engineCols = computed(() => {
  if (engine.value) return [engine.value];
  return Object.keys(mEngines.value);
});
const matrix = computed(() => {
  const map = new Map();
  for (const c of rows.value) {
    const sid = c.sample_id || c.cell || "?";
    if (!map.has(sid)) map.set(sid, { sample: sid, cells: {} });
    const e = c.engine;
    if (engine.value && e !== engine.value) continue;
    const cer = c.cer_median ?? c.cer;
    const st = c.status || "complete";
    if (onlyFail.value && st === "complete") continue;
    map.get(sid).cells[e] = { cer, status: st };
  }
  return [...map.values()].sort((a, b) => String(a.sample).localeCompare(String(b.sample)));
});
function fmt(v) { return v === null || v === undefined ? "—" : Number(v).toFixed(4); }
async function loadCells() {
  if (!cur.value) return;
  try {
    const q = engine.value ? `?engine=${encodeURIComponent(engine.value)}` : "";
    const d = await get(`/api/episode/${cur.value}/cells${q}`);
    const dig = envelopeItems(d)[0] || {};
    rows.value = dig.cells || [];
    mEngines.value = dig.engines || {};
  } catch (e) { err.value = String(e.message || e); }
}
watch([cur, engine], loadCells);
watch(view, () => { if (view.value === "matrix" && !rows.value.length) loadCells(); });

onMounted(async () => {
  try {
    samples.value = envelopeItems(await get("/api/samples"));
    episodes.value = envelopeItems(await get("/api/episodes"));
    if (episodes.value.length) cur.value = episodes.value[episodes.value.length - 1].dir;
  } catch (e) { err.value = String(e.message || e); }
});
</script>
