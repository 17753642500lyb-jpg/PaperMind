<script setup>
import { ref, onMounted } from 'vue'

const props = defineProps({
  filename: String,
  selectedModel: String,
  compareMode: Boolean,
  darkMode: Boolean,
  activeView: String,
  locale: { type: String, default: 'zh' }
})

const emit = defineEmits([
  'toggle-sidebar', 
  'toggle-detail', 
  'toggle-dark', 
  'toggle-locale',
  'update-model',
  'update-api-config',
  'export-json',
  'export-markdown',
  'export-chat',
  'switch-view'
])

const showExportMenu = ref(false)
const showConfigModal = ref(false)
const isTesting = ref(false)
const testResult = ref(null)

const providers = ref({})
const selectedProvider = ref('agnes')
const selectedModelName = ref('agnes-2.0-flash')
const customModel = ref('')
const useCustomModel = ref(false)
const apiKey = ref('')
const baseUrl = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/api/providers')
    const data = await res.json()
    providers.value = data.providers || {}
  } catch (e) {}

  const saved = localStorage.getItem('papermind_api_config')
  if (saved) {
    try {
      const config = JSON.parse(saved)
      selectedProvider.value = config.provider || 'agnes'
      if (config.useCustomModel) {
        useCustomModel.value = true
        customModel.value = config.model || ''
      } else {
        selectedModelName.value = config.modelName || 'agnes-2.0-flash'
      }
      apiKey.value = config.apiKey || ''
      baseUrl.value = config.baseUrl || ''
    } catch (e) {}
  }
})

const currentModels = () => {
  const p = providers.value[selectedProvider.value]
  return p?.models || []
}

const currentBaseUrl = () => {
  const p = providers.value[selectedProvider.value]
  return p?.base_url || ''
}

const onProviderChange = () => {
  const models = currentModels()
  if (models.length > 0) {
    selectedModelName.value = models[0]
  }
  baseUrl.value = currentBaseUrl()
}

const getFullModelId = () => {
  if (useCustomModel.value && customModel.value) {
    return customModel.value
  }
  const provider = selectedProvider.value
  const model = selectedModelName.value
  if (provider === 'agnes' || provider === 'openai' || provider === 'anthropic' || provider === 'google') {
    return model
  }
  return `${provider}/${model}`
}

const getDisplayLabel = () => {
  const model = getFullModelId()
  const labels = {
    'agnes-2.0-flash': 'Agnes 2.0 Flash',
    'deepseek/deepseek-chat': 'DeepSeek Chat',
    'deepseek/deepseek-reasoner': 'DeepSeek Reasoner',
    'qwen/qwen-plus': 'Qwen Plus',
    'qwen/qwen-turbo': 'Qwen Turbo',
    'qwen/qwen-max': 'Qwen Max',
    'zhipu/glm-4-flash': 'GLM-4 Flash',
    'zhipu/glm-4-plus': 'GLM-4 Plus',
    'moonshot/moonshot-v1-8k': 'Moonshot 8K',
    'moonshot/moonshot-v1-128k': 'Moonshot 128K',
    'doubao/doubao-1.5-pro-32k': 'Doubao Pro',
    'doubao/doubao-1.5-lite-32k': 'Doubao Lite',
    'gpt-4o': 'GPT-4o',
    'gpt-4o-mini': 'GPT-4o Mini',
    'gpt-3.5-turbo': 'GPT-3.5 Turbo',
    'claude-sonnet-4-20250514': 'Claude Sonnet',
    'claude-3-haiku-20240307': 'Claude Haiku',
    'gemini-2.0-flash': 'Gemini Flash',
    'gemini-2.5-pro': 'Gemini Pro',
  }
  return labels[model] || model
}

const saveConfig = () => {
  const config = {
    provider: selectedProvider.value,
    useCustomModel: useCustomModel.value,
    modelName: selectedModelName.value,
    model: useCustomModel.value ? customModel.value : selectedModelName.value,
    apiKey: apiKey.value,
    baseUrl: baseUrl.value || currentBaseUrl()
  }
  localStorage.setItem('papermind_api_config', JSON.stringify(config))
  
  emit('update-model', getFullModelId())
  emit('update-api-config', {
    apiKey: apiKey.value,
    baseUrl: baseUrl.value || currentBaseUrl()
  })
  showConfigModal.value = false
}

const testConnection = async () => {
  isTesting.value = true
  testResult.value = null
  try {
    const model = getFullModelId()
    const baseUrlVal = baseUrl.value || currentBaseUrl()
    const params = new URLSearchParams({
      structure_filename: 'test',
      question: 'hi',
      model: model,
      ...(apiKey.value && { api_key: apiKey.value }),
      ...(baseUrlVal && { base_url: baseUrlVal })
    })
    const res = await fetch(`/api/qa?${params}`, { method: 'POST' })
    testResult.value = res.ok ? 'success' : 'error'
  } catch (e) {
    testResult.value = 'error'
  }
  isTesting.value = false
}

const openConfig = () => {
  showConfigModal.value = true
  testResult.value = null
}
</script>

<template>
  <nav class="topnav">
    <div class="nav-left">
      <button class="nav-btn icon-only" @click="emit('toggle-sidebar')" title="切换侧边栏 / Toggle sidebar">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <rect x="3" y="3" width="18" height="18" rx="2"/>
          <line x1="9" y1="3" x2="9" y2="21"/>
        </svg>
      </button>
      <div class="brand">
        <span class="brand-name">PaperMind</span>
      </div>
    </div>

    <div class="nav-center">
      <div class="view-switcher">
        <button 
          :class="['switch-btn', { active: activeView === 'chat' }]"
          @click="emit('switch-view', 'chat')"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
          </svg>
          问答 / Chat
        </button>
        <button 
          :class="['switch-btn', { active: activeView === 'documents' }]"
          @click="emit('switch-view', 'documents')"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14,2 14,8 20,8"/>
          </svg>
          文档库 / Docs
        </button>
        <button 
          :class="['switch-btn', { active: activeView === 'tree' }]"
          @click="emit('switch-view', 'tree')"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <rect x="3" y="3" width="7" height="7"/>
            <rect x="14" y="3" width="7" height="7"/>
            <rect x="14" y="14" width="7" height="7"/>
            <rect x="3" y="14" width="7" height="7"/>
          </svg>
          树状图 / Tree
        </button>
      </div>
    </div>

    <div class="nav-right">
      <div class="dropdown-wrapper" @mouseenter="showExportMenu = true" @mouseleave="showExportMenu = false">
        <button class="nav-btn">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
            <polyline points="7,10 12,15 17,10"/>
            <line x1="12" y1="15" x2="12" y2="3"/>
          </svg>
          <span>导出 / Export</span>
        </button>
        <div v-if="showExportMenu" class="dropdown">
          <button @click="emit('export-json')">JSON 格式</button>
          <button @click="emit('export-markdown')">Markdown 格式</button>
          <button @click="emit('export-chat')">对话记录</button>
        </div>
      </div>

      <button class="model-badge" @click="openConfig">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="3"/>
          <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>
        </svg>
        {{ getDisplayLabel() }}
      </button>

      <button class="nav-btn icon-only" @click="emit('toggle-dark')" :title="darkMode ? '切换亮色模式 / Light mode' : '切换暗色模式 / Dark mode'">
        <svg v-if="!darkMode" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
        </svg>
        <svg v-else width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
        </svg>
      </button>

      <button class="locale-btn" @click="emit('toggle-locale')" :title="locale === 'zh' ? 'Switch to English' : '切换到中文'">
        {{ locale === 'zh' ? 'EN' : '中' }}
      </button>

      <button class="nav-btn icon-only" @click="emit('toggle-detail')" title="切换详情栏 / Toggle detail panel">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <rect x="3" y="3" width="18" height="18" rx="2"/>
          <line x1="15" y1="3" x2="15" y2="21"/>
        </svg>
      </button>
    </div>
  </nav>

  <Teleport to="body">
    <div v-if="showConfigModal" class="modal-overlay" @click.self="showConfigModal = false">
      <div class="modal">
        <div class="modal-header">
          <h3>API 配置</h3>
          <button class="close-btn" @click="showConfigModal = false">&times;</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>提供商 / Provider</label>
            <select v-model="selectedProvider" @change="onProviderChange">
              <option value="deepseek">DeepSeek</option>
              <option value="qwen">通义千问 / Qwen</option>
              <option value="zhipu">智谱 GLM / Zhipu</option>
              <option value="moonshot">Moonshot / Kimi</option>
              <option value="doubao">豆包 / Doubao</option>
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="google">Google</option>
            </select>
          </div>

          <div class="form-group">
            <label>
              <input type="checkbox" v-model="useCustomModel" />
              自定义模型名称
            </label>
            <input 
              v-if="useCustomModel" 
              v-model="customModel" 
              type="text" 
              placeholder="例如: gpt-4o 或 deepseek/deepseek-chat"
            />
            <select v-else v-model="selectedModelName">
              <option v-for="m in currentModels()" :key="m" :value="m">{{ m }}</option>
            </select>
          </div>

          <div class="form-group">
            <label>API Key</label>
            <input v-model="apiKey" type="password" placeholder="sk-..." />
          </div>

          <div class="form-group">
            <label>Base URL <span class="hint">(可选，留空使用默认)</span></label>
            <input v-model="baseUrl" type="text" :placeholder="currentBaseUrl()" />
          </div>

          <div v-if="testResult" :class="['test-result', testResult]">
            {{ testResult === 'success' ? '连接成功' : '连接失败' }}
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="testConnection" :disabled="isTesting">
            {{ isTesting ? '测试中...' : '测试连接' }}
          </button>
          <button class="btn-primary" @click="saveConfig">保存配置</button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.topnav {
  height: var(--nav-height);
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.nav-left, .nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.nav-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.brand {
  display: flex;
  align-items: center;
}

.brand-name {
  font-family: var(--font-serif);
  font-size: 20px;
  color: var(--text-primary);
  letter-spacing: -0.01em;
}

.view-switcher {
  display: flex;
  background: var(--bg-primary);
  border-radius: var(--radius);
  padding: 3px;
  gap: 2px;
}

.switch-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 12px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.switch-btn:hover {
  color: var(--text-primary);
}

.switch-btn.active {
  background: var(--bg-card);
  color: var(--accent-dark);
  box-shadow: var(--shadow-sm);
}

.nav-btn {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-secondary);
  padding: 8px 14px;
  border-radius: var(--radius);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  transition: all var(--transition-fast);
}

.nav-btn:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.nav-btn.icon-only {
  padding: 8px;
  border: none;
}

.nav-btn.icon-only:hover {
  background: var(--accent-light);
  border-color: transparent;
}

.locale-btn {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-secondary);
  padding: 6px 10px;
  border-radius: var(--radius);
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.locale-btn:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.model-badge {
  position: relative;
  background: var(--bg-primary);
  border: 1px solid var(--border);
  color: var(--accent-dark);
  padding: 6px 14px;
  border-radius: 9999px;
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  transition: all var(--transition-fast);
}

.model-badge:hover {
  background: var(--accent-light);
  border-color: var(--accent);
}

.dropdown-wrapper {
  position: relative;
}

.dropdown {
  position: absolute;
  top: calc(100% + 4px);
  right: 0;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-md);
  min-width: 160px;
  z-index: 100;
  padding: 6px;
}

.dropdown button {
  display: block;
  width: 100%;
  padding: 10px 14px;
  text-align: left;
  background: none;
  border: none;
  font-family: var(--font-sans);
  font-size: 13px;
  color: var(--text-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: background var(--transition-fast);
}

.dropdown button:hover {
  background: var(--accent-light);
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  width: 440px;
  max-width: 90vw;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px 0;
}

.modal-header h3 {
  font-size: 16px;
  font-weight: 500;
  color: var(--text-primary);
  margin: 0;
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

.modal-body {
  padding: 20px 24px;
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.form-group label input[type="checkbox"] {
  width: 14px;
  height: 14px;
  accent-color: var(--accent);
}

.hint {
  font-weight: 400;
  color: var(--text-tertiary);
}

.form-group input,
.form-group select {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  font-family: var(--font-sans);
  font-size: 13px;
  color: var(--text-primary);
  background: var(--bg-primary);
  outline: none;
  transition: border-color var(--transition-fast);
  box-sizing: border-box;
}

.form-group input:focus,
.form-group select:focus {
  border-color: var(--accent);
}

.form-group input::placeholder {
  color: var(--text-tertiary);
}

.test-result {
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  margin-top: 8px;
}

.test-result.success {
  background: #e6f9e6;
  color: #1a7a1a;
}

.test-result.error {
  background: #fde8e8;
  color: #c53030;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 0 24px 20px;
}

.btn-secondary,
.btn-primary {
  padding: 8px 16px;
  border-radius: var(--radius-sm);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-secondary {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-secondary);
}

.btn-secondary:hover:not(:disabled) {
  background: var(--bg-primary);
  border-color: var(--accent);
  color: var(--text-primary);
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: var(--accent-deep);
  border: 1px solid var(--accent-deep);
  color: var(--text-inverse);
}

.btn-primary:hover {
  background: var(--accent-dark);
}
</style>
