<template>
  <div class="shell">
    <header class="top">
      <div class="logo">先测 <em>MEASURE FIRST</em></div>
      <nav class="tabs">
        <router-link to="/" exact-active-class="on">概览</router-link>
        <router-link to="/board" active-class="on">跨期分榜</router-link>
        <router-link to="/engines" active-class="on">档案</router-link>
        <router-link to="/samples" active-class="on">样本库</router-link>
        <router-link to="/datamgmt" active-class="on">数据管理</router-link>
        <router-link to="/settings" active-class="on">设置</router-link>
      </nav>
      <div class="theme-picker" title="theme (E1: default A)">
        <button v-for="t in ['a','b','c']" :key="t" :class="{on: theme===t}" @click="setTheme(t)">{{ t.toUpperCase() }}</button>
      </div>
      <div class="rt">ocr-realtest · 只读视图 · 8880</div>
    </header>
    <main class="page">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref } from "vue";
const theme = ref(document.documentElement.dataset.theme || "a");
function setTheme(t) {
  theme.value = t;
  document.documentElement.dataset.theme = t;
  localStorage.setItem("theme", t);
}
</script>
