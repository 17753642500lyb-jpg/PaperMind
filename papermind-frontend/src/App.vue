<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useI18n } from './utils/i18n'
import TopNav from './components/TopNav.vue'
import LeftSidebar from './components/LeftSidebar.vue'
import ChatPanel from './components/ChatPanel.vue'
import TreeView from './components/TreeView.vue'
import RightDetail from './components/RightDetail.vue'
import StatusBar from './components/StatusBar.vue'
import CompareMode from './components/CompareMode.vue'
import DocumentsPage from './components/DocumentsPage.vue'

const API_BASE = ''

const { t, locale: setLocale, getLocale, initLocale } = useI18n()
initLocale()

const currentFile = ref(null)
const currentStructure = ref(null)
const selectedNode = ref(null)
const loading = ref(false)
const loadingStage = ref('')
const error = ref('')
const selectedModel = ref('agnes-2.0-flash')

const leftCollapsed = ref(false)
const rightCollapsed = ref(false)
const compareMode = ref(false)
const compareStructure = ref(null)
const compareFilename = ref('')
const darkMode = ref(false)
const treeDirection = ref('TD')
const zoomLevel = ref(1)
const apiConfig = ref({ apiKey: '', baseUrl: '' })
const currentLocale = ref(getLocale())

const activeView = ref('chat')

const history = ref([])

const handleFileUploaded = (file) => {
  currentFile.value = file
  error.value = ''
}

const handleGenerate = async () => {
  if (!currentFile.value || !currentFile.value.tempPath) return
  loading.value = true
  loadingStage.value = '上传文件中... / Uploading...'
  error.value = ''
  const params = new URLSearchParams({ temp_path: currentFile.value.tempPath })
  try {
    loadingStage.value = '生成索引中... / Generating index...'
    const res = await fetch(`${API_BASE}/api/index?${params}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: selectedModel.value })
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || '索引生成失败')
    currentStructure.value = data.structure
    selectedNode.value = null
    saveToHistory(currentFile.value.name, data.structure)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
    loadingStage.value = ''
  }
}

const handleClear = () => {
  currentFile.value = null
  currentStructure.value = null
  selectedNode.value = null
  error.value = ''
  compareMode.value = false
  compareStructure.value = null
}

const handleNodeSelect = (node) => { selectedNode.value = node }

const handleLoadHistory = (data) => {
  currentFile.value = { name: data.filename, tempPath: '' }
  currentStructure.value = data.structure
  selectedNode.value = null
}

const handleCompare = (data) => {
  compareStructure.value = data.structure
  compareFilename.value = data.filename
  compareMode.value = true
}

const handleExitCompare = () => {
  compareMode.value = false
  compareStructure.value = null
  compareFilename.value = ''
}

const handleLoadDocument = (data) => {
  currentFile.value = { name: data.filename, tempPath: '' }
  currentStructure.value = data.structure
  selectedNode.value = null
  activeView.value = 'chat'
  saveToHistory(data.filename, data.structure)
}

const exportChat = () => {
  const chatPanel = document.querySelector('.chat-panel')
  if (!chatPanel) return
  let md = `# 对话记录 - ${currentFile.value?.name || 'document'}\n\n`
  md += `导出时间: ${new Date().toLocaleString()}\n\n---\n\n`
  chatPanel.querySelectorAll('.message').forEach(el => {
    const isUser = el.classList.contains('user')
    const content = el.querySelector('.message-text')?.textContent || ''
    md += isUser ? `**用户:** ${content}\n\n` : `**AI:** ${content}\n\n`
  })
  const blob = new Blob([md], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `chat_${currentFile.value?.name || 'document'}_${Date.now()}.md`
  a.click()
  URL.revokeObjectURL(url)
}

const handleKeydown = (e) => {
  if (e.ctrlKey && e.key === 'k') { e.preventDefault(); document.querySelector('.search-box input')?.focus() }
  if (e.ctrlKey && e.key === 'd') { e.preventDefault(); toggleDarkMode() }
  if (e.key === 'Escape') {
    if (compareMode.value) handleExitCompare()
    else if (!leftCollapsed.value) leftCollapsed.value = true
    else if (!rightCollapsed.value) rightCollapsed.value = true
  }
}

const handleDeleteHistory = (id) => {
  const entry = history.value.find(h => h.id === id)
  if (entry) { try { localStorage.removeItem(`papermind_${entry.filename}`) } catch (e) {} }
  history.value = history.value.filter(h => h.id !== id)
  try { localStorage.setItem('papermind_history', JSON.stringify(history.value)) } catch (e) {}
}

const handleClearHistory = () => {
  history.value.forEach(h => { try { localStorage.removeItem(`papermind_${h.filename}`) } catch (e) {} })
  history.value = []
  try { localStorage.removeItem('papermind_history') } catch (e) {}
}

const saveToHistory = (filename, structure) => {
  const entry = { id: Date.now(), filename, timestamp: new Date().toISOString(), nodeCount: countNodes(structure) }
  history.value = [entry, ...history.value.filter(h => h.filename !== filename)].slice(0, 20)
  try {
    localStorage.setItem('papermind_history', JSON.stringify(history.value))
    localStorage.setItem(`papermind_${filename}`, JSON.stringify(structure))
  } catch (e) {}
}

const countNodes = (node) => {
  let count = 1
  if (node.nodes) node.nodes.forEach(n => count += countNodes(n))
  return count
}

const toggleDarkMode = () => {
  darkMode.value = !darkMode.value
  document.documentElement.setAttribute('data-theme', darkMode.value ? 'dark' : 'light')
  try { localStorage.setItem('papermind_dark_mode', darkMode.value) } catch (e) {}
}

const handleApiConfig = (config) => { apiConfig.value = config }

const toggleLocale = () => {
  const newLocale = currentLocale.value === 'zh' ? 'en' : 'zh'
  currentLocale.value = newLocale
  setLocale(newLocale)
}

const exportJSON = () => {
  if (!currentStructure.value) return
  const data = JSON.stringify(currentStructure.value, null, 2)
  const blob = new Blob([data], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = `${currentFile.value?.name || 'document'}_structure.json`; a.click()
  URL.revokeObjectURL(url)
}

const exportMarkdown = () => {
  if (!currentStructure.value) return
  const md = generateMarkdown(currentStructure.value)
  const blob = new Blob([md], { type: 'text/markdown' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = `${currentFile.value?.name || 'document'}_structure.md`; a.click()
  URL.revokeObjectURL(url)
}

const generateMarkdown = (node, level = 0) => {
  let md = ''
  const indent = '#'.repeat(Math.min(level + 1, 6))
  md += `${indent} ${node.title || 'Root'}\n\n`
  if (node.summary) md += `${node.summary}\n\n`
  if (node.start_index) md += `*Pages: ${node.start_index} - ${node.end_index}*\n\n`
  if (node.nodes) node.nodes.forEach(child => { md += generateMarkdown(child, level + 1) })
  return md
}

onMounted(async () => {
  try {
    const savedDark = localStorage.getItem('papermind_dark_mode')
    if (savedDark === 'true') {
      darkMode.value = true
      document.documentElement.setAttribute('data-theme', 'dark')
    }
  } catch (e) {}

  try {
    const savedConfig = localStorage.getItem('papermind_api_config')
    if (savedConfig) {
      const config = JSON.parse(savedConfig)
      apiConfig.value = { apiKey: config.apiKey || '', baseUrl: config.baseUrl || '' }
      if (config.model) {
        selectedModel.value = config.model
      }
    }
  } catch (e) {}

  try {
    const saved = localStorage.getItem('papermind_history')
    if (saved) {
      history.value = JSON.parse(saved)
      if (history.value.length > 0) {
        const latest = history.value[0]
        const structData = localStorage.getItem(`papermind_${latest.filename}`)
        if (structData) {
          currentFile.value = { name: latest.filename, tempPath: '' }
          currentStructure.value = JSON.parse(structData)
          return
        }
      }
    }
  } catch (e) {}
  
  try {
    const res = await fetch(`${API_BASE}/api/structures`)
    const data = await res.json()
    if (data.structures && data.structures.length > 0) {
      const latest = data.structures[0]
      const sRes = await fetch(`${API_BASE}/api/structure/${encodeURIComponent(latest.name)}`)
      const sData = await sRes.json()
      if (sData.structure) {
        currentFile.value = { name: latest.name + '.pdf', tempPath: '' }
        currentStructure.value = sData.structure
        saveToHistory(latest.name + '.pdf', sData.structure)
      }
    }
  } catch (e) {}
  
  document.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  document.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <div class="app" :class="{ 'dark-mode': darkMode }">
    <TopNav 
      :filename="currentFile?.name"
      :selected-model="selectedModel"
      :compare-mode="compareMode"
      :dark-mode="darkMode"
      :active-view="activeView"
      :locale="currentLocale"
      @toggle-sidebar="leftCollapsed = !leftCollapsed"
      @toggle-detail="rightCollapsed = !rightCollapsed"
      @toggle-dark="toggleDarkMode"
      @toggle-locale="toggleLocale"
      @update-model="selectedModel = $event"
      @update-api-config="handleApiConfig"
      @export-json="exportJSON"
      @export-markdown="exportMarkdown"
      @export-chat="exportChat"
      @switch-view="activeView = $event"
    />

    <div class="layout">
      <LeftSidebar 
        :collapsed="leftCollapsed"
        :current-file="currentFile"
        :loading="loading"
        :loading-stage="loadingStage"
        :structure="currentStructure"
        :history="history"
        :api-base="API_BASE"
        :active-view="activeView"
        @toggle="leftCollapsed = !leftCollapsed"
        @file-uploaded="handleFileUploaded"
        @generate="handleGenerate"
        @clear="handleClear"
        @load-history="handleLoadHistory"
        @compare="handleCompare"
        @switch-view="activeView = $event"
        @delete-history="handleDeleteHistory"
        @clear-history="handleClearHistory"
      />

      <main class="main-area">
        <CompareMode v-if="compareMode"
          :current-structure="currentStructure" :current-filename="currentFile?.name"
          :compare-structure="compareStructure" :compare-filename="compareFilename"
          :loading="loading" :api-base="API_BASE"
          @exit="handleExitCompare" @node-select="handleNodeSelect" />
        <DocumentsPage v-else-if="activeView === 'documents'"
          :api-base="API_BASE" :current-file="currentFile" :api-config="apiConfig"
          @load-document="handleLoadDocument" />
        <ChatPanel v-else-if="activeView === 'chat'"
          :structure="currentStructure" :filename="currentFile?.name"
          :api-base="API_BASE" :model="selectedModel" :api-config="apiConfig"
          @node-select="handleNodeSelect" />
        <TreeView v-else
          :structure="currentStructure" :loading="loading" :loading-stage="loadingStage"
          :api-base="API_BASE" :direction="treeDirection" :zoom-level="zoomLevel"
          :selected-node="selectedNode"
          @node-select="handleNodeSelect" @zoom-change="zoomLevel = $event"
          @direction-change="treeDirection = $event" />
      </main>

      <RightDetail 
        :collapsed="rightCollapsed"
        :node="selectedNode"
        :api-base="API_BASE"
        @toggle="rightCollapsed = !rightCollapsed"
      />
    </div>

    <StatusBar 
      :structure="currentStructure" :zoom-level="zoomLevel"
      :model="selectedModel" :api-base="API_BASE"
    />
  </div>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500&family=DM+Serif+Display&family=Inter:wght@400;500&family=JetBrains+Mono:wght@400&display=swap');

:root {
  --bg-primary: #F5F0E8;
  --bg-secondary: #FFFFFF;
  --bg-sidebar: #EAE5DC;
  --bg-sidebar-hover: #DDD7CC;
  --bg-card: #FFFFFF;
  --text-primary: #1A1814;
  --text-secondary: #6B6560;
  --text-tertiary: #9A9590;
  --text-inverse: #FFFFFF;
  --text-sidebar: #1A1814;
  --text-sidebar-muted: #8A8580;
  --accent: #D4A27A;
  --accent-hover: #C4926A;
  --accent-light: #FBF6EE;
  --accent-dark: #8B6B47;
  --accent-deep: #5C4A32;
  --border: rgba(0, 0, 0, 0.08);
  --border-light: rgba(0, 0, 0, 0.04);
  --shadow-sm: 0 1px 2px rgba(26, 24, 20, 0.04);
  --shadow: 0 1px 3px rgba(26, 24, 20, 0.06);
  --shadow-md: 0 4px 16px rgba(26, 24, 20, 0.06);
  --radius: 8px;
  --radius-sm: 6px;
  --radius-lg: 12px;
  --sidebar-width: 340px;
  --sidebar-collapsed: 48px;
  --detail-width: 340px;
  --detail-collapsed: 40px;
  --nav-height: 56px;
  --status-height: 36px;
  --transition: 400ms ease-out;
  --transition-fast: 250ms cubic-bezier(0.25, 0.1, 0.25, 1);
  --font-sans: 'DM Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Noto Sans SC', sans-serif;
  --font-serif: 'DM Serif Display', Georgia, serif;
  --font-mono: 'JetBrains Mono', ui-monospace, monospace;
}

.dark-mode {
  --bg-primary: #1C1917;
  --bg-secondary: #2C2820;
  --bg-sidebar: #242018;
  --bg-sidebar-hover: #302C24;
  --bg-card: #2C2820;
  --text-primary: #F0EBE3;
  --text-secondary: #A8A29E;
  --text-tertiary: #78716C;
  --text-inverse: #1A1814;
  --text-sidebar: #F0EBE3;
  --text-sidebar-muted: #78716C;
  --accent: #E8B98A;
  --accent-hover: #D4A27A;
  --accent-light: #3D352A;
  --accent-dark: #E8B98A;
  --accent-deep: #C4926A;
  --border: rgba(240, 235, 227, 0.1);
  --border-light: rgba(240, 235, 227, 0.05);
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.2);
  --shadow: 0 1px 3px rgba(0, 0, 0, 0.25);
  --shadow-md: 0 4px 16px rgba(0, 0, 0, 0.3);
}

*, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }

body {
  font-family: var(--font-sans);
  background: var(--bg-primary);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
  line-height: 1.8;
  font-size: 14px;
}

.app {
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.layout {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.main-area {
  flex: 1;
  overflow: hidden;
  background: var(--bg-primary);
  min-width: 0;
}
</style>
