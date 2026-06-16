<script setup>
import { ref, nextTick, watch, onMounted, onUnmounted } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'

const props = defineProps({
  structure: Object,
  filename: String,
  apiBase: String,
  model: String,
  apiConfig: Object
})

const emit = defineEmits(['node-select'])

const messages = ref([])
const inputQuery = ref('')
const isLoading = ref(false)
const messagesContainer = ref(null)
const documents = ref([])
const selectedDocs = ref([])
let abortController = null

const historyTotal = ref(0)
const historyLoaded = ref(0)
const HISTORY_PAGE = 30
const isLoadingHistory = ref(false)
const hasMoreHistory = ref(true)

const fetchDocuments = async () => {
  try {
    const res = await fetch(`${props.apiBase}/api/structures`)
    const data = await res.json()
    documents.value = (data.structures || []).map(d => d.name)
    if (props.filename) {
      const current = props.filename.replace(/\.[^/.]+$/, '')
      if (!selectedDocs.value.includes(current)) {
        selectedDocs.value = [current]
      }
    }
  } catch (e) {}
}

const toggleDoc = (name) => {
  const idx = selectedDocs.value.indexOf(name)
  if (idx >= 0) {
    selectedDocs.value.splice(idx, 1)
  } else {
    selectedDocs.value.push(name)
  }
}

const loadHistory = async (reset = false) => {
  if (!selectedDocs.value.length || isLoadingHistory.value) return
  const docName = selectedDocs.value[0]

  if (reset) {
    messages.value = []
    historyLoaded.value = 0
    hasMoreHistory.value = true
  }

  if (!hasMoreHistory.value) return

  isLoadingHistory.value = true
  try {
    const res = await fetch(`${props.apiBase}/api/chat/history/${encodeURIComponent(docName)}?limit=${HISTORY_PAGE}&offset=${historyLoaded.value}`)
    const data = await res.json()
    const newMessages = data.messages || []
    historyTotal.value = data.total || 0

    if (newMessages.length < HISTORY_PAGE) {
      hasMoreHistory.value = false
    }

    if (reset) {
      messages.value = newMessages
    } else {
      messages.value = [...newMessages, ...messages.value]
    }
    historyLoaded.value += newMessages.length
  } catch (e) {}
  isLoadingHistory.value = false
}

const saveHistory = async () => {
  if (!selectedDocs.value.length || !messages.value.length) return
  const docName = selectedDocs.value[0]
  try {
    await fetch(`${props.apiBase}/api/chat/history/${encodeURIComponent(docName)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(messages.value)
    })
  } catch (e) {}
}

const onScroll = () => {
  const el = messagesContainer.value
  if (!el || isLoadingHistory.value || !hasMoreHistory.value) return
  if (el.scrollTop < 100) {
    const prevHeight = el.scrollHeight
    loadHistory().then(() => {
      nextTick(() => {
        el.scrollTop = el.scrollHeight - prevHeight
      })
    })
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

let _scrollTimer = null
const throttledScrollToBottom = () => {
  if (_scrollTimer) return
  _scrollTimer = requestAnimationFrame(() => {
    _scrollTimer = null
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const sendMessage = async () => {
  if (!inputQuery.value.trim() || isLoading.value) return
  if (selectedDocs.value.length === 0) {
    messages.value.push({ role: 'assistant', content: '请先选择至少一篇文档。' })
    return
  }
  
  const userMessage = inputQuery.value.trim()
  inputQuery.value = ''
  
  messages.value.push({
    role: 'user',
    content: userMessage
  })
  
  scrollToBottom()
  
  isLoading.value = true
  
  abortController = new AbortController()
  
  try {
    const docParam = selectedDocs.value.join(',')
    
    const history = messages.value.slice(0, -1).map(m => ({
      role: m.role,
      content: m.content
    }))
    
    const params = new URLSearchParams({
      structure_filename: docParam,
      question: userMessage
    })
    if (props.model) params.set('model', props.model)
    if (props.apiConfig?.apiKey) params.set('api_key', props.apiConfig.apiKey)
    if (props.apiConfig?.baseUrl) params.set('base_url', props.apiConfig.baseUrl)
    
    const res = await fetch(`${props.apiBase}/api/qa/stream?${params}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ history }),
      signal: abortController.signal
    })
    
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '问答失败')
    }
    
    const assistantMsg = { role: 'assistant', content: '' }
    if (selectedDocs.value.length > 1) {
      assistantMsg.content = `*基于文档: ${selectedDocs.value.join(', ')}*\n\n`
    }
    messages.value.push(assistantMsg)
    const msgIndex = messages.value.length - 1
    
    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      messages.value[msgIndex].content += decoder.decode(value, { stream: true })
      throttledScrollToBottom()
    }
  } catch (e) {
    if (e.name !== 'AbortError') {
      messages.value.push({
        role: 'assistant',
        content: `抱歉，出错了：${e.message}`
      })
    }
  } finally {
    isLoading.value = false
    abortController = null
    scrollToBottom()
    saveHistory()
  }
}

const handleKeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

const clearChat = async () => {
  messages.value = []
  if (selectedDocs.value.length) {
    const docName = selectedDocs.value[0]
    try {
      await fetch(`${props.apiBase}/api/chat/history/${encodeURIComponent(docName)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify([])
      })
    } catch (e) {}
  }
}

const _formatCache = new Map()
const formatMessage = (text) => {
  if (!text) return ''
  if (_formatCache.has(text)) return _formatCache.get(text)

  let sanitized = text.replace(/\[img:([^\]]+)\]/g, (match, path) => {
    const safePath = path.replace(/[^a-zA-Z0-9._/\-]/g, '')
    return `<img src="/api/images/${safePath}" class="inline-img" alt="文档图片" />`
  })

  const rawHtml = marked.parse(sanitized)
  const html = DOMPurify.sanitize(rawHtml, {
    ADD_TAGS: ['img'],
    ADD_ATTR: ['src', 'alt', 'class']
  })
  _formatCache.set(text, html)
  return html
}

watch(() => props.structure, () => {
  if (abortController) abortController.abort()
  loadHistory(true)
})

onUnmounted(() => {
  if (abortController) abortController.abort()
  if (_scrollTimer) cancelAnimationFrame(_scrollTimer)
})

watch(() => props.filename, () => {
  if (props.filename) {
    const current = props.filename.replace(/\.[^/.]+$/, '')
    if (!selectedDocs.value.includes(current)) {
      selectedDocs.value = [current]
    }
  }
})

onMounted(() => {
  fetchDocuments().then(() => {
    if (selectedDocs.value.length) {
      loadHistory(true)
    }
  })
})
</script>

<template>
  <div class="chat-panel">
    <div class="chat-header">
      <div class="header-left">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
        </svg>
        <span>AI 问答 / Chat</span>
      </div>
      <button v-if="messages.length > 0" class="clear-btn" @click="clearChat">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <polyline points="3 6 5 6 21 6"/>
          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
        </svg>
        清空 / Clear
      </button>
    </div>

    <div class="doc-selector" v-if="documents.length > 0">
      <span class="selector-label">选择文档:</span>
      <div class="doc-chips">
        <button 
          v-for="doc in documents" 
          :key="doc"
          :class="['doc-chip', { active: selectedDocs.includes(doc) }]"
          @click="toggleDoc(doc)"
        >
          {{ doc }}
        </button>
      </div>
    </div>

    <div class="messages" ref="messagesContainer" @scroll="onScroll">
      <div v-if="documents.length === 0" class="empty-state">
        <div class="empty-icon">
          <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14,2 14,8 20,8"/>
          </svg>
        </div>
        <p class="empty-title">暂无文档</p>
        <p class="empty-subtitle">请先在文档库中索引文档</p>
      </div>

      <div v-else-if="messages.length === 0" class="welcome">
        <div class="welcome-icon">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1">
            <circle cx="12" cy="12" r="10"/>
            <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>
            <line x1="12" y1="17" x2="12.01" y2="17"/>
          </svg>
        </div>
        <h3>有什么想问的？</h3>
        <p>问我关于这篇文档的任何问题</p>
        <div class="suggestions">
          <button @click="inputQuery = '这篇文档的核心观点是什么？'">这篇文档的核心观点是什么？</button>
          <button @click="inputQuery = '总结一下主要结论'">总结一下主要结论</button>
          <button @click="inputQuery = '有哪些关键方法？'">有哪些关键方法？</button>
        </div>
      </div>

      <template v-else>
        <div v-if="isLoadingHistory" class="history-loading">
          <div class="spinner-small"></div>
          <span>加载历史消息...</span>
        </div>
        <div 
          v-for="(msg, idx) in messages" 
          :key="idx"
          :class="['message', msg.role]"
        >
          <div class="message-avatar">
            <svg v-if="msg.role === 'user'" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
              <circle cx="12" cy="7" r="4"/>
            </svg>
            <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <circle cx="12" cy="12" r="10"/>
              <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>
              <line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
          </div>
          <div class="message-content">
            <div class="message-text" v-html="formatMessage(msg.content)"></div>
          </div>
        </div>

        <div v-if="isLoading" class="message assistant">
          <div class="message-avatar">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <circle cx="12" cy="12" r="10"/>
              <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>
              <line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
          </div>
          <div class="message-content">
            <div class="typing-indicator">
              <span></span><span></span><span></span>
            </div>
          </div>
        </div>
      </template>
    </div>

    <div class="input-area">
      <div class="input-wrapper">
        <textarea 
          v-model="inputQuery"
          placeholder="输入你的问题... / Ask a question..."
          @keydown="handleKeydown"
          :disabled="selectedDocs.length === 0 || isLoading"
          rows="1"
        ></textarea>
        <button 
          class="send-btn" 
          @click="sendMessage"
          :disabled="!inputQuery.trim() || selectedDocs.length === 0 || isLoading"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <line x1="22" y1="2" x2="11" y2="13"/>
            <polygon points="22 2 15 22 11 13 2 9 22 2"/>
          </svg>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--bg-primary);
}

.chat-header {
  padding: 16px 24px;
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.doc-selector {
  padding: 10px 24px;
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.selector-label {
  font-size: 12px;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

.doc-chips {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.doc-chip {
  padding: 4px 12px;
  border-radius: 9999px;
  font-size: 12px;
  font-family: var(--font-sans);
  border: 1px solid var(--border);
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.doc-chip:hover {
  border-color: var(--accent);
}

.doc-chip.active {
  background: var(--accent-deep);
  color: var(--text-inverse);
  border-color: var(--accent-deep);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.clear-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 12px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.clear-btn:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  scrollbar-width: thin;
  scrollbar-color: var(--border) transparent;
}

.messages::-webkit-scrollbar {
  width: 6px;
}

.messages::-webkit-scrollbar-track {
  background: transparent;
}

.messages::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 3px;
}

.empty-state, .welcome {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 12px;
}

.empty-icon {
  color: var(--border);
  margin-bottom: 8px;
}

.empty-title {
  font-size: 16px;
  color: var(--text-primary);
}

.empty-subtitle {
  font-size: 13px;
  color: var(--text-tertiary);
}

.welcome-icon {
  color: var(--accent);
  margin-bottom: 8px;
}

.welcome h3 {
  font-size: 20px;
  font-weight: 500;
  color: var(--text-primary);
}

.welcome p {
  font-size: 14px;
  color: var(--text-secondary);
}

.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
  justify-content: center;
}

.suggestions button {
  padding: 10px 16px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.suggestions button:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  max-width: 80%;
}

.message.user {
  margin-left: auto;
  flex-direction: row-reverse;
}

.message-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message.user .message-avatar {
  background: var(--accent-deep);
  color: var(--text-inverse);
}

.message.assistant .message-avatar {
  background: var(--bg-sidebar);
  color: var(--accent-dark);
}

.message-content {
  padding: 14px 18px;
  border-radius: var(--radius-lg);
  font-size: 14px;
  line-height: 1.7;
}

.message.user .message-content {
  background: var(--accent-deep);
  color: var(--text-inverse);
  border-bottom-right-radius: 4px;
}

.message.assistant .message-content {
  background: var(--bg-card);
  color: var(--text-primary);
  border: 1px solid var(--border);
  border-bottom-left-radius: 4px;
}

.message-text ul, .message-text ol {
  margin: 8px 0;
  padding-left: 20px;
}

.message-text li {
  margin-bottom: 4px;
  line-height: 1.6;
}

.message-text pre {
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
  overflow-x: auto;
  margin: 8px 0;
  font-family: var(--font-mono);
  font-size: 13px;
}

.message-text code {
  background: var(--bg-primary);
  padding: 2px 6px;
  border-radius: 3px;
  font-family: var(--font-mono);
  font-size: 13px;
}

.message-text pre code {
  background: none;
  padding: 0;
}

.inline-img {
  max-width: 100%;
  max-height: 300px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  margin: 8px 0;
  cursor: pointer;
  transition: transform var(--transition-fast);
}

.inline-img:hover {
  transform: scale(1.02);
}

.history-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 16px;
  color: var(--text-tertiary);
  font-size: 12px;
}

.spinner-small {
  width: 14px;
  height: 14px;
  border: 1.5px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 4px 0;
}

.typing-indicator span {
  width: 6px;
  height: 6px;
  background: var(--text-tertiary);
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out;
}

.typing-indicator span:nth-child(1) { animation-delay: -0.32s; }
.typing-indicator span:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

.input-area {
  padding: 16px 24px;
  background: var(--bg-sidebar);
  border-top: 1px solid var(--border);
}

.input-wrapper {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 12px 16px;
  transition: border-color var(--transition-fast);
}

.input-wrapper:focus-within {
  border-color: var(--accent);
}

.input-wrapper textarea {
  flex: 1;
  border: none;
  background: transparent;
  font-family: var(--font-sans);
  font-size: 14px;
  color: var(--text-primary);
  resize: none;
  outline: none;
  min-height: 24px;
  max-height: 120px;
  line-height: 1.5;
}

.input-wrapper textarea::placeholder {
  color: var(--text-tertiary);
}

.send-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--accent-deep);
  border: none;
  color: var(--text-inverse);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--transition-fast);
  flex-shrink: 0;
}

.send-btn:hover:not(:disabled) {
  background: var(--accent-dark);
}

.send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
