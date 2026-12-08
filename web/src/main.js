import { createApp } from "vue";
import { createRouter, createWebHashHistory } from "vue-router";
import App from "./App.vue";
import "./themes.css";
import Shelf from "./views/Shelf.vue";
import Board from "./views/Board.vue";
import Engines from "./views/Engines.vue";
import Episode from "./views/Episode.vue";
import EngineDetail from "./views/EngineDetail.vue";
import Samples from "./views/Samples.vue";
import DataMgmt from "./views/DataMgmt.vue";
import Settings from "./views/Settings.vue";

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/", component: Shelf },
    { path: "/board", component: Board },
    { path: "/engines", component: Engines },
    { path: "/episode", component: Episode },
    { path: "/engines/:file", component: EngineDetail, props: true },
    { path: "/samples", component: Samples },
    { path: "/datamgmt", component: DataMgmt },
    { path: "/settings", component: Settings },
  ],
});

// theme: localStorage memory, default A (E1 approved)
const saved = localStorage.getItem("theme") || "a";
document.documentElement.dataset.theme = saved;

const app = createApp(App);
app.config.errorHandler = (err, _inst, info) => {
  window.__vueErr = { msg: String((err && err.message) || err), stack: String((err && err.stack) || "").slice(0, 600), info };
};
app.use(router).mount("#app");
window.__router = router; // debug
