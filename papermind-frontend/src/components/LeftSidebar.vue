<script setup>
import { ref } from 'vue'

const props = defineProps({
  collapsed: Boolean,
  currentFile: Object,
  loading: Boolean,
  loadingStage: String,
  structure: Object,
  history: Array,
  apiBase: String,
  activeView: String
})

const emit = defineEmits([
  'toggle', 
  'file-uploaded', 
  'generate', 
  'clear', 
  'load-history',
  'compare',
  'switch-view',
  'delete-history',
  'clear-history'
])

const isDragging = ref(false)
const fileInput = ref(null)
const searchQuery = ref('')
const searchResults = ref([])
let searchTimeout = null

const handleDragOver = (e) => {
  e.preventDefault()
  isDragging.value = true
}

const handleDragLeave = () => {
  isDragging.value = false
}

const handleDrop = (e) => {
  e.preventDefault()
  isDragging.value = false
  const file = e.dataTransfer.files[0]
  if (file) uploadFile(file)
}

const handleFileSelect = (e) => {
  const file = e.target.files[0]
  if (file) uploadFile(file)
}

const uploadFile = async (file) => {
  if (!file.name.toLowerCase().match(/\.(pdf|md|markdown)$/)) {
    alert('仅支持 PDF 和 Markdown 文件 / Only PDF and Markdown files are supported')
    return
  }

  const formData = new FormData()
  formData.append('file', file)

  try {
    const res = await fetch(`${props.apiBase}/api/upload`, { method: 'POST', body: formData })
    const data = await res.json()
    
    if (!res.ok) throw new Error(data.detail || '上传失败 / Upload failed')
    
    emit('file-uploaded', { name: file.name, tempPath: data.temp_path })
  } catch (e) {
    alert(e.message)
  }
}

const searchNodes = () => {
  if (searchTimeout) clearTimeout(searchTimeout)
  searchTimeout = setTimeout(async () => {
    if (!searchQuery.value.trim()) {
      searchResults.value = []
      return
    }
    
    try {
      const res = await fetch(`${props.apiBase}/api/search?q=${encodeURIComponent(searchQuery.value)}`)
      const data = await res.json()
      searchResults.value = (data.results || []).map(r => ({
        title: r.title,
        page: r.page,
        doc_name: r.doc_name,
        type: r.type
      }))
    } catch (e) {
      searchResults.value = []
    }
  }, 300)
}

const selectSearchResult = async (result) => {
  if (result.doc_name) {
    try {
      const res = await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(result.doc_name)}`)
      const data = await res.json()
      if (data.structure) {
        emit('load-history', { filename: result.doc_name, structure: data.structure })
      }
    } catch (e) {}
  }
  searchQuery.value = ''
  searchResults.value = []
}

const clearSearch = () => {
  searchQuery.value = ''
  searchResults.value = []
}

const formatTime = (iso) => {
  const date = new Date(iso)
  const now = new Date()
  const diff = now - date
  
  if (diff < 60000) return '刚刚 / Just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前 / m ago`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前 / h ago`
  return date.toLocaleDateString()
}

const deleteHistoryEntry = (id) => {
  emit('delete-history', id)
}
</script>

<template>
  <aside class="sidebar" :class="{ collapsed }">
    <div class="sidebar-content" v-if="!collapsed">
      <div class="upload-section">
        <div 
          class="dropzone"
          :class="{ dragging: isDragging, 'has-file': currentFile }"
          @dragover="handleDragOver"
          @dragleave="handleDragLeave"
          @drop="handleDrop"
          @click="fileInput?.click()"
        >
          <input 
            ref="fileInput"
            type="file" 
            accept=".pdf,.md,.markdown"
            @change="handleFileSelect"
            hidden
          />
          
          <template v-if="loading">
            <div class="loading-indicator">
              <div class="spinner"></div>
              <span>{{ loadingStage || '正在阅读文档... / Reading...' }}</span>
            </div>
          </template>
          <template v-else-if="!currentFile">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            <span class="drop-text">拖拽 PDF / Markdown 到此处</span>
            <span class="drop-hint">或点击浏览 / or click to browse</span>
          </template>
          <template v-else>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <polyline points="14,2 14,8 20,8"/>
            </svg>
            <span class="file-name">{{ currentFile.name }}</span>
          </template>
        </div>

        <div class="upload-actions" v-if="currentFile && !loading">
          <button class="btn btn-primary" @click="emit('generate')">生成索引 / Generate</button>
          <button class="btn btn-ghost" @click="emit('clear')">清空 / Clear</button>
        </div>
      </div>

      <div class="search-section">
        <div class="search-box">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
          </svg>
          <input 
            v-model="searchQuery"
            type="text"
            placeholder="搜索节点... / Search..."
            @input="searchNodes"
          />
          <button v-if="searchQuery" class="clear-btn" @click="clearSearch">×</button>
        </div>
        <div v-if="searchResults.length" class="search-results">
          <span class="results-count">找到 {{ searchResults.length }} 个结果</span>
          <div 
            v-for="(item, idx) in searchResults" 
            :key="idx"
            class="result-item"
            @click="selectSearchResult(item)"
          >
            <span class="result-title">{{ item.title }}</span>
            <span class="result-page" v-if="item.doc_name">{{ item.doc_name }}</span>
            <span class="result-page" v-if="item.page">p.{{ item.page }}</span>
          </div>
        </div>
      </div>

      <div class="history-section">
        <div class="section-header">
          <span class="section-title">历史记录 / History</span>
          <button v-if="history.length > 0" class="clear-all" @click="$emit('clear-history')">清空 / Clear</button>
        </div>
        <div class="history-list">
          <div v-if="history.length === 0" class="empty-state">
            <span>暂无历史 / No history</span>
          </div>
          <div 
            v-for="entry in history" 
            :key="entry.id"
            class="history-item"
          >
            <div class="history-info" @click="emit('load-history', entry)">
              <span class="history-name">{{ entry.filename }}</span>
              <span class="history-meta">{{ entry.nodeCount }} 节点 · {{ formatTime(entry.timestamp) }}</span>
            </div>
            <button class="delete-btn" @click.stop="deleteHistoryEntry(entry.id)">×</button>
          </div>
        </div>
      </div>

      <div class="compare-section">
        <button class="compare-btn" @click="$emit('compare')">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <rect x="2" y="3" width="8" height="18" rx="1"/>
            <rect x="14" y="3" width="8" height="18" rx="1"/>
          </svg>
          文档对比 / Compare
        </button>
      </div>
    </div>

    <button class="collapse-btn" @click="emit('toggle')" :title="collapsed ? '展开 / Expand' : '收起 / Collapse'">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <polyline :points="collapsed ? '9 18 15 12 9 6' : '15 18 9 12 15 6'"/>
      </svg>
    </button>
  </aside>
</template>

<style scoped>
.sidebar {
  width: var(--sidebar-width);
  background: var(--bg-sidebar);
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border);
}

.sidebar.collapsed {
  width: var(--sidebar-collapsed);
}

.sidebar-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  padding: 20px;
  scrollbar-width: thin;
  scrollbar-color: var(--border) transparent;
}

.sidebar-content::-webkit-scrollbar {
  width: 6px;
}

.sidebar-content::-webkit-scrollbar-track {
  background: transparent;
}

.sidebar-content::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 3px;
}

.collapse-btn {
  width: 100%;
  padding: 16px;
  background: transparent;
  border: none;
  border-top: 1px solid var(--border);
  color: var(--text-sidebar-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--transition-fast);
}

.collapse-btn:hover {
  background: var(--bg-sidebar-hover);
  color: var(--text-sidebar);
}

.upload-section {
  margin-bottom: 20px;
}

.dropzone {
  border: 1px dashed var(--border);
  border-radius: var(--radius);
  padding: 24px 14px;
  text-align: center;
  cursor: pointer;
  transition: all var(--transition-fast);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.dropzone:hover {
  border-color: var(--accent);
  background: var(--accent-light);
}

.dropzone.dragging {
  border-color: var(--accent);
  border-style: solid;
  background: var(--accent-light);
}

.dropzone.has-file {
  border-style: solid;
  border-color: var(--accent-dark);
  background: var(--accent-light);
  padding: 14px;
}

.dropzone svg {
  color: var(--text-sidebar-muted);
}

.drop-text {
  font-size: 13px;
  color: var(--text-sidebar);
}

.drop-hint {
  font-size: 11px;
  color: var(--text-sidebar-muted);
}

.file-name {
  font-size: 12px;
  color: var(--text-sidebar);
  word-break: break-all;
}

.loading-indicator {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: var(--text-sidebar-muted);
  font-size: 12px;
}

.spinner {
  width: 18px;
  height: 18px;
  border: 1.5px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.upload-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.btn {
  flex: 1;
  padding: 9px 14px;
  border-radius: var(--radius-sm);
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
  border: 1px solid transparent;
}

.btn-primary {
  background: var(--accent-deep);
  color: var(--text-inverse);
  border-color: var(--accent-deep);
}

.btn-primary:hover {
  background: var(--accent-dark);
}

.btn-ghost {
  background: transparent;
  color: var(--text-sidebar-muted);
  border-color: var(--border);
}

.btn-ghost:hover {
  background: var(--bg-sidebar-hover);
  color: var(--text-sidebar);
}

.search-section {
  margin-bottom: 16px;
}

.search-box {
  position: relative;
  display: flex;
  align-items: center;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0;
}

.search-box svg {
  color: var(--text-sidebar-muted);
  margin-bottom: 8px;
}

.search-box input {
  width: 100%;
  padding: 7px 28px 9px 8px;
  font-family: var(--font-sans);
  font-size: 13px;
  background: transparent;
  border: none;
  color: var(--text-sidebar);
  outline: none;
}

.search-box input::placeholder {
  color: var(--text-sidebar-muted);
}

.search-box:focus-within {
  border-color: var(--accent);
}

.clear-btn {
  position: absolute;
  right: 2px;
  background: none;
  border: none;
  color: var(--text-sidebar-muted);
  cursor: pointer;
  font-size: 16px;
}

.search-results {
  margin-top: 10px;
}

.results-count {
  font-size: 11px;
  color: var(--text-sidebar-muted);
  display: block;
  margin-bottom: 6px;
}

.result-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  font-size: 12px;
  color: var(--text-sidebar);
  border-radius: var(--radius-sm);
  cursor: pointer;
  margin-bottom: 3px;
  transition: background var(--transition-fast);
}

.result-item:hover {
  background: var(--bg-sidebar-hover);
}

.result-page {
  color: var(--text-sidebar-muted);
  font-family: var(--font-mono);
  font-size: 10px;
}

.history-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  margin-bottom: 16px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.section-title {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-sidebar-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.clear-all {
  font-size: 11px;
  background: none;
  border: none;
  color: var(--text-sidebar-muted);
  cursor: pointer;
  font-family: var(--font-sans);
}

.clear-all:hover {
  color: var(--accent-dark);
}

.history-list {
  flex: 1;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--border) transparent;
}

.history-list::-webkit-scrollbar {
  width: 6px;
}

.history-list::-webkit-scrollbar-track {
  background: transparent;
}

.history-list::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 3px;
}

.empty-state {
  padding: 24px 0;
  text-align: center;
  color: var(--text-sidebar-muted);
  font-size: 12px;
}

.history-item {
  display: flex;
  align-items: center;
  padding: 10px;
  border-radius: var(--radius);
  margin-bottom: 6px;
  transition: background var(--transition-fast);
}

.history-item:hover {
  background: var(--bg-sidebar-hover);
}

.history-info {
  flex: 1;
  cursor: pointer;
  min-width: 0;
}

.history-name {
  display: block;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-sidebar);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-meta {
  display: block;
  font-size: 10px;
  color: var(--text-sidebar-muted);
  margin-top: 3px;
}

.delete-btn {
  background: none;
  border: none;
  color: var(--text-sidebar-muted);
  cursor: pointer;
  font-size: 16px;
  padding: 4px 6px;
  opacity: 0;
  transition: opacity var(--transition-fast);
}

.history-item:hover .delete-btn {
  opacity: 1;
}

.delete-btn:hover {
  color: #C45A5A;
}

.compare-section {
  margin-top: auto;
  padding-top: 16px;
}

.compare-btn {
  width: 100%;
  padding: 10px 14px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-sidebar-muted);
  font-family: var(--font-sans);
  font-size: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all var(--transition-fast);
}

.compare-btn:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-sidebar);
}
</style>
