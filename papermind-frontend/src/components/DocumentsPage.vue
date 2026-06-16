<script setup>
import { ref, onMounted } from 'vue'
import { getCached, setCache } from '../utils/cache'

const props = defineProps({
  apiBase: String,
  currentFile: Object,
  apiConfig: Object
})

const emit = defineEmits(['load-document'])

const documents = ref([])
const loading = ref(false)
const selectedDoc = ref(null)
const docDetail = ref(null)
const detailLoading = ref(false)
const generatingSummary = ref({})
const generatingKeywords = ref({})
const selectionMode = ref(false)
const selectedDocs = ref(new Set())

const fetchDocuments = async () => {
  loading.value = true
  try {
    const res = await fetch(`${props.apiBase}/api/structures`)
    const data = await res.json()
    const items = data.structures || []

    documents.value = items.map(item => ({
      name: item.name,
      nodeCount: item.nodeCount || 0,
      size: item.size,
      time: item.time,
      summary: null,
      keywords: []
    }))

    // Fetch metadata with concurrency limit (3 at a time)
    const CONCURRENCY = 3
    const queue = [...documents.value]
    const workers = Array.from({ length: Math.min(CONCURRENCY, queue.length) }, async () => {
      while (queue.length) {
        const doc = queue.shift()
        await fetchDocMeta(doc)
      }
    })
    await Promise.all(workers)
  } catch (e) {
    documents.value = []
  } finally {
    loading.value = false
  }
}

const fetchDocMeta = async (doc) => {
  try {
    const name = doc.name.replace(/\.[^/.]+$/, '')
    const cacheKey = `doc_meta_${name}`
    const cached = getCached(cacheKey)
    if (cached) {
      doc.summary = cached.summary
      doc.keywords = cached.keywords
      return
    }

    const [summaryRes, keywordsRes] = await Promise.all([
      fetch(`${props.apiBase}/api/summary?structure_filename=${encodeURIComponent(name)}&granularity=one_line`, {
        method: 'POST'
      }).catch(() => null),
      fetch(`${props.apiBase}/api/keywords?structure_filename=${encodeURIComponent(name)}`, {
        method: 'POST'
      }).catch(() => null)
    ])

    let summary = null
    let keywords = []

    if (summaryRes && summaryRes.ok) {
      const sData = await summaryRes.json()
      summary = sData.summary || null
    }
    if (keywordsRes && keywordsRes.ok) {
      const kData = await keywordsRes.json()
      keywords = kData.keywords || []
    }

    doc.summary = summary
    doc.keywords = keywords
    setCache(cacheKey, { summary, keywords })
  } catch (e) {}
}

const loadDocument = async (doc) => {
  try {
    const name = doc.name.replace(/\.[^/.]+$/, '')
    const res = await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(name)}`)
    const data = await res.json()
    if (data.structure) {
      emit('load-document', { filename: doc.name, structure: data.structure })
    }
  } catch (e) {}
}

const deleteDocument = async (doc) => {
  if (!confirm(`确认删除文档 "${doc.name}"？此操作不可恢复。`)) return
  try {
    const res = await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(doc.name)}`, { method: 'DELETE' })
    if (res.ok) {
      documents.value = documents.value.filter(d => d.name !== doc.name)
      if (selectedDoc.value?.name === doc.name) {
        selectedDoc.value = null
        docDetail.value = null
      }
    } else {
      alert('删除失败 / Delete failed')
    }
  } catch (e) {
    alert('删除失败 / Delete failed')
  }
}

const reindexDocument = async (doc) => {
  if (!confirm(`确认重新索引文档 "${doc.name}"？`)) return
  doc.reindexing = true
  try {
    const res = await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(doc.name)}/reindex`, { method: 'POST' })
    if (res.ok) {
      doc.summary = null
      doc.keywords = []
      await fetchDocMeta(doc)
    }
  } catch (e) {} finally {
    doc.reindexing = false
  }
}

const toggleSelectionMode = () => {
  selectionMode.value = !selectionMode.value
  if (!selectionMode.value) selectedDocs.value.clear()
}

const toggleDocSelection = (doc) => {
  if (selectedDocs.value.has(doc.name)) {
    selectedDocs.value.delete(doc.name)
  } else {
    selectedDocs.value.add(doc.name)
  }
}

const selectAllDocs = () => {
  if (selectedDocs.value.size === documents.value.length) {
    selectedDocs.value.clear()
  } else {
    documents.value.forEach(d => selectedDocs.value.add(d.name))
  }
}

const batchDelete = async () => {
  if (!selectedDocs.value.size) return
  if (!confirm(`确认删除 ${selectedDocs.value.size} 个文档？此操作不可恢复。`)) return
  
  for (const name of selectedDocs.value) {
    try {
      await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(name)}`, { method: 'DELETE' })
    } catch (e) {}
  }
  
  documents.value = documents.value.filter(d => !selectedDocs.value.has(d.name))
  selectedDocs.value.clear()
  selectionMode.value = false
}

const batchReindex = async () => {
  if (!selectedDocs.value.size) return
  if (!confirm(`确认重新索引 ${selectedDocs.value.size} 个文档？`)) return
  
  for (const name of selectedDocs.value) {
    const doc = documents.value.find(d => d.name === name)
    if (doc) {
      doc.reindexing = true
      try {
        await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(name)}/reindex`, { method: 'POST' })
        doc.summary = null
        doc.keywords = []
        await fetchDocMeta(doc)
      } catch (e) {} finally {
        doc.reindexing = false
      }
    }
  }
}

const selectDoc = async (doc) => {
  if (selectedDoc.value?.name === doc.name) {
    selectedDoc.value = null
    docDetail.value = null
    return
  }
  selectedDoc.value = doc
  detailLoading.value = true
  try {
    const name = doc.name.replace(/\.[^/.]+$/, '')
    const res = await fetch(`${props.apiBase}/api/structure/${encodeURIComponent(name)}`)
    const data = await res.json()
    docDetail.value = {
      preview: data.preview || '暂无预览',
      summary: doc.summary,
      keywords: doc.keywords
    }
  } catch (e) {
    docDetail.value = { preview: '加载失败', summary: null, keywords: [] }
  }
  detailLoading.value = false
}

const generateSummary = async (doc, granularity = 'paragraph') => {
  generatingSummary.value[doc.name] = true
  try {
    const name = doc.name.replace(/\.[^/.]+$/, '')
    const params = new URLSearchParams({
      structure_filename: name,
      granularity
    })
    if (props.apiConfig?.apiKey) params.set('api_key', props.apiConfig.apiKey)
    if (props.apiConfig?.baseUrl) params.set('base_url', props.apiConfig.baseUrl)

    const res = await fetch(`${props.apiBase}/api/summary?${params}`, { method: 'POST' })
    if (res.ok) {
      const data = await res.json()
      doc.summary = data.summary
      if (selectedDoc.value?.name === doc.name && docDetail.value) {
        docDetail.value.summary = data.summary
      }
    }
  } catch (e) {}
  generatingSummary.value[doc.name] = false
}

const generateKeywords = async (doc) => {
  generatingKeywords.value[doc.name] = true
  try {
    const name = doc.name.replace(/\.[^/.]+$/, '')
    const params = new URLSearchParams({ structure_filename: name })
    if (props.apiConfig?.apiKey) params.set('api_key', props.apiConfig.apiKey)
    if (props.apiConfig?.baseUrl) params.set('base_url', props.apiConfig.baseUrl)

    const res = await fetch(`${props.apiBase}/api/keywords?${params}`, { method: 'POST' })
    if (res.ok) {
      const data = await res.json()
      doc.keywords = data.keywords || []
      if (selectedDoc.value?.name === doc.name && docDetail.value) {
        docDetail.value.keywords = doc.keywords
      }
    }
  } catch (e) {}
  generatingKeywords.value[doc.name] = false
}

const getWeightColor = (weight) => {
  if (weight >= 0.8) return 'var(--accent-deep)'
  if (weight >= 0.6) return 'var(--accent-dark)'
  if (weight >= 0.4) return 'var(--accent)'
  return 'var(--text-tertiary)'
}

onMounted(() => {
  fetchDocuments()
})
</script>

<template>
  <div class="documents-page">
    <div class="page-header">
      <div class="header-left">
        <h2>文档库 / Documents</h2>
        <span class="doc-count">{{ documents.length }} 个文档</span>
      </div>
      <div class="header-actions">
        <template v-if="selectionMode">
          <span class="selected-count" v-if="selectedDocs.size > 0">已选 {{ selectedDocs.size }} 个</span>
          <button class="action-btn" @click="selectAllDocs">
            {{ selectedDocs.size === documents.length ? '取消全选' : '全选' }}
          </button>
          <button class="action-btn danger" @click="batchDelete" :disabled="!selectedDocs.size">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="3 6 5 6 21 6"/>
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
            </svg>
            删除
          </button>
          <button class="action-btn" @click="batchReindex" :disabled="!selectedDocs.size">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M23 4v6h-6"/><path d="M1 20v-6h6"/>
              <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
            </svg>
            重新索引
          </button>
          <button class="action-btn" @click="toggleSelectionMode">取消</button>
        </template>
        <template v-else>
          <button class="action-btn" @click="toggleSelectionMode">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="9 11 12 14 22 4"/>
              <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>
            </svg>
            批量操作
          </button>
          <button class="refresh-btn" @click="fetchDocuments" :disabled="loading">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" :class="{ spinning: loading }">
              <path d="M23 4v6h-6"/><path d="M1 20v-6h6"/>
              <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
            </svg>
            刷新
          </button>
        </template>
      </div>
    </div>

    <div v-if="loading && documents.length === 0" class="loading-state">
      <div class="spinner-large"></div>
      <p>加载中... / Loading...</p>
    </div>

    <div v-else-if="documents.length === 0" class="empty-state">
      <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
        <polyline points="14,2 14,8 20,8"/>
      </svg>
      <p>暂无文档 / No documents</p>
      <p class="hint">上传并索引文档后将在此显示</p>
    </div>

    <div v-else class="content-area">
      <div class="doc-grid">
        <div 
          v-for="doc in documents" 
          :key="doc.name"
          class="doc-card"
          :class="{ active: selectedDoc?.name === doc.name, selected: selectedDocs.has(doc.name) }"
          @click="selectionMode ? toggleDocSelection(doc) : selectDoc(doc)"
        >
          <input 
            v-if="selectionMode" 
            type="checkbox" 
            class="doc-checkbox"
            :checked="selectedDocs.has(doc.name)"
            @click.stop="toggleDocSelection(doc)"
          />
          <div class="card-icon">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <polyline points="14,2 14,8 20,8"/>
              <line x1="16" y1="13" x2="8" y2="13"/>
              <line x1="16" y1="17" x2="8" y2="17"/>
            </svg>
          </div>
          <div class="card-info">
            <h3 class="card-title">{{ doc.name }}</h3>
            <p class="card-meta">{{ doc.nodeCount }} 节点 · {{ doc.size }} KB · {{ doc.time }}</p>
            <p v-if="doc.summary" class="card-summary">{{ doc.summary }}</p>
            <div v-if="doc.keywords.length > 0" class="card-keywords">
              <span 
                v-for="(kw, idx) in doc.keywords.slice(0, 5)" 
                :key="idx"
                class="keyword-tag-sm"
                :style="{ color: getWeightColor(kw.weight) }"
              >{{ kw.text }}</span>
            </div>
          </div>
          <div class="card-actions">
            <button class="action-btn primary" @click.stop="loadDocument(doc)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
              </svg>
              问答
            </button>
            <button class="action-btn" @click.stop="reindexDocument(doc)" :disabled="doc.reindexing">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" :class="{ spinning: doc.reindexing }">
                <path d="M23 4v6h-6"/><path d="M1 20v-6h6"/>
                <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
              </svg>
              {{ doc.reindexing ? '索引中...' : '重新索引' }}
            </button>
            <button class="action-btn danger" @click.stop="deleteDocument(doc)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6"/>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
              </svg>
              删除
            </button>
          </div>
        </div>
      </div>

      <div v-if="selectedDoc" class="detail-panel">
        <div class="detail-header">
          <h3>{{ selectedDoc.name }}</h3>
          <button class="close-btn" @click="selectedDoc = null; docDetail = null">&times;</button>
        </div>

        <div v-if="detailLoading" class="detail-loading">
          <div class="spinner-small"></div>
          <span>加载中...</span>
        </div>

        <div v-else-if="docDetail" class="detail-content">
          <div class="detail-section">
            <div class="section-header">
              <h4>文档摘要</h4>
              <button class="gen-btn" @click="generateSummary(selectedDoc)" :disabled="generatingSummary[selectedDoc.name]">
                {{ generatingSummary[selectedDoc.name] ? '生成中...' : (docDetail.summary ? '重新生成' : '生成摘要') }}
              </button>
            </div>
            <p v-if="docDetail.summary" class="summary-text">{{ docDetail.summary }}</p>
            <p v-else class="no-data">暂无摘要，点击上方按钮生成</p>
          </div>

          <div class="detail-section">
            <div class="section-header">
              <h4>关键词</h4>
              <button class="gen-btn" @click="generateKeywords(selectedDoc)" :disabled="generatingKeywords[selectedDoc.name]">
                {{ generatingKeywords[selectedDoc.name] ? '提取中...' : (docDetail.keywords.length ? '重新提取' : '提取关键词') }}
              </button>
            </div>
            <div v-if="docDetail.keywords.length > 0" class="keywords-cloud">
              <span 
                v-for="(kw, idx) in docDetail.keywords" 
                :key="idx"
                class="keyword-tag"
                :style="{ 
                  fontSize: `${11 + kw.weight * 6}px`,
                  color: getWeightColor(kw.weight)
                }"
              >{{ kw.text }}</span>
            </div>
            <p v-else class="no-data">暂无关键词，点击上方按钮提取</p>
          </div>

          <div class="detail-section">
            <div class="section-header">
              <h4>内容预览</h4>
            </div>
            <p class="preview-text">{{ docDetail.preview }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.documents-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 32px;
  overflow: hidden;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 28px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.header-left h2 {
  font-size: 22px;
  font-weight: 500;
  color: var(--text-primary);
  font-family: var(--font-serif);
}

.doc-count {
  font-size: 13px;
  color: var(--text-tertiary);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.selected-count {
  font-size: 12px;
  color: var(--accent-dark);
  font-weight: 500;
}

.action-btn {
  display: flex;
  align-items: center;
  gap: 4px;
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

.action-btn:hover:not(:disabled) {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.action-btn.danger:hover:not(:disabled) {
  background: #FEE2E2;
  border-color: #FECACA;
  color: #991B1B;
}

.doc-checkbox {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 18px;
  height: 18px;
  accent-color: var(--accent);
  cursor: pointer;
  z-index: 5;
}

.doc-card.selected {
  border-color: var(--accent);
  background: var(--accent-light);
}

.refresh-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.refresh-btn:hover:not(:disabled) {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.refresh-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loading-state, .empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: var(--text-tertiary);
}

.spinner-large {
  width: 32px;
  height: 32px;
  border: 2px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.empty-state svg {
  color: var(--border);
  margin-bottom: 8px;
}

.empty-state p {
  font-size: 15px;
}

.hint {
  font-size: 13px;
  color: var(--text-tertiary);
}

.content-area {
  flex: 1;
  display: flex;
  gap: 24px;
  overflow: hidden;
}

.doc-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
  align-content: start;
  overflow-y: auto;
  padding-right: 8px;
}

.doc-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 20px;
  cursor: pointer;
  transition: all var(--transition-fast);
  display: flex;
  flex-direction: column;
  gap: 12px;
  position: relative;
}

.doc-card:hover {
  border-color: var(--accent);
  box-shadow: var(--shadow);
}

.doc-card.active {
  border-color: var(--accent);
  background: var(--accent-light);
}

.card-icon {
  color: var(--accent-dark);
}

.card-info {
  flex: 1;
  min-width: 0;
}

.card-title {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  margin-bottom: 4px;
  word-break: break-all;
  line-height: 1.4;
}

.card-meta {
  font-size: 11px;
  color: var(--text-tertiary);
  font-family: var(--font-mono);
}

.card-summary {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 8px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-keywords {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 8px;
}

.keyword-tag-sm {
  font-size: 10px;
  padding: 2px 8px;
  background: var(--bg-primary);
  border-radius: 9999px;
  font-family: var(--font-sans);
}

.card-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.action-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 11px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.action-btn:hover:not(:disabled) {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.action-btn.primary {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
  color: var(--text-inverse);
}

.action-btn.primary:hover {
  background: var(--accent-dark);
}

.action-btn.danger:hover {
  background: #FEE2E2;
  border-color: #FECACA;
  color: #991B1B;
}

.detail-panel {
  width: 360px;
  flex-shrink: 0;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.detail-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}

.detail-header h3 {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  word-break: break-all;
  flex: 1;
  margin-right: 8px;
}

.close-btn {
  background: none;
  border: none;
  font-size: 20px;
  color: var(--text-tertiary);
  cursor: pointer;
  padding: 4px;
  line-height: 1;
}

.close-btn:hover {
  color: var(--text-primary);
}

.detail-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 40px;
  color: var(--text-tertiary);
  font-size: 13px;
}

.spinner-small {
  width: 14px;
  height: 14px;
  border: 1.5px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.detail-content {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}

.detail-section {
  margin-bottom: 20px;
}

.detail-section .section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.detail-section h4 {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.gen-btn {
  padding: 4px 10px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 11px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.gen-btn:hover:not(:disabled) {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--accent-dark);
}

.gen-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.summary-text {
  font-size: 13px;
  line-height: 1.8;
  color: var(--text-primary);
}

.preview-text {
  font-size: 12px;
  line-height: 1.7;
  color: var(--text-secondary);
  white-space: pre-wrap;
}

.no-data {
  font-size: 12px;
  color: var(--text-tertiary);
  font-style: italic;
}

.keywords-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.keyword-tag {
  padding: 4px 10px;
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: 9999px;
  font-family: var(--font-sans);
}
</style>
