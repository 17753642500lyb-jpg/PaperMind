<script setup>
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as d3 from 'd3'

const props = defineProps({
  structure: Object,
  loading: Boolean,
  loadingStage: String,
  apiBase: String,
  direction: { type: String, default: 'TD' },
  zoomLevel: Number,
  selectedNode: Object
})

const emit = defineEmits(['node-select', 'zoom-change', 'direction-change'])

const treeContainer = ref(null)
const currentZoom = ref(1)

let svg = null
let g = null
let currentZoomBehavior = null
let resizeObserver = null

const NODE_WIDTH = 160
const NODE_HEIGHT = 56

const renderTree = (data) => {
  if (!treeContainer.value || !data) return

  const container = treeContainer.value

  // Clean up old zoom listeners before teardown
  if (svg) {
    svg.on('.zoom', null)
  }
  container.innerHTML = ''

  const width = container.clientWidth
  const height = container.clientHeight

  svg = d3.select(container)
    .append('svg')
    .attr('width', width)
    .attr('height', height)

  g = svg.append('g')

  const zoom = d3.zoom()
    .scaleExtent([0.2, 3])
    .on('zoom', (event) => {
      g.attr('transform', event.transform)
      currentZoom.value = event.transform.k
      emit('zoom-change', event.transform.k)
    })

  currentZoomBehavior = zoom
  svg.call(zoom)

  const root = d3.hierarchy(data, d => d.nodes)
  
  const treeLayout = props.direction === 'LR' 
    ? d3.tree().size([height - 100, width - 220])
    : d3.tree().size([width - 220, height - 100])

  treeLayout(root)

  if (props.direction === 'LR') {
    root.each(d => {
      const temp = d.x
      d.x = d.y
      d.y = temp
    })
  }

  g.selectAll('.link')
    .data(root.links())
    .enter()
    .append('path')
    .attr('class', 'link')
    .attr('d', d3.linkHorizontal().x(d => d.y).y(d => d.x))

  const node = g.selectAll('.node')
    .data(root.descendants())
    .enter()
    .append('g')
    .attr('class', d => `node depth-${d.depth}`)
    .attr('transform', d => `translate(${d.y - NODE_WIDTH/2},${d.x - NODE_HEIGHT/2})`)
    .style('cursor', 'pointer')
    .on('click', (event, d) => {
      emit('node-select', d.data)
      g.selectAll('.node').classed('selected', false)
      d3.select(event.currentTarget).classed('selected', true)
    })

  node.append('rect')
    .attr('width', NODE_WIDTH)
    .attr('height', NODE_HEIGHT)
    .attr('rx', 6)

  node.append('text')
    .attr('class', 'node-label')
    .attr('x', 12)
    .attr('y', 22)
    .text(d => truncateText(d.data.title || '根节点 / Root', 18))

  node.append('text')
    .attr('class', 'node-meta')
    .attr('x', 12)
    .attr('y', 40)
    .text(d => {
      const childCount = d.data.nodes?.length || 0
      return childCount > 0 ? `${childCount} 个子节点 / children` : `第 ${d.data.start_index || '-'} 页 / Page`
    })

  const centerX = width / 2
  const centerY = height / 2
  const nodeX = root.y || 0
  const nodeY = root.x || 0
  
  svg.call(zoom.transform, d3.zoomIdentity.translate(centerX - nodeX, centerY - nodeY))
}

const truncateText = (text, maxLen) => {
  return text.length > maxLen ? text.substring(0, maxLen) + '...' : text
}

const zoomIn = () => {
  if (svg && currentZoomBehavior) {
    svg.transition().duration(400).call(currentZoomBehavior.scaleBy, 1.3)
  }
}

const zoomOut = () => {
  if (svg && currentZoomBehavior) {
    svg.transition().duration(400).call(currentZoomBehavior.scaleBy, 0.7)
  }
}

const resetView = () => {
  if (svg && currentZoomBehavior) {
    svg.transition().duration(500).call(currentZoomBehavior.transform, d3.zoomIdentity)
  }
}

const toggleDirection = () => {
  const newDir = props.direction === 'TD' ? 'LR' : 'TD'
  emit('direction-change', newDir)
}

watch(() => props.structure, (newVal) => {
  if (newVal) {
    nextTick(() => renderTree(newVal))
  }
})

watch(() => props.direction, () => {
  if (props.structure) {
    nextTick(() => renderTree(props.structure))
  }
})

onMounted(() => {
  if (props.structure) {
    renderTree(props.structure)
  }
  resizeObserver = new ResizeObserver(() => {
    if (props.structure && treeContainer.value) {
      renderTree(props.structure)
    }
  })
  if (treeContainer.value) {
    resizeObserver.observe(treeContainer.value)
  }
})

onUnmounted(() => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  if (svg) {
    svg.on('.zoom', null)
  }
  svg = null
  g = null
  currentZoomBehavior = null
})
</script>

<template>
  <div class="tree-view">
    <div v-if="loading" class="loading-overlay">
      <div class="loading-content">
        <div class="spinner-large"></div>
        <p>{{ loadingStage || '正在阅读文档... / Reading document...' }}</p>
        <span>整理结构中... / Organizing structure...</span>
      </div>
    </div>

    <div v-else-if="!structure" class="empty-state">
      <div class="empty-illustration">
        <svg width="80" height="80" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="1">
          <rect x="20" y="10" width="60" height="80" rx="4"/>
          <line x1="30" y1="25" x2="70" y2="25"/>
          <line x1="30" y1="40" x2="55" y2="40"/>
          <line x1="30" y1="55" x2="65" y2="55"/>
          <line x1="30" y1="70" x2="45" y2="70"/>
        </svg>
      </div>
      <p class="empty-title">上传文档开始分析 / Upload a document to start</p>
      <p class="empty-subtitle">支持 PDF 和 Markdown 格式 / Supports PDF and Markdown</p>
    </div>

    <div v-else ref="treeContainer" class="tree-canvas"></div>

    <div v-if="structure" class="toolbar">
      <button @click="zoomIn" title="放大 / Zoom in">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
        </svg>
      </button>
      <span class="zoom-display">{{ Math.round(currentZoom * 100) }}%</span>
      <button @click="zoomOut" title="缩小 / Zoom out">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <line x1="5" y1="12" x2="19" y2="12"/>
        </svg>
      </button>
      <div class="divider"></div>
      <button @click="resetView" title="重置视图 / Reset view">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>
          <path d="M3 3v5h5"/>
        </svg>
      </button>
      <button @click="toggleDirection" title="切换方向 / Toggle direction">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
          <line x1="12" y1="8" x2="12" y2="16"/>
          <polyline points="8 12 12 16 16 12"/>
        </svg>
      </button>
    </div>
  </div>
</template>

<style scoped>
.tree-view {
  width: 100%;
  height: 100%;
  position: relative;
  background: var(--bg-primary);
}

.tree-canvas {
  width: 100%;
  height: 100%;
  cursor: grab;
}

.tree-canvas:active {
  cursor: grabbing;
}

.loading-overlay, .empty-state {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: var(--bg-primary);
}

.loading-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
}

.spinner-large {
  width: 28px;
  height: 28px;
  border: 1.5px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loading-content p {
  font-size: 14px;
  color: var(--text-primary);
}

.loading-content span {
  font-size: 12px;
  color: var(--text-tertiary);
}

.empty-state {
  gap: 14px;
}

.empty-illustration {
  color: var(--border);
  margin-bottom: 8px;
}

.empty-title {
  font-size: 15px;
  color: var(--text-primary);
}

.empty-subtitle {
  font-size: 13px;
  color: var(--text-tertiary);
}

.toolbar {
  position: absolute;
  bottom: 24px;
  right: 24px;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}

.toolbar button {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.toolbar button:hover {
  background: var(--accent-light);
  color: var(--text-primary);
}

.zoom-display {
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--text-tertiary);
  min-width: 40px;
  text-align: center;
}

.divider {
  width: 1px;
  height: 16px;
  background: var(--border);
  margin: 0 4px;
}

:deep(.link) {
  fill: none;
  stroke: var(--border);
  stroke-width: 1.5px;
}

:deep(.node rect) {
  fill: var(--bg-card);
  stroke: var(--border);
  stroke-width: 1px;
  transition: all var(--transition-fast);
}

:deep(.node:hover rect) {
  stroke: var(--accent);
}

:deep(.node.selected rect) {
  stroke: var(--accent);
  fill: var(--accent-light);
}

:deep(.node.depth-0 rect) {
  stroke: #5C4A32;
  stroke-width: 1.5px;
}

:deep(.node.depth-1 rect) {
  stroke: #8B6B47;
}

:deep(.node-label) {
  font-size: 12px;
  font-weight: 500;
  fill: var(--text-primary);
  font-family: var(--font-sans);
}

:deep(.node-meta) {
  font-size: 10px;
  fill: var(--text-tertiary);
  font-family: var(--font-mono);
}
</style>
