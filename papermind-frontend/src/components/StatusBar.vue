<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  structure: Object,
  zoomLevel: Number,
  model: String,
  apiBase: String
})

const apiStatus = ref('checking')

const stats = computed(() => {
  if (!props.structure) return null
  return {
    nodes: countNodes(props.structure),
    pages: props.structure.end_index || 0
  }
})

const countNodes = (node) => {
  let count = 1
  if (node.nodes) node.nodes.forEach(n => count += countNodes(n))
  return count
}

const modelLabel = computed(() => {
  if (!props.model) return '未配置'
  const parts = props.model.split('/')
  return parts.length > 1 ? parts[1] : props.model
})

const checkApi = async () => {
  try {
    const res = await fetch(`${props.apiBase}/api/health`)
    apiStatus.value = res.ok ? 'ok' : 'error'
  } catch {
    apiStatus.value = 'error'
  }
}

let checkInterval = null

onMounted(() => {
  checkApi()
  checkInterval = setInterval(checkApi, 30000)
})

onUnmounted(() => {
  if (checkInterval) clearInterval(checkInterval)
})
</script>

<template>
  <footer class="statusbar">
    <div class="status-left">
      <span v-if="stats" class="status-item">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14,2 14,8 20,8"/>
        </svg>
        {{ stats.nodes }} 个节点 / nodes
      </span>
      <span v-if="stats" class="status-item">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
        </svg>
        {{ stats.pages }} 页 / pages
      </span>
    </div>

    <div class="status-center">
      <span class="status-item">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
        </svg>
        缩放 / Zoom: {{ Math.round(zoomLevel * 100) }}%
      </span>
    </div>

    <div class="status-right">
      <span class="status-item model">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="12" cy="12" r="3"/>
          <path d="M12 1v6M12 17v6M4.22 4.22l4.24 4.24M15.54 15.54l4.24 4.24M1 12h6M17 12h6M4.22 19.78l4.24-4.24M15.54 8.46l4.24-4.24"/>
        </svg>
        {{ modelLabel }}
      </span>
      <span class="status-item api-status">
        <span class="status-dot" :class="apiStatus"></span>
        API {{ apiStatus === 'ok' ? '已连接 / Connected' : '未连接 / Disconnected' }}
      </span>
    </div>
  </footer>
</template>

<style scoped>
.statusbar {
  height: var(--status-height);
  background: var(--bg-sidebar);
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  font-size: 11px;
  color: var(--text-tertiary);
}

.status-left, .status-center, .status-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.status-dot.ok {
  background: #7C9A67;
  box-shadow: 0 0 6px rgba(124, 154, 103, 0.4);
}

.status-dot.error {
  background: #C45A5A;
  box-shadow: 0 0 6px rgba(196, 90, 90, 0.4);
}

.status-dot.checking {
  background: var(--text-tertiary);
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.model {
  font-family: var(--font-mono);
  font-size: 10px;
}
</style>
