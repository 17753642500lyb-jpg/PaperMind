const messages = {
  zh: {
    nav: {
      chat: '问答',
      docs: '文档库',
      tree: '树状图',
      export: '导出',
      settings: '设置'
    },
    docs: {
      title: '文档库',
      count: '{n} 个文档',
      refresh: '刷新',
      batch: '批量操作',
      selectAll: '全选',
      deselectAll: '取消全选',
      delete: '删除',
      reindex: '重新索引',
      cancel: '取消',
      selected: '已选 {n} 个',
      noDocs: '暂无文档',
      hint: '上传并索引文档后将在此显示',
      nodes: '节点',
      pages: '页',
      summary: '文档摘要',
      keywords: '关键词',
      preview: '内容预览',
      generateSummary: '生成摘要',
      regenerateSummary: '重新生成',
      extractKeywords: '提取关键词',
      reExtractKeywords: '重新提取',
      generating: '生成中...',
      extracting: '提取中...',
      noSummary: '暂无摘要，点击上方按钮生成',
      noKeywords: '暂无关键词，点击上方按钮提取',
      confirmDelete: '确认删除文档 "{name}"？此操作不可恢复。',
      confirmBatchDelete: '确认删除 {n} 个文档？此操作不可恢复。',
      confirmReindex: '确认重新索引文档 "{name}"？',
      confirmBatchReindex: '确认重新索引 {n} 个文档？',
      deleteFailed: '删除失败',
      loadFailed: '加载失败'
    },
    chat: {
      title: 'AI 问答',
      placeholder: '输入你的问题...',
      send: '发送',
      clear: '清空',
      loading: '加载中...',
      noDocs: '请先选择至少一篇文档。',
      error: '抱歉，出错了：{error}',
      selectDoc: '选择文档:',
      generating: '生成中...',
      thinking: '思考中...'
    },
    sidebar: {
      upload: '拖拽 PDF / Markdown 到此处',
      orClick: '或点击浏览',
      generate: '生成索引',
      clear: '清空',
      search: '搜索节点...',
      history: '历史记录',
      clearHistory: '清空',
      noHistory: '暂无历史',
      compare: '文档对比'
    },
    settings: {
      apiConfig: 'API 配置',
      provider: '提供商',
      model: '模型',
      customModel: '自定义模型名称',
      apiKey: 'API Key',
      baseUrl: 'Base URL',
      optional: '可选，留空使用默认',
      testConnection: '测试连接',
      save: '保存配置',
      testing: '测试中...',
      connectSuccess: '连接成功',
      connectFailed: '连接失败'
    },
    status: {
      nodes: '个节点',
      pages: '页',
      zoom: '缩放',
      connected: '已连接',
      disconnected: '未连接'
    }
  },
  en: {
    nav: {
      chat: 'Chat',
      docs: 'Documents',
      tree: 'Tree',
      export: 'Export',
      settings: 'Settings'
    },
    docs: {
      title: 'Documents',
      count: '{n} documents',
      refresh: 'Refresh',
      batch: 'Batch',
      selectAll: 'Select All',
      deselectAll: 'Deselect All',
      delete: 'Delete',
      reindex: 'Reindex',
      cancel: 'Cancel',
      selected: '{n} selected',
      noDocs: 'No documents',
      hint: 'Upload and index documents to see them here',
      nodes: 'nodes',
      pages: 'pages',
      summary: 'Summary',
      keywords: 'Keywords',
      preview: 'Preview',
      generateSummary: 'Generate Summary',
      regenerateSummary: 'Regenerate',
      extractKeywords: 'Extract Keywords',
      reExtractKeywords: 'Re-extract',
      generating: 'Generating...',
      extracting: 'Extracting...',
      noSummary: 'No summary yet. Click above to generate.',
      noKeywords: 'No keywords yet. Click above to extract.',
      confirmDelete: 'Delete document "{name}"? This cannot be undone.',
      confirmBatchDelete: 'Delete {n} documents? This cannot be undone.',
      confirmReindex: 'Reindex document "{name}"?',
      confirmBatchReindex: 'Reindex {n} documents?',
      deleteFailed: 'Delete failed',
      loadFailed: 'Load failed'
    },
    chat: {
      title: 'AI Chat',
      placeholder: 'Ask a question...',
      send: 'Send',
      clear: 'Clear',
      loading: 'Loading...',
      noDocs: 'Please select at least one document.',
      error: 'Sorry, an error occurred: {error}',
      selectDoc: 'Select documents:',
      generating: 'Generating...',
      thinking: 'Thinking...'
    },
    sidebar: {
      upload: 'Drag PDF / Markdown here',
      orClick: 'or click to browse',
      generate: 'Generate Index',
      clear: 'Clear',
      search: 'Search nodes...',
      history: 'History',
      clearHistory: 'Clear',
      noHistory: 'No history',
      compare: 'Compare'
    },
    settings: {
      apiConfig: 'API Configuration',
      provider: 'Provider',
      model: 'Model',
      customModel: 'Custom model name',
      apiKey: 'API Key',
      baseUrl: 'Base URL',
      optional: 'Optional, leave empty for default',
      testConnection: 'Test Connection',
      save: 'Save Config',
      testing: 'Testing...',
      connectSuccess: 'Connected',
      connectFailed: 'Connection failed'
    },
    status: {
      nodes: 'nodes',
      pages: 'pages',
      zoom: 'Zoom',
      connected: 'Connected',
      disconnected: 'Disconnected'
    }
  }
}

let currentLocale = 'zh'

export function useI18n() {
  const t = (key, params = {}) => {
    const keys = key.split('.')
    let value = messages[currentLocale]
    for (const k of keys) {
      value = value?.[k]
    }
    if (typeof value !== 'string') return key
    return Object.entries(params).reduce(
      (str, [k, v]) => str.replace(`{${k}}`, v),
      value
    )
  }

  const locale = (l) => {
    if (messages[l]) {
      currentLocale = l
      try { localStorage.setItem('papermind_locale', l) } catch (e) {}
    }
  }

  const getLocale = () => currentLocale

  const initLocale = () => {
    try {
      const saved = localStorage.getItem('papermind_locale')
      if (saved && messages[saved]) currentLocale = saved
    } catch (e) {}
  }

  return { t, locale, getLocale, initLocale }
}
