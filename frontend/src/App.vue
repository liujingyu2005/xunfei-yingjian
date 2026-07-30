<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChatLineRound, Search, Document, VideoCamera } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

const activeMenu = computed(() => route.path)

const menus = [
  { index: '/', label: '问答对话', icon: ChatLineRound },
  { index: '/search', label: '检索测试', icon: Search },
  { index: '/documents', label: '文档管理', icon: Document },
  { index: '/video-script', label: '视频脚本', icon: VideoCamera }
]

function handleSelect(index) {
  router.push(index)
}
</script>

<template>
  <el-container class="layout">
    <el-aside width="220px" class="aside">
      <div class="logo">📚 RAG 知识库</div>
      <el-menu
        :default-active="activeMenu"
        class="menu"
        @select="handleSelect"
      >
        <el-menu-item v-for="m in menus" :key="m.index" :index="m.index">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="header">
        <span class="title">RAG 知识库管理后台</span>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style>
html,
body,
#app {
  height: 100%;
  margin: 0;
  padding: 0;
}

.layout {
  height: 100vh;
}

.aside {
  background: #001529;
  color: #fff;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 60px;
  line-height: 60px;
  text-align: center;
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.menu {
  border-right: none;
  background: #001529;
}

.menu .el-menu-item {
  color: #c9d1d9;
}

.menu .el-menu-item.is-active {
  color: #fff;
  background: #1677ff;
}

.menu .el-menu-item:hover {
  background: rgba(255, 255, 255, 0.06);
}

.header {
  background: #fff;
  border-bottom: 1px solid #eee;
  display: flex;
  align-items: center;
  padding: 0 24px;
  height: 60px;
}

.title {
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
}

.main {
  background: #f5f7fa;
  padding: 20px;
  overflow-y: auto;
}
</style>
