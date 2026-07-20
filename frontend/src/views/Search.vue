<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search as SearchIcon } from '@element-plus/icons-vue'
import api from '../api'

const query = ref('')
const topK = ref(5)
const loading = ref(false)
const results = ref(null) // { query, total, hits }

function scorePercent(score) {
  const v = typeof score === 'number' ? score : parseFloat(score)
  if (isNaN(v)) return 0
  return Math.max(0, Math.min(1, v)) * 100
}

function progressStatus(p) {
  if (p >= 70) return 'success'
  if (p >= 40) return ''
  return 'exception'
}

async function runSearch() {
  const q = query.value.trim()
  if (!q) {
    ElMessage.warning('请输入检索内容')
    return
  }
  if (loading.value) return
  loading.value = true
  results.value = null
  try {
    const { data } = await api.post('/api/search', { query: q, top_k: topK.value })
    results.value = data
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="search-page">
    <el-card shadow="never" class="bar-card">
      <div class="bar">
        <el-input
          v-model="query"
          placeholder="输入检索关键词或问题"
          clearable
          @keydown.enter="runSearch"
          :disabled="loading"
        >
          <template #prefix>
            <el-icon><SearchIcon /></el-icon>
          </template>
        </el-input>
        <div class="slider">
          <span class="label">top_k：{{ topK }}</span>
          <el-slider v-model="topK" :min="1" :max="20" style="width: 180px" />
        </div>
        <el-button type="primary" :loading="loading" @click="runSearch">
          <el-icon><SearchIcon /></el-icon>
          <span>检索</span>
        </el-button>
      </div>
    </el-card>

    <div class="results">
      <div v-if="loading" class="state-tip">
        <el-skeleton :rows="6" animated />
      </div>

      <div v-else-if="!results" class="state-tip empty">
        <el-empty description="输入关键词后点击检索，查看命中的知识片段" />
      </div>

      <template v-else>
        <div class="result-meta">
          查询：<b>{{ results.query }}</b>，共命中
          <el-tag type="success" size="small">{{ results.total }}</el-tag> 条
        </div>

        <el-empty v-if="!results.hits || results.hits.length === 0" description="未命中任何片段" />

        <el-card
          v-for="(hit, i) in results.hits"
          :key="i"
          shadow="hover"
          class="hit-card"
        >
          <div class="hit-head">
            <span class="rank">#{{ i + 1 }}</span>
            <el-tag size="small" type="info">{{ hit.source || '未知来源' }}</el-tag>
            <span class="hp" v-if="hit.heading_path">{{ hit.heading_path }}</span>
            <span class="chunk-id" v-if="hit.chunk_id">chunk: {{ hit.chunk_id }}</span>
            <div class="score-box">
              <span class="score-text">{{ scorePercent(hit.score).toFixed(2) }}%</span>
            </div>
          </div>
          <el-progress
            :percentage="scorePercent(hit.score)"
            :status="progressStatus(scorePercent(hit.score))"
            :stroke-width="8"
            :show-text="false"
            class="score-bar"
          />
          <div class="hit-text">{{ hit.text }}</div>
        </el-card>
      </template>
    </div>
  </div>
</template>

<style scoped>
.search-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.bar-card :deep(.el-card__body) {
  padding: 16px;
}

.bar {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.bar .el-input {
  flex: 1;
  min-width: 260px;
}

.slider {
  display: flex;
  align-items: center;
  gap: 10px;
}

.slider .label {
  font-size: 13px;
  color: #6b7280;
  white-space: nowrap;
}

.results {
  min-height: 200px;
}

.state-tip {
  padding: 20px 0;
}

.state-tip.empty {
  padding: 60px 0;
}

.result-meta {
  margin-bottom: 12px;
  font-size: 14px;
  color: #4b5563;
}

.hit-card {
  margin-bottom: 14px;
}

.hit-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

.rank {
  font-weight: 600;
  color: #1677ff;
  min-width: 28px;
}

.hp {
  font-size: 12px;
  color: #6b7280;
}

.chunk-id {
  font-size: 12px;
  color: #9ca3af;
  margin-left: auto;
}

.score-box {
  margin-left: auto;
}

.score-text {
  font-weight: 600;
  color: #1677ff;
  font-size: 14px;
}

.score-bar {
  margin-bottom: 10px;
}

.hit-text {
  font-size: 14px;
  line-height: 1.7;
  color: #1f2937;
  white-space: pre-wrap;
  word-break: break-word;
  background: #fafafa;
  padding: 10px 12px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
}
</style>
