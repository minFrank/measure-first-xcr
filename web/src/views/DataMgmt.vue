<template>
  <div>
    <div v-if="err" class="err">{{ err }}</div>
    <div v-if="msg" class="card" style="border-left:3px solid var(--accent);margin-bottom:12px;font-size:12.5px">{{ msg }}</div>

    <!-- 入库（分段切换，一次一个表单） -->
    <div class="card" style="margin-bottom:14px">
      <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
        <div class="seg" style="margin:0">
          <span :class="{on: inTab==='gen'}" @click="inTab='gen'">自动生成</span>
          <span :class="{on: inTab==='fetch'}" @click="inTab='fetch'">抓取登记</span>
          <span :class="{on: inTab==='up'}" @click="inTab='up'">手动上传</span>
        </div>
        <div style="margin-left:auto;display:flex;align-items:center;gap:6px">
          <span class="mut" style="font-size:12px">场景</span>
          <select class="ctl-sel" v-model="inScene" style="width:120px">
            <option value="">选择…</option>
            <option v-for="s in SCENES" :key="s" :value="s">{{ sceneCn(s) }}</option>
          </select>
        </div>
      </div>

      <div v-if="inTab==='gen'" style="margin-top:14px">
        <div style="display:grid;grid-template-columns:80px 1fr 80px 1fr;gap:8px 10px;align-items:center;max-width:560px">
          <span class="mut" style="font-size:12px">数量</span>
          <input class="ctl-sel" type="number" min="1" max="50" v-model.number="g.count" />
          <span class="mut" style="font-size:12px">随机种子</span>
          <input class="ctl-sel" type="number" v-model.number="g.seed" />
        </div>
        <div style="display:flex;gap:16px;margin-top:10px;align-items:center">
          <label class="mut" style="font-size:12px"><input type="checkbox" v-model="g.seal" /> 加印章</label>
          <label class="mut" style="font-size:12px"><input type="checkbox" v-model="g.rotation" /> 加倾斜</label>
          <button class="ctl-sel" style="margin-left:auto;padding:6px 18px" :disabled="!inScene || busy" @click="doGenerate">生成入库</button>
        </div>
        <p class="mut" style="font-size:11px;margin:10px 0 0">PIL 场景模板出图 · GT 与图同源逐字 · 参数全量入溯源</p>
      </div>

      <div v-if="inTab==='fetch'" style="margin-top:14px">
        <div style="display:grid;grid-template-columns:80px 1fr;gap:8px 10px;align-items:center;max-width:560px">
          <span class="mut" style="font-size:12px">来源地址</span>
          <input class="ctl-sel" v-model="i.source_url" placeholder="https://…" />
          <span class="mut" style="font-size:12px">许可</span>
          <input class="ctl-sel" v-model="i.license" placeholder="必填 · 如 CC-BY-4.0（无许可不入库）" />
          <span class="mut" style="font-size:12px">许可证据</span>
          <input class="ctl-sel" v-model="i.license_evidence" placeholder="许可原文 URL / 文件" />
          <span class="mut" style="font-size:12px">样本文件</span>
          <input class="ctl-sel" type="file" @change="pickImg($event, 'import')" />
        </div>
        <div style="margin-top:10px;text-align:right">
          <button class="ctl-sel" style="padding:6px 18px" :disabled="!inScene || !i.license || !files.import || busy" @click="doImport">登记入库</button>
        </div>
      </div>

      <div v-if="inTab==='up'" style="margin-top:14px">
        <div style="display:grid;grid-template-columns:80px 1fr 80px 1fr;gap:8px 10px;align-items:center;max-width:560px">
          <span class="mut" style="font-size:12px">编号</span>
          <input class="ctl-sel" v-model="u.sample_id" placeholder="字母数字_- 组成" />
          <span class="mut" style="font-size:12px">许可</span>
          <select class="ctl-sel" v-model="u.license">
            <option value="自产">自产</option>
            <option value="">自定义（备注里写明）</option>
          </select>
          <span class="mut" style="font-size:12px">图片</span>
          <input class="ctl-sel" type="file" @change="pickImg($event, 'up_img')" />
          <span class="mut" style="font-size:12px">GT 文本</span>
          <input class="ctl-sel" type="file" @change="pickFile($event, 'up_gt')" />
        </div>
        <div style="margin-top:10px;display:flex;align-items:center">
          <span class="mut" style="font-size:11px">图与 GT 成对上传，缺 GT 不入库</span>
          <button class="ctl-sel" style="margin-left:auto;padding:6px 18px" :disabled="!u.sample_id || !inScene || !files.up_img || !files.up_gt || busy" @click="doUpload">上传入库</button>
        </div>
      </div>
    </div>

    <!-- 场景覆盖看板 -->
    <div class="card" style="margin-bottom:12px">
      <h4>场景覆盖看板</h4>
      <table class="data" v-if="coverage.length">
        <tr><th>场景</th><th>样本数</th><th>GT 缺失</th><th>来源分布（许可）</th></tr>
        <tr v-for="c in coverage" :key="c.scene">
          <td>{{ sceneCn(c.scene) }}</td>
          <td class="num">{{ c.total }}</td>
          <td class="num">{{ c.gt_missing || 0 }}</td>
          <td class="mut" style="font-size:11.5px">{{ fmtSources(c.sources) }}</td>
        </tr>
      </table>
    </div>

    <div class="card" style="margin-bottom:12px">
      <h4>引擎版本状态</h4>
      <p class="mut" style="font-size:11.5px;margin:4px 0">对照实测基线 vs 上游最新（scripts/check_engine_updates.py · 快照 {{ upd.generated_at || '未生成' }}）</p>
      <table class="data" v-if="upd.engines && upd.engines.length">
        <tr><th>引擎</th><th>状态</th><th>说明</th></tr>
        <tr v-for="e in upd.engines" :key="e.engine">
          <td>{{ e.name }}</td>
          <td><span class="pill warn" v-if="e.status==='upstream_newer' || e.status==='version_differs'">▲ {{ e.status==='upstream_newer' ? '有更新' : '版本不同' }}</span>
              <span class="pill" v-else-if="e.status==='up_to_date'">✓ 一致</span>
              <span class="pill" v-else>{{ e.status }}</span></td>
          <td class="mut" style="font-size:11px">{{ e.detail }}</td>
        </tr>
      </table>
      <p class="mut" v-else style="font-size:12px">快照未生成——跑 <code>python scripts/check_engine_updates.py</code>。</p>
      <div v-if="upd.summary && (upd.summary.upstream_newer || upd.summary.version_differs)" class="err" style="margin-top:8px">
        {{ (upd.summary.upstream_newer || 0) + (upd.summary.version_differs || 0) }} 个引擎上游有变化——榜单数字基于旧版，请评估复测。
      </div>
    </div>

    <div class="card" style="margin-bottom:12px">
      <h4>候选池（动向登记）</h4>
      <p class="mut" style="font-size:11.5px;margin:4px 0">调研登记的未测模型/工具（kb/candidates.json · 评分来自公开榜单 2026-11）</p>
      <table class="data" v-if="cands.length">
        <tr><th>模型</th><th>出品方</th><th>参数</th><th>评分</th><th>许可</th><th>稀缺</th><th>状态</th><th>排期</th></tr>
        <tr v-for="c in cands" :key="c.id">
          <td>{{ c.name }}</td>
          <td class="mut" style="font-size:11px">{{ c.owner }}</td>
          <td class="num" style="font-size:11px">{{ c.params }}</td>
          <td class="num" style="font-size:11px">{{ fmtScores(c.scores) }}</td>
          <td class="mut" style="font-size:10.5px">{{ c.license }}</td>
          <td class="num">{{ '★'.repeat(c.scarce || 0) }}</td>
          <td><span class="pill warn" v-if="c.status==='must'">必测</span>
              <span class="pill" v-else-if="c.status==='pick'">选测</span>
              <span class="pill" v-else-if="c.status==='toolkit'">工具链</span>
              <span class="pill" v-else>观察</span></td>
          <td><span class="pill" v-if="c.planned_episode" style="background:#eef2ff;color:#3730a3;border-color:#c7d2fe">{{ c.planned_episode }}</span>
              <span class="mut" v-else style="font-size:11px">—</span></td>
        </tr>
      </table>
    </div>

    <!-- 入库队列 -->
    <div class="card">
      <h4>入库队列 · 审计与回滚</h4>
      <table class="data" v-if="queue.length">
        <tr><th>batch</th><th>管线</th><th>样本</th><th>状态</th><th>时间</th><th>操作</th></tr>
        <tr v-for="q in queue" :key="q.batch_id">
          <td class="num" style="font-family:Consolas,monospace;font-size:11px">{{ q.batch_id }}</td>
          <td>{{ q.pipeline }}</td>
          <td style="font-size:11.5px">{{ (q.sample_ids || []).join(', ') }}</td>
          <td><span class="pill" v-if="q.state==='active'">active</span><span class="pill warn" v-else>rolled_back</span></td>
          <td class="mut" style="font-size:11px">{{ q.created_at }}</td>
          <td><button v-if="q.state==='active'" class="ctl-sel" :disabled="busy" @click="doRollback(q.batch_id)">回滚</button></td>
        </tr>
      </table>
      <p class="mut" v-else style="font-size:12px">暂无入库批次（每次入库一个 batch_id，可整批撤销 · 写防线 W3/W4）。</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { get, post, envelopeItems } from "../api.js";

const SCENES = ["book", "doc", "contract", "invoice", "form", "table", "menu", "poster", "paper", "resume", "mixed", "shot", "formula", "hand"];
const err = ref(""), msg = ref(""), busy = ref(false);
const queue = ref([]), coverage = ref([]), upd = ref({}), cands = ref([]);
const files = ref({ import: null, up_img: null, up_gt: null });
const g = ref({ count: 1, seed: 0, seal: false, rotation: false });
const inTab = ref("gen"), inScene = ref("");  // 入库：分段切换 + 共享场景（2026-11-29 改版）
const SCENE_CN = { book: "书籍", doc: "文档", contract: "合同", invoice: "票据", form: "表单",
  table: "表格", menu: "菜单", poster: "海报", paper: "论文", resume: "简历",
  mixed: "混排", shot: "截图", formula: "公式", hand: "手写" };
const sceneCn = v => SCENE_CN[v] || v;
const i = ref({ source_url: "", license: "", license_evidence: "" });
const u = ref({ sample_id: "", license: "自产" });

function fmtSources(s) {
  return Object.entries(s || {}).map(([k, v]) => `${k}×${v}`).join(" · ");
}
function pickImg(ev, key) { files.value[key] = ev.target.files[0] || null; }
function pickFile(ev, key) { files.value[key] = ev.target.files[0] || null; }
function b64(f) {
  return new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(String(r.result).split(",")[1]);
    r.onerror = rej;
    r.readAsDataURL(f);
  });
}
async function refresh() {
  queue.value = envelopeItems(await get("/api/admin/queue"));
  const cov = envelopeItems(await get("/api/admin/coverage"));
  coverage.value = (cov[0] && cov[0].scenes) || [];
  const u = envelopeItems(await get("/api/engine-updates"));
  upd.value = u[0] || {};
  cands.value = envelopeItems(await get("/api/candidates"));
}
function fmtScores(s) {
  return Object.entries(s || {}).map(([k, v]) => `${k.replace('omnidocbench_v16', 'ODB').replace('olmocr_bench', 'olmB').replace('omniparsebench', 'OPB').replace('_pipeline', '')} ${v}`).join(' · ') || '—';
}
function flash(t) { msg.value = t; setTimeout(() => { if (msg.value === t) msg.value = ""; }, 8000); }

async function doGenerate() {
  busy.value = true; err.value = "";
  try {
    const attrs = [];
    if (g.value.seal) attrs.push("seal");
    if (g.value.rotation) attrs.push("rotation");
    const d = await post("/api/admin/samples/generate", {
      scene: inScene.value, count: g.value.count,
      params: { seed: g.value.seed, attrs },
      attrs,
    });
    flash(`生成入库成功：${d.items.map(x => x.sample_id).join(", ")}（batch ${d.items[0].batch_id}）`);
    await refresh();
  } catch (e) { err.value = String(e.message || e); }
  busy.value = false;
}
async function doImport() {
  busy.value = true; err.value = "";
  try {
    const img_b64 = await b64(files.value.import);
    const d = await post("/api/admin/samples/import", {
      sample_id: `imp_${Date.now().toString(36)}`,
      img_b64, gt_b64: "",
      source_url: i.value.source_url, license: i.value.license,
      license_evidence: i.value.license_evidence, scene: inScene.value,
    });
    flash(`登记入库成功：${d.items[0].sample_id}（batch ${d.items[0].batch_id}）`);
    await refresh();
  } catch (e) { err.value = String(e.message || e); }
  busy.value = false;
}
async function doUpload() {
  busy.value = true; err.value = "";
  try {
    const img_b64 = await b64(files.value.up_img);
    const gt_b64 = await b64(files.value.up_gt);
    const d = await post("/api/admin/samples/upload", {
      sample_id: u.value.sample_id, img_b64, gt_b64,
      scene: inScene.value, attrs: [], license: u.value.license,
    });
    flash(`上传入库成功：${d.items[0].sample_id}（batch ${d.items[0].batch_id}）`);
    await refresh();
  } catch (e) { err.value = String(e.message || e); }
  busy.value = false;
}
async function doRollback(batchId) {
  busy.value = true; err.value = "";
  try {
    const d = await post(`/api/admin/batch/${batchId}/rollback`, {});
    flash(`已回滚 ${batchId}：移除 ${d.items[0].removed.join(", ") || "（无）"}`);
    await refresh();
  } catch (e) { err.value = String(e.message || e); }
  busy.value = false;
}

onMounted(async () => {
  try { await refresh(); } catch (e) { err.value = String(e.message || e); }
});
</script>
