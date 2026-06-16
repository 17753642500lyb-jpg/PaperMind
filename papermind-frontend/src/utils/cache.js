const cache = new Map()
const CACHE_TTL = 5 * 60 * 1000

export function getCached(key) {
  const item = cache.get(key)
  if (!item) return null
  if (Date.now() - item.timestamp > CACHE_TTL) {
    cache.delete(key)
    return null
  }
  return item.data
}

export function setCache(key, data) {
  cache.set(key, { data, timestamp: Date.now() })
}

export function clearCache() {
  cache.clear()
}

export function deleteCache(key) {
  cache.delete(key)
}
