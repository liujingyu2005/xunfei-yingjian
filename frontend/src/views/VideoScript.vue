<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  CopyDocument,
  DocumentChecked,
  Download,
  MagicStick,
  Refresh,
  Upload,
  View,
  VideoCamera
} from '@element-plus/icons-vue'
import api from '../api'

const voiceOptions = [
  { label: '晓晓（女声）', value: 'zh-CN-XiaoxiaoNeural' },
  { label: '云希（男声）', value: 'zh-CN-YunxiNeural' },
  { label: '晓伊（女声）', value: 'zh-CN-XiaoyiNeural' },
  { label: '云扬（男声）', value: 'zh-CN-YunyangNeural' }
]

const form = ref({
  product_model: '科大讯飞翻译机4.0',
  task_goal: '翻译机首次连接 Wi-Fi',
  top_k: 20,
  top_n: 5
})

const loading = ref(false)
const rendering = ref(false)
const assetsLoading = ref(false)
const result = ref(null)
const renderJob = ref(null)
const assetStatus = ref(null)
const renderOptions = ref({
  enable_tts: true,
  tts_voice: 'zh-CN-XiaoxiaoNeural'
})

const jsonText = computed(() => {
  if (!result.value) return ''
  return JSON.stringify(
    {
      title: result.value.title,
      product_model: result.value.product_model,
      scenes: result.value.scenes
    },
    null,
    2
  )
})

const materialList = computed(() => {
  const scenes = result.value?.scenes || []
  return scenes
    .filter((scene) => scene.asset)
    .map((scene, index) => ({
      no: index + 1,
      asset: scene.asset,
      subtitle: scene.subtitle || scene.text || '',
      voice: scene.voice || ''
    }))
})

function sourceLabel(source) {
  if (!source) return '知识库片段'
  const parts = [source.source, source.heading_path].filter(Boolean)
  return parts.join(' / ') || '知识库片段'
}

async function generateScript() {
  const task = form.value.task_goal.trim()
  if (!task) {
    ElMessage.warning('请输入操作目标')
    return
  }
  if (loading.value) return
  loading.value = true
  result.value = null
  renderJob.value = null
  try {
    const { data } = await api.post('/api/video-script/generate', {
      product_model: form.value.product_model.trim(),
      task_goal: task,
      top_k: form.value.top_k,
      top_n: form.value.top_n
    })
    result.value = data
    ElMessage.success('脚本已生成')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}

async function copyJson() {
  if (!jsonText.value) return
  try {
    await navigator.clipboard.writeText(jsonText.value)
    ElMessage.success('JSON 已复制')
  } catch (e) {
    ElMessage.error('复制失败，请手动选择 JSON 内容')
  }
}

async function createPreview() {
  if (!result.value || rendering.value) return
  rendering.value = true
  try {
    const { data } = await api.post('/api/video-render/jobs', {
      script: result.value,
      output_format: 'auto',
      enable_tts: renderOptions.value.enable_tts,
      tts_voice: renderOptions.value.tts_voice,
      tts_rate: '+0%'
    })
    renderJob.value = data
    await fetchAssets()
    ElMessage.success('预览已生成')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    rendering.value = false
  }
}

function openPreview() {
  if (!renderJob.value?.preview_url) return
  window.open(renderJob.value.preview_url, '_blank', 'noopener')
}

function downloadArtifact() {
  if (!renderJob.value?.download_url) return
  window.open(renderJob.value.download_url, '_blank', 'noopener')
}

async function fetchAssets() {
  if (!renderJob.value?.job_id || assetsLoading.value) return
  assetsLoading.value = true
  try {
    const { data } = await api.get(`/api/video-render/jobs/${renderJob.value.job_id}/assets`)
    assetStatus.value = data
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    assetsLoading.value = false
  }
}

async function rerenderVideo() {
  if (!renderJob.value?.job_id || rendering.value) return
  rendering.value = true
  try {
    const { data } = await api.post(`/api/video-render/jobs/${renderJob.value.job_id}/render`, {
      output_format: 'auto',
      enable_tts: renderOptions.value.enable_tts,
      tts_voice: renderOptions.value.tts_voice,
      tts_rate: '+0%'
    })
    renderJob.value = data
    await fetchAssets()
    ElMessage.success(data.status === 'mp4_ready' ? '成片已更新' : '预览已更新')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    rendering.value = false
  }
}

async function copyAssetDir() {
  if (!assetStatus.value?.asset_dir) return
  try {
    await navigator.clipboard.writeText(assetStatus.value.asset_dir)
    ElMessage.success('素材目录已复制')
  } catch (e) {
    ElMessage.error('复制失败，请手动复制目录')
  }
}

async function uploadAsset(option, assetName) {
  if (!renderJob.value?.job_id) return
  const formData = new FormData()
  formData.append('file', option.file)
  formData.append('asset_name', assetName)
  try {
    const { data } = await api.post(
      `/api/video-render/jobs/${renderJob.value.job_id}/assets/upload`,
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' }
      }
    )
    assetStatus.value = data
    option.onSuccess?.(data)
    ElMessage.success(`${assetName} 已上传`)
  } catch (e) {
    option.onError?.(e)
  }
}

function resetExample() {
  form.value = {
    product_model: '科大讯飞翻译机4.0',
    task_goal: '翻译机首次连接 Wi-Fi',
    top_k: 20,
    top_n: 5
  }
  result.value = null
  renderJob.value = null
  assetStatus.value = null
  renderOptions.value = {
    enable_tts: true,
    tts_voice: 'zh-CN-XiaoxiaoNeural'
  }
}
</script>

<template>
  <div class="video-page">
    <el-row :gutter="16">
      <el-col :xs="24" :lg="8">
        <el-card shadow="never" class="panel">
          <template #header>
            <div class="card-header">
              <span>生成条件</span>
              <el-button :icon="Refresh" size="small" @click="resetExample">重置</el-button>
            </div>
          </template>

          <el-form label-position="top" class="form">
            <el-form-item label="产品型号">
              <el-input
                v-model="form.product_model"
                clearable
                placeholder="例如：科大讯飞翻译机4.0"
                :disabled="loading"
              />
            </el-form-item>

            <el-form-item label="操作目标">
              <el-input
                v-model="form.task_goal"
                type="textarea"
                :rows="4"
                resize="none"
                placeholder="例如：翻译机首次连接 Wi-Fi"
                :disabled="loading"
              />
            </el-form-item>

            <div class="range-row">
              <div class="range-block">
                <div class="range-label">检索范围：{{ form.top_k }}</div>
                <el-slider v-model="form.top_k" :min="5" :max="60" :step="5" :disabled="loading" />
              </div>
              <div class="range-block">
                <div class="range-label">引用数量：{{ form.top_n }}</div>
                <el-slider v-model="form.top_n" :min="1" :max="10" :disabled="loading" />
              </div>
            </div>

            <el-button
              type="primary"
              size="large"
              class="generate-btn"
              :loading="loading"
              @click="generateScript"
            >
              <el-icon><MagicStick /></el-icon>
              <span>生成 SOP 和分镜</span>
            </el-button>
          </el-form>
        </el-card>

        <el-card shadow="never" class="panel">
          <template #header>
            <div class="card-header"><span>今日交付边界</span></div>
          </template>
          <div class="scope-list">
            <div class="scope-item">
              <el-icon><DocumentChecked /></el-icon>
              <span>从知识库召回产品资料，整理成可审核 SOP。</span>
            </div>
            <div class="scope-item">
              <el-icon><VideoCamera /></el-icon>
              <span>按 OpenMAIC 输入格式生成标题、素材、配音和字幕字段。</span>
            </div>
            <div class="scope-item muted">
              <span>最终 MP4 渲染、TTS 配音和素材自动裁剪会作为下一段接入。</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="16">
        <div v-if="loading" class="state-card">
          <el-skeleton :rows="10" animated />
        </div>

        <el-empty
          v-else-if="!result"
          class="empty"
          description="输入产品和操作目标后，生成可审核的 SOP 与视频分镜。"
        />

        <template v-else>
          <el-card shadow="never" class="panel">
            <template #header>
              <div class="card-header">
                <span>{{ result.title }}</span>
                <el-tag type="success">{{ result.render_status }}</el-tag>
              </div>
            </template>

            <div class="summary-grid">
              <div class="summary-item">
                <div class="summary-value">{{ result.sop.steps.length }}</div>
                <div class="summary-label">SOP 步骤</div>
              </div>
              <div class="summary-item">
                <div class="summary-value">{{ result.scenes.length }}</div>
                <div class="summary-label">视频分镜</div>
              </div>
              <div class="summary-item">
                <div class="summary-value">{{ materialList.length }}</div>
                <div class="summary-label">素材占位</div>
              </div>
              <div class="summary-item">
                <div class="summary-value">{{ result.sop.confidence }}</div>
                <div class="summary-label">资料置信度</div>
              </div>
            </div>

            <div class="tts-controls">
              <div class="tts-block">
                <span class="tts-label">生成配音</span>
                <el-switch v-model="renderOptions.enable_tts" />
              </div>
              <el-select
                v-model="renderOptions.tts_voice"
                class="voice-select"
                :disabled="!renderOptions.enable_tts"
              >
                <el-option
                  v-for="item in voiceOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </div>

            <div class="render-actions">
              <el-button type="primary" :icon="VideoCamera" :loading="rendering" @click="createPreview">
                生成预览/导出
              </el-button>
              <template v-if="renderJob">
                <el-button :icon="View" @click="openPreview">打开预览</el-button>
                <el-button :icon="Download" @click="downloadArtifact">下载成果</el-button>
                <el-button :icon="Refresh" :loading="assetsLoading" @click="fetchAssets">刷新素材状态</el-button>
                <el-button type="success" :icon="VideoCamera" :loading="rendering" @click="rerenderVideo">
                  重新导出成片
                </el-button>
              </template>
            </div>

            <el-alert
              v-if="renderJob"
              class="render-result"
              :title="renderJob.message"
              :type="renderJob.status === 'mp4_ready' ? 'success' : 'warning'"
              :closable="false"
              show-icon
            />
          </el-card>

          <el-card shadow="never" class="panel">
            <template #header>
              <div class="card-header"><span>SOP 审核稿</span></div>
            </template>

            <el-alert
              v-if="result.sop.preconditions.length"
              type="info"
              :closable="false"
              class="preconditions"
            >
              <template #title>
                <span>前置条件：{{ result.sop.preconditions.join('；') }}</span>
              </template>
            </el-alert>

            <el-table :data="result.sop.steps" border stripe class="step-table">
              <el-table-column prop="step_no" label="#" width="64" align="center" />
              <el-table-column prop="action" label="操作动作" min-width="170" />
              <el-table-column prop="target" label="操作对象" min-width="130" />
              <el-table-column prop="expected_result" label="预期结果" min-width="180" />
              <el-table-column prop="voice_text" label="配音文案" min-width="220" show-overflow-tooltip />
            </el-table>
          </el-card>

          <el-card shadow="never" class="panel">
            <template #header>
              <div class="card-header">
                <span>OpenMAIC 分镜 JSON</span>
                <el-button :icon="CopyDocument" size="small" @click="copyJson">复制 JSON</el-button>
              </div>
            </template>

            <div class="scene-list">
              <div v-for="(scene, index) in result.scenes" :key="index" class="scene-item">
                <div class="scene-no">#{{ index + 1 }}</div>
                <div class="scene-body">
                  <div class="scene-head">
                    <el-tag size="small" type="info">{{ scene.type }}</el-tag>
                    <span>{{ scene.duration }} 秒</span>
                    <span v-if="scene.asset">{{ scene.asset }}</span>
                  </div>
                  <div class="scene-text">{{ scene.subtitle || scene.text || scene.voice }}</div>
                  <div v-if="scene.voice" class="scene-voice">{{ scene.voice }}</div>
                </div>
              </div>
            </div>

            <pre class="json-box">{{ jsonText }}</pre>
          </el-card>

          <el-row :gutter="16">
            <el-col :xs="24" :lg="12">
              <el-card shadow="never" class="panel">
                <template #header>
                  <div class="card-header">
                    <span>素材管理</span>
                    <el-button
                      v-if="assetStatus?.asset_dir"
                      :icon="CopyDocument"
                      size="small"
                      @click="copyAssetDir"
                    >
                      复制目录
                    </el-button>
                  </div>
                </template>

                <div v-if="assetStatus" class="asset-summary">
                  <div class="asset-dir">{{ assetStatus.asset_dir }}</div>
                  <div class="asset-tip">
                    本地放入此目录或直接上传，文件名按当前任务目录内的
                    <strong>step_01.mp4 / step_01.jpg</strong> 这类命名即可；也支持放在
                    <strong>images</strong> 子目录。
                </div>
                  <div class="asset-meta">
                    <el-tag>{{ assetStatus.ready_assets }}/{{ assetStatus.total_expected_assets }} 已就绪</el-tag>
                    <el-tag :type="assetStatus.ffmpeg_available ? 'success' : 'warning'">
                      {{ assetStatus.ffmpeg_available ? 'ffmpeg 已识别' : 'ffmpeg 未识别' }}
                    </el-tag>
                    <el-tag :type="assetStatus.tts_available ? 'success' : 'warning'">
                      {{ assetStatus.tts_available ? 'TTS 已识别' : 'TTS 未识别' }}
                    </el-tag>
                    <el-tag v-if="assetStatus.tts_enabled">
                      配音 {{ assetStatus.tts_tracks_ready }}/{{ assetStatus.tts_tracks_total }}
                    </el-tag>
                    <el-tag v-if="assetStatus.tts_enabled" :type="assetStatus.tts_engine === 'windows_sapi' ? 'warning' : 'success'">
                      {{ assetStatus.tts_engine === 'windows_sapi' ? '本机语音兜底' : 'Edge TTS' }}
                    </el-tag>
                    <el-tag v-if="assetStatus.tts_fallback_used" type="warning">TTS 已兜底</el-tag>
                  </div>
                </div>

                <el-table :data="assetStatus?.assets || materialList" border size="small">
                  <el-table-column prop="asset_name" label="文件名" min-width="140">
                    <template #default="{ row }">
                      {{ row.asset_name || row.asset }}
                    </template>
                  </el-table-column>
                  <el-table-column label="状态" width="100" align="center">
                    <template #default="{ row }">
                      <el-tag :type="row.uploaded ? 'success' : 'info'">
                        {{ row.uploaded ? '已就绪' : '待上传' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column label="上传" width="120" align="center">
                    <template #default="{ row }">
                      <el-upload
                        v-if="row.expected !== false && renderJob"
                        :show-file-list="false"
                        :http-request="(option) => uploadAsset(option, row.asset_name || row.asset)"
                        accept=".mp4,.mov,.m4v,.avi,.webm,.mkv,.jpg,.jpeg,.png,.webp"
                      >
                        <el-button size="small" :icon="Upload">上传</el-button>
                      </el-upload>
                      <span v-else class="muted-text">本地补充</span>
                    </template>
                  </el-table-column>
                </el-table>
              </el-card>
            </el-col>

            <el-col :xs="24" :lg="12">
              <el-card shadow="never" class="panel">
                <template #header>
                  <div class="card-header"><span>知识来源</span></div>
                </template>
                <div v-if="result.sop.sources.length" class="source-list">
                  <div v-for="(source, index) in result.sop.sources" :key="index" class="source-item">
                    <div class="source-title">{{ sourceLabel(source) }}</div>
                    <div class="source-text">{{ source.text }}</div>
                  </div>
                </div>
                <el-empty v-else description="本次没有命中可展示来源" />
              </el-card>
            </el-col>
          </el-row>
        </template>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.video-page {
  min-height: 100%;
}

.panel {
  margin-bottom: 16px;
}

.panel :deep(.el-card__body) {
  padding: 16px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 600;
}

.form {
  display: flex;
  flex-direction: column;
}

.range-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.range-label {
  color: #6b7280;
  font-size: 13px;
  margin-bottom: 2px;
}

.generate-btn {
  width: 100%;
  margin-top: 10px;
}

.scope-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  color: #374151;
  line-height: 1.6;
}

.scope-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 14px;
}

.scope-item .el-icon {
  color: #1677ff;
  margin-top: 3px;
  flex-shrink: 0;
}

.scope-item.muted {
  color: #6b7280;
  background: #f8fafc;
  border: 1px solid #eef2f7;
  border-radius: 6px;
  padding: 10px 12px;
}

.state-card {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 18px;
}

.empty {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  min-height: 360px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.render-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 16px;
}

.render-result {
  margin-top: 12px;
}

.tts-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 16px;
}

.tts-block {
  display: flex;
  align-items: center;
  gap: 10px;
}

.tts-label {
  color: #374151;
  font-size: 14px;
}

.voice-select {
  width: 220px;
}

.asset-summary {
  margin-bottom: 12px;
}

.asset-dir {
  font-size: 13px;
  line-height: 1.6;
  color: #1f2937;
  background: #f8fafc;
  border: 1px solid #eef2f7;
  border-radius: 6px;
  padding: 10px 12px;
  word-break: break-all;
}

.asset-tip {
  margin-top: 8px;
  color: #6b7280;
  font-size: 13px;
  line-height: 1.6;
}

.asset-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.summary-item {
  border: 1px solid #eef2f7;
  background: #f8fafc;
  border-radius: 6px;
  padding: 14px;
}

.summary-value {
  color: #1f2937;
  font-size: 24px;
  font-weight: 700;
  line-height: 1.1;
}

.summary-label {
  color: #6b7280;
  font-size: 13px;
  margin-top: 6px;
}

.preconditions {
  margin-bottom: 14px;
}

.step-table {
  width: 100%;
}

.scene-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.scene-item {
  display: flex;
  gap: 10px;
  border: 1px solid #eef2f7;
  border-radius: 6px;
  background: #fff;
  padding: 12px;
}

.scene-no {
  width: 38px;
  height: 38px;
  border-radius: 6px;
  background: #1677ff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  flex-shrink: 0;
}

.scene-body {
  min-width: 0;
  flex: 1;
}

.scene-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  color: #6b7280;
  font-size: 12px;
}

.scene-text {
  color: #1f2937;
  font-size: 14px;
  font-weight: 600;
  line-height: 1.6;
  margin-top: 8px;
  word-break: break-word;
}

.scene-voice {
  color: #6b7280;
  font-size: 13px;
  line-height: 1.6;
  margin-top: 4px;
  word-break: break-word;
}

.json-box {
  margin: 0;
  padding: 14px;
  border-radius: 6px;
  background: #111827;
  color: #e5e7eb;
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 380px;
  overflow: auto;
}

.source-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.source-item {
  border-bottom: 1px solid #eef2f7;
  padding-bottom: 10px;
}

.source-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.source-title {
  color: #1f2937;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 4px;
}

.source-text {
  color: #6b7280;
  font-size: 13px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.muted-text {
  color: #9ca3af;
  font-size: 12px;
}

@media (max-width: 992px) {
  .summary-grid,
  .scene-list {
    grid-template-columns: 1fr;
  }

  .range-row {
    grid-template-columns: 1fr;
  }
}
</style>
