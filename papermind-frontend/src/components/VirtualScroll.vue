<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'

const props = defineProps({
  items: { type: Array, default: () => [] },
  itemHeight: { type: Number, default: 80 },
  containerHeight: { type: Number, default: 400 },
  buffer: { type: Number, default: 5 }
})

const scrollContainer = ref(null)
const scrollTop = ref(0)

const visibleRange = computed(() => {
  const start = Math.max(0, Math.floor(scrollTop.value / props.itemHeight) - props.buffer)
  const visibleCount = Math.ceil(props.containerHeight / props.itemHeight) + props.buffer * 2
  const end = Math.min(props.items.length, start + visibleCount)
  return { start, end }
})

const visibleItems = computed(() => {
  return props.items.slice(visibleRange.value.start, visibleRange.value.end).map((item, i) => ({
    ...item,
    _virtualIndex: visibleRange.value.start + i
  }))
})

const totalHeight = computed(() => props.items.length * props.itemHeight)

const offsetY = computed(() => visibleRange.value.start * props.itemHeight)

const onScroll = (e) => {
  scrollTop.value = e.target.scrollTop
}

onMounted(() => {
  if (scrollContainer.value) {
    scrollContainer.value.addEventListener('scroll', onScroll, { passive: true })
  }
})

onUnmounted(() => {
  if (scrollContainer.value) {
    scrollContainer.value.removeEventListener('scroll', onScroll)
  }
})

watch(() => props.items, () => {
  if (scrollContainer.value) {
    scrollTop.value = scrollContainer.value.scrollTop
  }
})
</script>

<template>
  <div 
    ref="scrollContainer" 
    class="virtual-scroll"
    :style="{ height: containerHeight + 'px', overflow: 'auto' }"
  >
    <div class="virtual-scroll-spacer" :style="{ height: totalHeight + 'px' }">
      <div class="virtual-scroll-content" :style="{ transform: `translateY(${offsetY}px)` }">
        <slot 
          v-for="item in visibleItems" 
          :key="item._virtualIndex" 
          :item="item" 
          :index="item._virtualIndex"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.virtual-scroll {
  position: relative;
}

.virtual-scroll-spacer {
  position: relative;
}

.virtual-scroll-content {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
}
</style>
