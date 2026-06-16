<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  collapsed: Boolean,
  node: Object,
  apiBase: String
})

const emit = defineEmits(['toggle', 'locate', 'copy-summary'])

const summaryExpanded = ref(false)
const showImageModal = ref(false)
const modalImage = ref('')

const needsExpand = computed(() => {
  if (!props.node?.summary) return false
  return props.node.summary.length > 200
})

const truncatedSummary = computed(() => {
  if (!props.node?.summary) return ''
  if (summaryExpanded.value || !needsExpand.value) return props.node.summary
  return props.node.summary.substring(0, 200) + '...'
})

const openImage = (path) => {
  modalImage.value = `${props.apiBase}/api/images/${path.split('/').pop()}`
  showImageModal.value = true
}

const closeModal = () => {
  showImageModal.value = false
}

const copySummary = () => {
  if (props.node?.summary) {
    navigator.clipboard.writeText(props.node.summary)
  }
}
</script>

<template>
  <aside class="detail-panel" :class="{ collapsed }">
    <button class="collapse-btn" @click="emit('toggle')" :title="collapsed ? '展开 / Expand' : '收起 / Collapse'">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <polyline :points="collapsed ? '15 18 9 12 15 6' : '9 18 15 12 9 6'"/>
      </svg>
    </button>

    <div class="detail-content" v-if="!collapsed">
      <template v-if="node">
        <div class="detail-section">
          <div class="node-header">
            <span class="node-title">{{ node.title || '根节点 / Root' }}</span>
            <div class="node-badges">
              <span v-if="node.start_index" class="badge badge-page">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <polyline points="14,2 14,8 20,8"/>
                </svg>
                {{ node.start_index === node.end_index ? `第 ${node.start_index} 页 / Page ${node.start_index}` : `第 ${node.start_index}–${node.end_index} 页 / Pages ${node.start_index}–${node.end_index}` }}
              </span>
            </div>
          </div>
        </div>

        <div class="detail-section" v-if="node.summary">
          <div class="section-label">内容摘要 / SUMMARY</div>
          <div class="summary-content">
            <p>{{ truncatedSummary }}</p>
            <button v-if="needsExpand" class="expand-btn" @click="summaryExpanded = !summaryExpanded">
              {{ summaryExpanded ? '收起 / Show less' : '展开全部 / Show all' }}
            </button>
          </div>
        </div>

        <div class="detail-section" v-if="node.images && node.images.length > 0">
          <div class="section-label">
            关联图片 / IMAGES
            <span class="count-badge">{{ node.images.length }}</span>
          </div>
          <div class="image-grid">
            <div 
              v-for="(img, idx) in node.images" 
              :key="idx"
              class="image-thumb"
              @click="openImage(img.path)"
            >
              <img 
                :src="`${apiBase}/api/images/${img.path.split('/').pop()}`" 
                :alt="img.description || '图片 / Image'" 
                loading="lazy"
              />
            </div>
          </div>
        </div>

        <div class="detail-actions">
          <button class="action-btn" @click="emit('locate')">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
            </svg>
            定位到树图 / Locate in tree
          </button>
          <button class="action-btn" @click="copySummary">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
            </svg>
            复制摘要 / Copy summary
          </button>
        </div>
      </template>

      <div v-else class="empty-state">
        <div class="empty-icon">
          <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1">
            <circle cx="12" cy="12" r="10"/>
            <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>
            <line x1="12" y1="17" x2="12.01" y2="17"/>
          </svg>
        </div>
        <p>选择节点查看详情 / Select a node to view details</p>
      </div>
    </div>

    <Teleport to="body">
      <div v-if="showImageModal" class="image-modal" @click="closeModal">
        <button class="modal-close" @click="closeModal">×</button>
        <img :src="modalImage" alt="预览 / Preview" @click.stop />
      </div>
    </Teleport>
  </aside>
</template>

<style scoped>
.detail-panel {
  background: var(--bg-primary);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.detail-panel.collapsed {
  width: var(--detail-collapsed) !important;
}

.collapse-btn {
  width: 100%;
  padding: 16px;
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--border);
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--transition-fast);
}

.collapse-btn:hover {
  background: var(--accent-light);
  color: var(--text-primary);
}

.detail-content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  scrollbar-width: thin;
  scrollbar-color: var(--border) transparent;
}

.detail-content::-webkit-scrollbar {
  width: 6px;
}

.detail-content::-webkit-scrollbar-track {
  background: transparent;
}

.detail-content::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 3px;
}

.detail-content::-webkit-scrollbar-thumb:hover {
  background: var(--text-tertiary);
}

.detail-section {
  margin-bottom: 24px;
}

.section-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.count-badge {
  font-size: 10px;
  background: var(--bg-primary);
  padding: 2px 8px;
  border-radius: 9999px;
  font-family: var(--font-mono);
}

.node-header {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.node-title {
  font-size: 18px;
  font-weight: 500;
  color: var(--text-primary);
  line-height: 1.4;
}

.node-badges {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: var(--text-secondary);
  background: var(--bg-primary);
  padding: 5px 10px;
  border-radius: var(--radius-sm);
}

.badge svg {
  opacity: 0.7;
}

.summary-content {
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-secondary);
}

.expand-btn {
  background: none;
  border: none;
  color: var(--accent-dark);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  margin-top: 10px;
  padding: 0;
  transition: color var(--transition-fast);
}

.expand-btn:hover {
  color: var(--accent);
}

.image-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.image-thumb {
  aspect-ratio: 1;
  border-radius: var(--radius);
  overflow: hidden;
  cursor: pointer;
  border: 1px solid var(--border);
  transition: border-color var(--transition-fast);
}

.image-thumb:hover {
  border-color: var(--accent);
}

.image-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.detail-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: auto;
  padding-top: 24px;
  border-top: 1px solid var(--border);
}

.action-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.action-btn:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.empty-state {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  gap: 14px;
}

.empty-icon {
  color: var(--border);
}

.empty-state p {
  font-size: 13px;
}

.image-modal {
  position: fixed;
  inset: 0;
  background: rgba(26, 24, 20, 0.92);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.image-modal img {
  max-width: 90vw;
  max-height: 90vh;
  border-radius: var(--radius);
}

.modal-close {
  position: absolute;
  top: 24px;
  right: 24px;
  width: 44px;
  height: 44px;
  background: rgba(255,255,255,0.1);
  border: none;
  border-radius: 50%;
  color: white;
  font-size: 24px;
  cursor: pointer;
  transition: background var(--transition-fast);
}

.modal-close:hover {
  background: rgba(255,255,255,0.2);
}
</style>
