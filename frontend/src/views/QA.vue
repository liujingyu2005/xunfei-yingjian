<script setup>
import { ref, nextTick, onBeforeUnmount, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ChatLineRound, Loading, InfoFilled, Delete } from '@element-plus/icons-vue'
import { marked } from 'marked'
import api from '../api'

const question = ref('')
const topK = ref(20)
const topN = ref(3)
const strategy = ref('none')
const loading = ref(false)
const messages = ref([])
const chatBody = ref(null)
const STORAGE_KEY = 'rag_qa_messages_v1'
const REQUEST_TIMEOUT_MS = 180000

const strategies = [
  { label: '默认', value: 'none', desc: '直接使用原始查询检索，速度最快' },
  { label: 'HyDE', desc: '生成假设文档后检索，适合简短模糊查询', value: 'hyde' },
  { label: 'Query Rewrite', desc: '改写查询为检索友好形式，提升召回率', value: 'rewrite' },
  { label: 'MQE 多查询扩展', desc: '生成多个查询变体并行检索，覆盖更广范围', value: 'multi_query' },
]

// 配置 marked
marked.setOptions({ breaks: true, gfm: true })

function normalizeMessage(message) {
  return {
    role: message.role === 'user' ? 'user' : 'assistant',
    content: message.content || '',
    hits: message.hits || [],
    pending: false,
    reasoningTrace: message.reasoningTrace || [],
    reranked: message.reranked,
    strategy: message.strategy || '',
    transformedQuery: message.transformedQuery || '',
    queriesUsed: message.queriesUsed || []
  }
}

function loadMessages() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed.map(normalizeMessage) : []
  } catch (e) {
    console.warn('读取历史对话失败:', e)
    return []
  }
}

function saveMessages() {
  try {
    const stableMessages = messages.value
      .filter(m => m.role === 'user' || m.content || (m.reasoningTrace && m.reasoningTrace.length))
      .map(normalizeMessage)
    localStorage.setItem(STORAGE_KEY, JSON.stringify(stableMessages.slice(-40)))
  } catch (e) {
    console.warn('保存历史对话失败:', e)
  }
}

function getDeleteRange(index) {
  const current = messages.value[index]
  const prev = messages.value[index - 1]
  const next = messages.value[index + 1]
  if (!current) return null
  if (current.role === 'user') {
    if (next && next.role === 'assistant') {
      return { start: index, count: 2 }
    }
    return { start: index, count: 1 }
  }
  if (current.role === 'assistant') {
    if (prev && prev.role === 'user') {
      return { start: index - 1, count: 2 }
    }
    return { start: index, count: 1 }
  }
  return { start: index, count: 1 }
}

async function deleteConversation(index) {
  const current = messages.value[index]
  const prev = messages.value[index - 1]
  const next = messages.value[index + 1]
  if (!current) return
  if (current.pending || prev?.pending || next?.pending) {
    ElMessage.warning('正在生成中的对话暂不支持删除')
    return
  }
  const range = getDeleteRange(index)
  if (!range) return
  try {
    await ElMessageBox.confirm(
      '确定删除这轮历史对话吗？删除后将无法恢复。',
      '删除历史对话',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }
  messages.value.splice(range.start, range.count)
  saveMessages()
  await scrollToBottom()
  ElMessage.success('已删除')
}

onMounted(async () => {
  messages.value = loadMessages()
  window.addEventListener('pagehide', saveMessages)
  await scrollToBottom()
})

onBeforeUnmount(() => {
  saveMessages()
  window.removeEventListener('pagehide', saveMessages)
})

watch(messages, saveMessages, { deep: true })

function renderMarkdown(text) {
  if (!text) return ''
  try {
    return marked.parse(text)
  } catch (e) {
    return text
  }
}

function scorePercent(score) {
  const v = typeof score === 'number' ? score : parseFloat(score)
  if (isNaN(v)) return 0
  // 相似度一般落在 0~1 之间，按百分比展示
  return Math.max(0, Math.min(1, v)) * 100
}

async function scrollToBottom() {
  await nextTick()
  if (chatBody.value) {
    chatBody.value.scrollTop = chatBody.value.scrollHeight
  }
}

async function ask() {
  const q = question.value.trim()
  if (!q) {
    ElMessage.warning('请输入问题')
    return
  }
  if (loading.value) return
  loading.value = true

  const conversationHistory = messages.value
    .filter(m => !m.pending && m.content)
    .map(m => ({
      role: m.role,
      content: m.content
    }))

  messages.value.push({ role: 'user', content: q })

  const placeholder = { 
    role: 'assistant', 
    content: '', 
    hits: [], 
    pending: true,
    reasoningTrace: []
  }
  messages.value.push(placeholder)
  question.value = ''
  saveMessages()
  await scrollToBottom()

  let timeoutId = null
  try {
    const controller = new AbortController()
    timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)
    const response = await fetch('/api/qa-stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      signal: controller.signal,
      body: JSON.stringify({
        query: q,
        top_k: topK.value,
        top_n: topN.value,
        strategy: strategy.value,
        conversation_history: conversationHistory
      })
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.trim()) continue
        try {
          const chunk = JSON.parse(line)
          if (chunk.type === 'trace') {
            placeholder.reasoningTrace.push({
              stage: chunk.stage,
              thought: chunk.thought,
              action: chunk.action,
              observation: chunk.observation
            })
            saveMessages()
            await scrollToBottom()
          } else if (chunk.type === 'finish') {
            placeholder.content = chunk.answer || '（未返回回答）'
            placeholder.hits = chunk.hits || []
            placeholder.reranked = chunk.reranked || false
            placeholder.strategy = chunk.strategy || 'none'
            placeholder.transformedQuery = chunk.transformed_query || ''
            placeholder.queriesUsed = chunk.queries_used || []
            placeholder.pending = false
            saveMessages()
            await scrollToBottom()
          } else if (chunk.type === 'error') {
            throw new Error(chunk.message)
          }
        } catch (e) {
          console.warn('解析流式数据失败:', e)
        }
      }
    }
  } catch (e) {
    console.error('问答失败:', e)
    placeholder.content = e?.name === 'AbortError'
      ? '本次回答超时，请缩小问题范围或稍后重试。'
      : '回答获取失败，请稍后重试。'
    placeholder.pending = false
    saveMessages()
    await scrollToBottom()
  } finally {
    if (timeoutId !== null) {
      window.clearTimeout(timeoutId)
    }
    loading.value = false
  }
}

function onEnter(e) {
  // 回车提交，shift+回车换行
  if (e.shiftKey) return
  e.preventDefault()
  ask()
}
</script>

<template>
  <div class="qa-page">
    <div class="chat-body" ref="chatBody">
      <div v-if="messages.length === 0" class="empty-tip">
        <el-icon :size="48"><ChatLineRound /></el-icon>
        <p>向知识库提问，开始你的问答对话</p>
      </div>

      <div
        v-for="(msg, i) in messages"
        :key="i"
        class="msg-row"
        :class="msg.role === 'user' ? 'msg-user' : 'msg-ai'"
      >
        <div class="avatar">{{ msg.role === 'user' ? '我' : 'AI' }}</div>
        <div class="bubble">
          <div class="bubble-actions" v-if="!msg.pending">
            <el-button text size="small" class="delete-btn" @click="deleteConversation(i)">
              <el-icon><Delete /></el-icon>
              <span>删除</span>
            </el-button>
          </div>
          <template v-if="msg.role === 'user'">
            <div class="text">{{ msg.content }}</div>
          </template>
          <template v-else>
            <div v-if="msg.pending" class="pending">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>正在思考中...</span>
            </div>
            <template v-if="!msg.pending">
              <div v-if="msg.reranked === false && msg.hits.length > 0" class="rerank-tip">
              <el-tag size="small" type="warning" effect="plain">重排模型未加载，使用粗召回结果</el-tag>
              </div>
              <div v-if="msg.strategy && msg.strategy !== 'none'" class="strategy-info">
              <el-tag size="small" type="info" effect="plain">策略: {{ msg.strategy }}</el-tag>
              <div v-if="msg.transformedQuery" class="transformed-query">
                <span class="tq-label">变换查询:</span>
                <span class="tq-text">{{ msg.transformedQuery }}</span>
              </div>
              <div v-if="msg.queriesUsed && msg.queriesUsed.length > 1" class="queries-used">
                <span class="tq-label">查询变体（{{ msg.queriesUsed.length }}个）:</span>
                <ul class="queries-list">
                  <li v-for="(q, qi) in msg.queriesUsed" :key="qi" class="query-item">
                    <span class="query-num">{{ qi + 1 }}.</span>
                    <span class="query-text">{{ q }}</span>
                  </li>
                </ul>
              </div>
              </div>
            </template>
            <details v-if="msg.reasoningTrace && msg.reasoningTrace.length" class="trace-panel">
              <summary class="trace-header">
                <el-icon size="16"><InfoFilled /></el-icon>
                <span class="trace-title">推理过程 / 工具调用（{{ msg.reasoningTrace.length }}步）</span>
                <span class="trace-hint">点击展开</span>
              </summary>
              <div class="trace-steps">
                <div v-for="(step, si) in msg.reasoningTrace" :key="si" class="trace-step" :class="step.stage.toLowerCase().replace(/-/g, '')">
                  <div class="trace-stage-bar" :class="step.stage.toLowerCase().replace(/-/g, '')"></div>
                  <div class="trace-content">
                    <div class="trace-head">
                      <el-tag size="small" :type="step.stage === 'Reflection' ? 'success' : step.stage === 'ReAct' ? 'warning' : 'primary'" effect="plain">
                        {{ step.stage }}
                      </el-tag>
                      <span class="trace-index">Step {{ si + 1 }}</span>
                    </div>
                    <div class="trace-row thought-row">
                      <div class="trace-icon-wrap thought-icon">T</div>
                      <div class="trace-cell">
                        <span class="trace-label">Thought(思考):</span>
                        <span class="trace-text">{{ step.thought }}</span>
                      </div>
                    </div>
                    <div class="trace-row action-row">
                      <div class="trace-icon-wrap action-icon">A</div>
                      <div class="trace-cell">
                        <span class="trace-label">Action(行动):</span>
                        <code class="action-code">{{ step.action }}</code>
                      </div>
                    </div>
                    <div class="trace-row observation-row">
                      <div class="trace-icon-wrap observation-icon">O</div>
                      <div class="trace-cell">
                        <span class="trace-label">Observation(观察):</span>
                        <span class="trace-text">{{ step.observation }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </details>
            <div v-if="!msg.pending" class="markdown-body" v-html="renderMarkdown(msg.content)"></div>
            <el-collapse v-if="!msg.pending && msg.hits && msg.hits.length" class="refs">
              <el-collapse-item :title="`参考来源（${msg.hits.length}）`" name="refs">
                <div v-for="(hit, hi) in msg.hits" :key="hi" class="hit-card">
                  <div class="hit-head">
                    <el-tag size="small" type="info">{{ hit.source || '未知来源' }}</el-tag>
                    <span class="hp" v-if="hit.heading_path">{{ hit.heading_path }}</span>
                    <el-tag size="small" type="success" effect="plain">
                      {{ scorePercent(hit.score).toFixed(1) }}%
                    </el-tag>
                  </div>
                  <div class="hit-text">{{ hit.text }}</div>
                </div>
              </el-collapse-item>
            </el-collapse>
          </template>
        </div>
      </div>
    </div>

    <div class="input-bar">
      <div class="ctrl-panel">
        <div class="ctrl-group">
          <label class="ctrl-label">
            <span class="label-icon">⚙️</span>
            <span>检索策略</span>
          </label>
          <el-select v-model="strategy" size="small" class="ctrl-select">
            <el-option v-for="s in strategies" :key="s.value" :label="s.label" :value="s.value" />
          </el-select>
          <el-tooltip :content="strategies.find(s => s.value === strategy)?.desc" placement="top">
            <el-icon class="ctrl-tip"><InfoFilled /></el-icon>
          </el-tooltip>
        </div>
        <div class="ctrl-divider"></div>
        <div class="ctrl-group">
          <label class="ctrl-label">
            <span>粗召回</span>
          </label>
          <el-input-number v-model="topK" :min="1" :max="200" size="small" controls-position="right" class="ctrl-input-number" />
          <el-tooltip content="向量数据库返回的候选结果数，建议20~100" placement="top">
            <el-icon class="ctrl-tip"><InfoFilled /></el-icon>
          </el-tooltip>
        </div>
        <div class="ctrl-divider"></div>
        <div class="ctrl-group">
          <label class="ctrl-label">
            <span>精排</span>
          </label>
          <el-input-number v-model="topN" :min="1" :max="20" size="small" controls-position="right" class="ctrl-input-number" />
          <el-tooltip content="重排后送入大模型的文档数，建议3~10" placement="top">
            <el-icon class="ctrl-tip"><InfoFilled /></el-icon>
          </el-tooltip>
        </div>
      </div>
      <div class="input-row">
        <el-input
          v-model="question"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 5 }"
          placeholder="输入你的问题，回车发送，Shift+回车换行"
          resize="none"
          @keydown.enter="onEnter"
          :disabled="loading"
          class="question-input"
        />
        <el-button type="primary" :loading="loading" @click="ask" class="send-btn">
          <el-icon><ChatLineRound /></el-icon>
          <span>提问</span>
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.qa-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 60px - 40px);
  background: linear-gradient(180deg, #f0f4f8 0%, #ffffff 100%);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.08);
}

.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 32px;
}

.empty-tip {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
}

.empty-tip p {
  margin-top: 16px;
  font-size: 15px;
  font-weight: 400;
}

.msg-row {
  display: flex;
  margin-bottom: 24px;
  gap: 12px;
}

.msg-user {
  flex-direction: row-reverse;
}

.avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 600;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(59, 130, 246, 0.3);
}

.msg-ai .avatar {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  box-shadow: 0 2px 8px rgba(16, 185, 129, 0.3);
}

.bubble {
  position: relative;
  max-width: 78%;
  background: #ffffff;
  border-radius: 16px;
  padding: 18px 22px;
  white-space: normal;
  word-break: break-word;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
  border: 1px solid #f1f5f9;
}

.msg-user .bubble {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  box-shadow: 0 4px 16px rgba(59, 130, 246, 0.3);
  border: none;
}

.bubble-actions {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 8px;
}

.delete-btn {
  padding: 0;
  height: auto;
  color: #94a3b8;
  font-size: 13px;
}

.msg-user .delete-btn {
  color: rgba(255, 255, 255, 0.88);
}

.delete-btn:hover {
  color: #ef4444;
}

.bubble .text {
  white-space: pre-wrap;
  color: #ffffff;
  font-size: 16px;
  line-height: 1.8;
}

.msg-user .bubble .text {
  color: #ffffff;
}

.pending {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #94a3b8;
  font-size: 16px;
  line-height: 1.8;
}

.rerank-tip {
  margin-bottom: 8px;
}

.strategy-info {
  margin-bottom: 8px;
}

.transformed-query {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 6px;
  font-size: 14px;
  color: #475569;
  background: #f1f5f9;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.tq-label {
  font-weight: 600;
  flex-shrink: 0;
  color: #334155;
}

.tq-text {
  word-break: break-all;
  flex: 1;
}

.queries-used {
  margin-top: 8px;
  background: #f8fafc;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px dashed #cbd5e1;
}

.queries-list {
  margin: 6px 0 0 0;
  padding-left: 0;
  list-style: none;
}

.query-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 6px 0;
  border-bottom: 1px solid #e2e8f0;
  font-size: 14px;
  line-height: 1.5;
}

.query-item:last-child {
  border-bottom: none;
}

.query-num {
  font-weight: 600;
  color: #3b82f6;
  flex-shrink: 0;
  min-width: 24px;
}

.query-text {
  color: #334155;
  word-break: break-word;
}

.refs {
  margin-top: 10px;
  border-top: 1px dashed #ddd;
  padding-top: 6px;
}

.trace-panel {
  margin: 12px 0 16px;
  background: #f8fafc;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  overflow: hidden;
}

.trace-panel summary {
  list-style: none;
}

.trace-panel summary::-webkit-details-marker {
  display: none;
}

.trace-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: #ffffff;
  font-weight: 500;
  font-size: 13px;
  cursor: pointer;
  user-select: none;
}

.trace-title {
  font-size: 13px;
  flex: 1;
}

.trace-hint {
  font-size: 12px;
  opacity: 0.82;
}

.trace-panel[open] .trace-hint {
  display: none;
}

.trace-steps {
  max-height: 360px;
  overflow-y: auto;
}

.trace-step {
  display: flex;
  border-bottom: 1px solid #e2e8f0;
}

.trace-step:last-child {
  border-bottom: none;
}

.trace-stage-bar {
  width: 4px;
  flex-shrink: 0;
}

.trace-step.react .trace-stage-bar {
  background: linear-gradient(180deg, #f59e0b 0%, #d97706 100%);
}

.trace-step.planandsolve .trace-stage-bar {
  background: linear-gradient(180deg, #3b82f6 0%, #1d4ed8 100%);
}

.trace-step.reflection .trace-stage-bar {
  background: linear-gradient(180deg, #10b981 0%, #059669 100%);
}

.trace-content {
  flex: 1;
  padding: 12px 14px;
}

.trace-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.trace-index {
  font-size: 12px;
  color: #64748b;
  font-weight: 500;
}

.trace-row {
  display: flex;
  gap: 10px;
  margin-bottom: 8px;
  align-items: flex-start;
}

.trace-row:last-child {
  margin-bottom: 0;
}

.trace-icon-wrap {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  flex-shrink: 0;
}

.thought-icon {
  background: #eff6ff;
}

.action-icon {
  background: #fef3c7;
}

.observation-icon {
  background: #ecfdf5;
}

.trace-cell {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.trace-label {
  font-size: 12px;
  font-weight: 600;
  color: #475569;
  letter-spacing: 0.5px;
}

.trace-text {
  font-size: 13px;
  line-height: 1.6;
  color: #1e293b;
  word-break: break-word;
}

.action-code {
  font-size: 12px;
  font-family: 'Consolas', 'Monaco', monospace;
  background: #1e293b;
  color: #22d3ee;
  border-radius: 6px;
  padding: 6px 10px;
  white-space: pre-wrap;
  word-break: break-word;
  display: block;
  border: 1px solid #334155;
}

.hit-card {
  border: 1px solid #eee;
  border-radius: 6px;
  padding: 8px 10px;
  margin-bottom: 8px;
  background: #fafafa;
}

.hit-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  flex-wrap: wrap;
}

.hp {
  font-size: 12px;
  color: #6b7280;
}

.hit-text {
  font-size: 13px;
  color: #374151;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.input-bar {
  border-top: 1px solid #e8e8e8;
  padding: 24px 28px;
  background: linear-gradient(180deg, #fafbfc 0%, #ffffff 100%);
}

.ctrl-panel {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 18px 32px;
  margin-bottom: 16px;
  padding: 18px 24px;
  background: #ffffff;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.ctrl-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.ctrl-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #334155;
  white-space: nowrap;
}

.label-icon {
  font-size: 18px;
}

.ctrl-select {
  width: 180px;
  font-size: 16px;
}

.ctrl-select :deep(.el-select__wrapper) {
  min-height: 36px;
  font-size: 16px;
}

.ctrl-input-number {
  width: 128px;
  font-size: 16px;
}

.ctrl-input-number :deep(.el-input__wrapper),
.ctrl-input-number :deep(.el-input__inner) {
  min-height: 36px;
  font-size: 16px;
}

.ctrl-input-number :deep(.el-input-number__decrease),
.ctrl-input-number :deep(.el-input-number__increase) {
  width: 32px;
}

.ctrl-tip {
  font-size: 18px;
  color: #94a3b8;
  cursor: help;
  padding: 4px;
  border-radius: 6px;
  transition: all 0.2s;
}

.ctrl-tip:hover {
  color: #64748b;
  background: #e2e8f0;
}

.ctrl-tip :deep(svg) {
  width: 18px;
  height: 18px;
}

:deep(.el-select-dropdown__item),
:deep(.el-tooltip__trigger) {
  font-size: 15px;
}

.ctrl-divider {
  width: 1px;
  height: 32px;
  background: #e2e8f0;
}

.input-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.question-input {
  flex: 1;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  transition: all 0.2s;
}

.question-input :deep(.el-textarea__inner) {
  min-height: 52px !important;
  padding: 14px 16px;
  font-size: 16px;
  line-height: 1.6;
}

.question-input :deep(.el-textarea__inner::placeholder) {
  color: #64748b;
  font-size: 16px;
}

.question-input:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.question-input:focus-within {
  box-shadow: 0 0 0 2px rgba(22, 119, 255, 0.15), 0 4px 12px rgba(0, 0, 0, 0.08);
}

.send-btn {
  height: 52px;
  padding: 0 28px;
  border-radius: 12px;
  font-weight: 500;
  font-size: 16px;
  box-shadow: 0 4px 12px rgba(22, 119, 255, 0.3);
  transition: all 0.2s;
}

.send-btn:hover:not(:disabled) {
  box-shadow: 0 6px 16px rgba(22, 119, 255, 0.4);
  transform: translateY(-1px);
}

.send-btn:active:not(:disabled) {
  transform: translateY(0);
}

.markdown-body {
  font-size: 16px;
  line-height: 1.8;
  color: #1f2937;
}

.markdown-body :deep(p) {
  margin: 6px 0;
}

.markdown-body :deep(code) {
  background: #f0f0f0;
  padding: 2px 4px;
  border-radius: 3px;
  font-size: 13px;
}

.markdown-body :deep(pre) {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 10px;
  border-radius: 6px;
  overflow-x: auto;
}

.markdown-body :deep(pre code) {
  background: transparent;
  padding: 0;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 20px;
  margin: 6px 0;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  margin: 10px 0 6px;
}
</style>
