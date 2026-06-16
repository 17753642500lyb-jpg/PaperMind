<script setup>
import { ref, watch, onMounted, nextTick, computed } from 'vue'
import * as d3 from 'd3'

const props = defineProps({
  currentStructure: Object,
  currentFilename: String,
  compareStructure: Object,
  compareFilename: String,
  loading: Boolean,
  apiBase: String
})

const emit = defineEmits(['exit', 'node-select'])

const leftContainer = ref(null)
const rightContainer = ref(null)

const stats = computed(() => {
  return {
    current: props.currentStructure ? getStats(props.currentStructure) : null,
    compare: props.compareStructure ? getStats(props.compareStructure) : null
  }
})

const diffs = computed(() => {
  if (!stats.value.current || !stats.value.compare) return []
  const c = stats.value.current
  const d = stats.value.compare
  return [
    { label: '节点数 / Nodes', v1: c.nodes, v2: d.nodes, diff: d.nodes - c.nodes },
    { label: '深度 / Depth', v1: c.depth, v2: d.depth, diff: d.depth - c.depth },
    { label: '页数 / Pages', v1: c.pages, v2: d.pages, diff: d.pages - c.pages }
  ]
})

const getNodeMap = (node, map = new Map()) => {
  if (node.title) map.set(node.title, node)
  if (node.nodes) node.nodes.forEach(n => getNodeMap(n, map))
  return map
}

const structureDiff = computed(() => {
  if (!props.currentStructure || !props.compareStructure) return { added: [], removed: [], modified: [] }
  const mapA = getNodeMap(props.currentStructure)
  const mapB = getNodeMap(props.compareStructure)
  const added = [], removed = [], modified = []
  for (const [title, node] of mapB) {
    if (!mapA.has(title)) {
      added.push(title)
    } else {
      const nodeA = mapA.get(title)
      if (nodeA.start_index !== node.start_index || nodeA.end_index !== node.end_index) {
        modified.push(title)
      }
    }
  }
  for (const [title] of mapA) {
    if (!mapB.has(title)) removed.push(title)
  }
  return { added, removed, modified }
})

const getStats = (node) => {
  const nodes = countNodes(node)
  const depth = getMaxDepth(node)
  const pages = node.end_index || 0
  return { nodes, depth, pages }
}

const countNodes = (node) => {
  let count = 1
  if (node.nodes) node.nodes.forEach(n => count += countNodes(n))
  return count
}

const getMaxDepth = (node, depth = 1) => {
  let max = depth
  if (node.nodes) node.nodes.forEach(n => max = Math.max(max, getMaxDepth(n, depth + 1)))
  return max
}

const renderTree = (container, data) => {
  if (!container || !data) return

  container.innerHTML = ''

  const width = container.clientWidth
  const height = container.clientHeight

  const svg = d3.select(container)
    .append('svg')
    .attr('width', width)
    .attr('height', height)

  const g = svg.append('g')

  const zoom = d3.zoom()
    .scaleExtent([0.2, 3])
    .on('zoom', (event) => {
      g.attr('transform', event.transform)
    })

  svg.call(zoom)

  const root = d3.hierarchy(data, d => d.nodes)
  const treeLayout = d3.tree().size([width - 100, height - 80])
  treeLayout(root)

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
    .attr('class', 'node')
    .attr('transform', d => `translate(${d.y - 50},${d.x - 18})`)
    .style('cursor', 'pointer')
    .on('click', (event, d) => emit('node-select', d.data))

  node.append('rect')
    .attr('width', 100)
    .attr('height', 36)
    .attr('rx', 4)

  node.append('text')
    .attr('x', 8)
    .attr('y', 16)
    .text(d => truncateText(d.data.title || '根节点 / Root', 12))

  node.append('text')
    .attr('class', 'meta')
    .attr('x', 8)
    .attr('y', 30)
    .text(d => `第${d.data.start_index || '-'}页 / p.${d.data.start_index || '-'}`)
}

const truncateText = (text, maxLen) => {
  return text.length > maxLen ? text.substring(0, maxLen) + '...' : text
}

watch(() => [props.currentStructure, props.compareStructure], () => {
  nextTick(() => {
    if (leftContainer.value && props.currentStructure) {
      renderTree(leftContainer.value, props.currentStructure)
    }
    if (rightContainer.value && props.compareStructure) {
      renderTree(rightContainer.value, props.compareStructure)
    }
  })
}, { deep: true })

onMounted(() => {
  if (props.currentStructure && leftContainer.value) {
    renderTree(leftContainer.value, props.currentStructure)
  }
  if (props.compareStructure && rightContainer.value) {
    renderTree(rightContainer.value, props.compareStructure)
  }
})
</script>

<template>
  <div class="compare-mode">
    <div class="compare-banner">
      <div class="banner-stats">
        <span class="doc-label">{{ currentFilename || '文档 A / Doc A' }}</span>
        <span class="arrow">→</span>
        <span class="doc-label">{{ compareFilename || '文档 B / Doc B' }}</span>
      </div>
      
      <div class="banner-diffs" v-if="diffs.length > 0">
        <div v-for="diff in diffs" :key="diff.label" class="diff-item">
          <span class="diff-label">{{ diff.label }}</span>
          <span class="diff-values">{{ diff.v1 }} → {{ diff.v2 }}</span>
          <span :class="['diff-change', diff.diff > 0 ? 'positive' : diff.diff < 0 ? 'negative' : 'neutral']">
            {{ diff.diff > 0 ? '+' : '' }}{{ diff.diff }}
          </span>
        </div>
      </div>

      <div class="diff-summary" v-if="structureDiff.added.length || structureDiff.removed.length || structureDiff.modified.length">
        <span v-if="structureDiff.added.length" class="diff-badge added">+{{ structureDiff.added.length }} 新增</span>
        <span v-if="structureDiff.removed.length" class="diff-badge removed">-{{ structureDiff.removed.length }} 删除</span>
        <span v-if="structureDiff.modified.length" class="diff-badge modified">~{{ structureDiff.modified.length }} 变更</span>
      </div>

      <button class="exit-btn" @click="emit('exit')">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
        </svg>
        退出对比 / Exit Compare
      </button>
    </div>

    <div class="compare-panels">
      <div class="panel left-panel">
        <div class="panel-header">
          <span>{{ currentFilename || '文档 A / Document A' }}</span>
          <span class="node-count" v-if="stats.current">{{ stats.current.nodes }} 个节点 / nodes</span>
        </div>
        <div ref="leftContainer" class="panel-canvas"></div>
      </div>
      
      <div class="panel right-panel">
        <div class="panel-header">
          <span>{{ compareFilename || '文档 B / Document B' }}</span>
          <span class="node-count" v-if="stats.compare">{{ stats.compare.nodes }} 个节点 / nodes</span>
        </div>
        <div ref="rightContainer" class="panel-canvas"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.compare-mode {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.compare-banner {
  height: 52px;
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  gap: 24px;
}

.banner-stats {
  display: flex;
  align-items: center;
  gap: 14px;
}

.doc-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.arrow {
  color: var(--text-tertiary);
  font-size: 16px;
}

.banner-diffs {
  display: flex;
  gap: 28px;
}

.diff-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
}

.diff-label {
  color: var(--text-tertiary);
}

.diff-values {
  font-family: var(--font-mono);
  color: var(--text-secondary);
}

.diff-change {
  font-weight: 500;
  font-family: var(--font-mono);
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 11px;
}

.diff-change.positive {
  color: #5A7C4A;
  background: #EDF5E8;
}

.diff-change.negative {
  color: #9A5A5A;
  background: #F5EDED;
}

.diff-change.neutral {
  color: var(--text-tertiary);
  background: var(--bg-primary);
}

.diff-summary {
  display: flex;
  gap: 8px;
}

.diff-badge {
  padding: 3px 10px;
  border-radius: 9999px;
  font-size: 11px;
  font-weight: 500;
}

.diff-badge.added {
  color: #5A7C4A;
  background: #EDF5E8;
}

.diff-badge.removed {
  color: #9A5A5A;
  background: #F5EDED;
}

.diff-badge.modified {
  color: #8B6B47;
  background: #FBF6EE;
}

.exit-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 13px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.exit-btn:hover {
  background: var(--accent-light);
  border-color: var(--accent);
  color: var(--text-primary);
}

.compare-panels {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.left-panel {
  border-right: 1px solid var(--border);
}

.panel-header {
  padding: 14px 20px;
  background: var(--bg-sidebar);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.node-count {
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--text-tertiary);
}

.panel-canvas {
  flex: 1;
  background: var(--bg-primary);
}

:deep(.link) {
  fill: none;
  stroke: #C8BEB3;
  stroke-width: 1px;
}

:deep(.node rect) {
  fill: var(--bg-card);
  stroke: var(--border);
  stroke-width: 1px;
}

:deep(.node:hover rect) {
  stroke: var(--accent);
}

:deep(.node text) {
  font-size: 11px;
  fill: var(--text-primary);
  font-family: var(--font-sans);
}

:deep(.node .meta) {
  font-size: 9px;
  fill: var(--text-tertiary);
  font-family: var(--font-mono);
}
</style>
