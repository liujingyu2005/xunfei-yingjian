<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Delete, Refresh, Link, Document as DocumentIcon } from '@element-plus/icons-vue'
import api from '../api'

const loading = ref(false)
const documents = ref([])
const stats = ref({ total_chunks: 0, documents: [], collection: '', dim: 0 })
const tableLoading = ref(false)

const urlInput = ref('')
const urlLoading = ref(false)
const rebuildLoading = ref(false)
const uploadRef = ref()

async function fetchStats() {
  try {
    const { data } = await api.get('/api/stats')
    stats.value = {
      total_chunks: data.total_chunks ?? 0,
      documents: data.documents ?? [],
      collection: data.collection ?? '',
      dim: data.dim ?? 0
    }
  } catch (e) {
    // 错误已由拦截器提示
  }
}

async function fetchDocuments() {
  tableLoading.value = true
  try {
    const { data } = await api.get('/api/documents')
    documents.value = Array.isArray(data) ? data : []
  } catch (e) {
    documents.value = []
  } finally {
    tableLoading.value = false
  }
}

async function refreshAll() {
  await Promise.all([fetchStats(), fetchDocuments()])
}

onMounted(refreshAll)

// 上传相关
const httpRequest = async (options) => {
  const { file, onProgress, onSuccess, onError } = options
  const formData = new FormData()
  formData.append('file', file)
  try {
    const { data } = await api.post('/api/ingest', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (e.total) {
          onProgress({ percent: Math.round((e.loaded / e.total) * 100) })
        }
      }
    })
    onSuccess(data, file)
    ElMessage.success(`入库成功：${data.source || file.name}（${data.num_chunks ?? 0} 块）`)
    await refreshAll()
  } catch (e) {
    onError(e)
  }
}

function beforeUpload(file) {
  // 简单的体积限制（200MB）
  const limit = 200 * 1024 * 1024
  if (file.size > limit) {
    ElMessage.error('文件过大，请控制在 200MB 以内')
    return false
  }
  return true
}

function handleUrlIngest() {
  const url = urlInput.value.trim()
  if (!url) {
    ElMessage.warning('请输入 URL')
    return
  }
  urlLoading.value = true
  api
    .post('/api/ingest-url', { url })
    .then(({ data }) => {
      ElMessage.success(`URL 入库成功：${data.source || url}（${data.num_chunks ?? 0} 块）`)
      urlInput.value = ''
      return refreshAll()
    })
    .catch(() => {})
    .finally(() => {
      urlLoading.value = false
    })
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确认删除文档「${row.source}」吗？该操作将移除其所有分块，不可恢复。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch (e) {
    return // 用户取消
  }
  try {
    await api.delete(`/api/documents/${encodeURIComponent(row.source)}`)
    ElMessage.success('已删除')
    await refreshAll()
  } catch (e) {
    // 错误已由拦截器提示
  }
}

async function handleRebuild() {
  try {
    await ElMessageBox.confirm(
      '将清空并重建所有向量索引，确认继续吗？',
      '重建索引',
      { type: 'warning', confirmButtonText: '确认重建', cancelButtonText: '取消' }
    )
  } catch (e) {
    return
  }
  rebuildLoading.value = true
  try {
    const { data } = await api.post('/api/rebuild')
    ElMessage.success(`索引重建完成，当前共 ${data.total_chunks ?? 0} 个分块`)
    await refreshAll()
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    rebuildLoading.value = false
  }
}
</script>

<template>
  <div class="docs-page">
    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon blue"><el-icon :size="28"><DocumentIcon /></el-icon></div>
          <div class="stat-body">
            <div class="stat-num">{{ stats.total_chunks }}</div>
            <div class="stat-label">总 chunks 数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon green"><el-icon :size="28"><UploadFilled /></el-icon></div>
          <div class="stat-body">
            <div class="stat-num">{{ documents.length }}</div>
            <div class="stat-label">已入库文档数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-body">
            <div class="stat-num small">{{ stats.collection || '—' }}</div>
            <div class="stat-label">集合名称</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-body">
            <div class="stat-num">{{ stats.dim }}</div>
            <div class="stat-label">向量维度</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 文档表格 -->
    <el-card shadow="never" class="table-card">
      <template #header>
        <div class="card-header">
          <span>已入库文档</span>
          <el-button :icon="Refresh" size="small" @click="refreshAll">刷新</el-button>
        </div>
      </template>
      <el-table :data="documents" v-loading="tableLoading" border stripe style="width: 100%">
        <el-table-column type="index" label="#" width="60" align="center" />
        <el-table-column prop="source" label="文件名 (source)" min-width="240" show-overflow-tooltip />
        <el-table-column prop="chunks" label="分块数 (chunks)" width="160" align="center">
          <template #default="{ row }">
            <el-tag type="info">{{ row.chunks }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              :icon="Delete"
              @click="handleDelete(row)"
            >删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 入库区域 -->
    <el-row :gutter="16">
      <el-col :span="14">
        <el-card shadow="never" class="upload-card">
          <template #header>
            <div class="card-header"><span>文件上传入库</span></div>
          </template>
          <el-upload
            ref="uploadRef"
            drag
            :http-request="httpRequest"
            :before-upload="beforeUpload"
            :show-file-list="true"
            :limit="1"
            :auto-upload="true"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">将文件拖到此处，或<em>点击上传</em></div>
            <template #tip>
              <div class="upload-tip">支持单个文件上传，上传成功后自动入库并刷新列表</div>
            </template>
          </el-upload>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card shadow="never" class="url-card">
          <template #header>
            <div class="card-header"><span>URL 入库</span></div>
          </template>
          <el-input
            v-model="urlInput"
            placeholder="输入网页 URL，例如 https://example.com/doc"
            clearable
          >
            <template #prefix><el-icon><Link /></el-icon></template>
          </el-input>
          <el-button
            type="primary"
            :loading="urlLoading"
            @click="handleUrlIngest"
            style="margin-top: 12px; width: 100%"
          >URL 入库</el-button>
        </el-card>
      </el-col>
    </el-row>

    <!-- 重建索引 -->
    <el-card shadow="never" class="rebuild-card">
      <div class="rebuild-row">
        <div>
          <div class="rebuild-title">重建向量索引</div>
          <div class="rebuild-desc">清空并重建所有向量索引，适用于更换嵌入模型或数据异常时使用。</div>
        </div>
        <el-button
          type="danger"
          plain
          :icon="Refresh"
          :loading="rebuildLoading"
          @click="handleRebuild"
        >重建索引</el-button>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.docs-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stat-row {
  margin-bottom: 0;
}

.stat-card {
  display: flex;
  align-items: center;
}

.stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  padding: 18px 20px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}

.stat-icon.blue {
  background: linear-gradient(135deg, #1677ff, #4f8cff);
}

.stat-icon.green {
  background: linear-gradient(135deg, #10b981, #34d399);
}

.stat-body {
  flex: 1;
}

.stat-num {
  font-size: 24px;
  font-weight: 700;
  color: #1f2937;
  line-height: 1.2;
}

.stat-num.small {
  font-size: 16px;
  word-break: break-all;
}

.stat-label {
  font-size: 13px;
  color: #6b7280;
  margin-top: 4px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}

.table-card :deep(.el-card__body) {
  padding: 16px;
}

.upload-card :deep(.el-card__body) {
  padding: 16px;
}

.upload-tip {
  color: #9ca3af;
  font-size: 12px;
  margin-top: 6px;
}

.url-card :deep(.el-card__body) {
  padding: 16px;
}

.rebuild-card :deep(.el-card__body) {
  padding: 16px 20px;
}

.rebuild-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.rebuild-title {
  font-weight: 600;
  color: #1f2937;
  margin-bottom: 4px;
}

.rebuild-desc {
  font-size: 13px;
  color: #6b7280;
}
</style>
