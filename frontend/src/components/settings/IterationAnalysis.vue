<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { SegmentationResult } from '../../api/grabcut'
import { resolveAssetUrl } from '../../api/client'

const props = defineProps<{ result: SegmentationResult | null }>()

const selected = ref(0)
const playing = ref(false)
const speed = ref(1)

type StructureMetrics = {
  components: number
  dominant: number
  edge: number
  compactness: number
}

type AnalysisState = 'idle' | 'loading' | 'ready' | 'error'

const structure = ref<StructureMetrics | null>(null)
const analysisState = ref<AnalysisState>('idle')
const analysisError = ref('')
let timer: ReturnType<typeof setInterval> | undefined
let analysisToken = 0

const history = computed(() => props.result?.iteration_history ?? [])
const current = computed(() =>
  history.value[Math.min(selected.value, Math.max(0, history.value.length - 1))]
)

const maxRate = computed(() =>
  Math.max(1e-9, ...history.value.map(item => item.mask_change_rate))
)

const points = computed(() =>
  history.value.map((item, index) => {
    const x = history.value.length === 1
      ? 160
      : 8 + index * 304 / (history.value.length - 1)
    const y = 84 - item.mask_change_rate / maxRate.value * 76
    return `${x},${y}`
  }).join(' ')
)

const maskUrl = computed(() => {
  const url = current.value?.mask_url
  if (!url) return ''
  const resolved = resolveAssetUrl(url)
  return `${resolved}${resolved.includes('?') ? '&' : '?'}preview=${props.result?.mask_version}-${current.value?.iteration}`
})

const dominantLabel = computed(() => {
  if (analysisState.value === 'loading') return '分析中'
  if (analysisState.value === 'error') return '分析失败'
  if (!structure.value) return '等待蒙版'
  return structure.value.dominant >= 95
    ? '主体集中'
    : structure.value.dominant >= 80
      ? '存在小区域'
      : '区域较分散'
})

const edgeLabel = computed(() => {
  if (analysisState.value === 'loading') return '分析中'
  if (analysisState.value === 'error') return '分析失败'
  if (!structure.value) return '等待蒙版'
  return structure.value.edge <= 0.5
    ? '边缘干净'
    : structure.value.edge <= 3
      ? '少量触边'
      : '触及画面边缘'
})

function stop() {
  playing.value = false
  if (timer) clearInterval(timer)
  timer = undefined
}

function togglePlayback() {
  if (playing.value) {
    stop()
    return
  }
  if (history.value.length < 2) return
  if (selected.value >= history.value.length - 1) selected.value = 0

  stop()
  playing.value = true
  timer = setInterval(() => {
    if (selected.value >= history.value.length - 1) {
      stop()
    } else {
      selected.value++
    }
  }, 850 / speed.value)
}

function setAnalysisError(message: string, token: number) {
  if (token !== analysisToken) return
  structure.value = null
  analysisState.value = 'error'
  analysisError.value = message
}

/**
 * Analyze the currently displayed binary mask.
 * The foreground bitmap is built completely before perimeter is measured;
 * this avoids depending on pixels that have not yet been visited.
 */
function analyzeMask(event: Event) {
  const img = event.target as HTMLImageElement
  const token = analysisToken
  const expectedUrl = maskUrl.value

  if (!img.naturalWidth || !img.naturalHeight) {
    setAnalysisError('蒙版图片未能加载', token)
    return
  }

  // Ignore a late load event from a previous iteration.
  if (expectedUrl && img.getAttribute('src') !== expectedUrl) {
    return
  }

  try {
    const width = 160
    const height = Math.max(1, Math.round(width * img.naturalHeight / img.naturalWidth))
    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height

    const context = canvas.getContext('2d', { willReadFrequently: true })
    if (!context) {
      setAnalysisError('浏览器无法创建蒙版分析画布', token)
      return
    }

    context.clearRect(0, 0, width, height)
    context.drawImage(img, 0, 0, width, height)

    // This can throw SecurityError when the image server does not allow CORS.
    const pixels = context.getImageData(0, 0, width, height).data
    const total = width * height
    const foreground = new Uint8Array(total)
    const visited = new Uint8Array(total)
    const queue = new Int32Array(total)

    let foregroundCount = 0
    let edgePixelCount = 0

    // Pass 1: construct the full binary foreground bitmap.
    for (let index = 0; index < total; index++) {
      if (pixels[index * 4] <= 127) continue

      foreground[index] = 1
      foregroundCount++

      const x = index % width
      const y = Math.floor(index / width)
      if (x === 0 || y === 0 || x === width - 1 || y === height - 1) {
        edgePixelCount++
      }
    }

    if (token !== analysisToken) return

    if (foregroundCount === 0) {
      structure.value = {
        components: 0,
        dominant: 0,
        edge: 0,
        compactness: 0
      }
      analysisState.value = 'ready'
      analysisError.value = ''
      return
    }

    // Pass 2: perimeter is measured only after all foreground pixels exist.
    let perimeter = 0
    for (let index = 0; index < total; index++) {
      if (!foreground[index]) continue

      const x = index % width
      const y = Math.floor(index / width)

      if (x === 0 || !foreground[index - 1]) perimeter++
      if (x === width - 1 || !foreground[index + 1]) perimeter++
      if (y === 0 || !foreground[index - width]) perimeter++
      if (y === height - 1 || !foreground[index + width]) perimeter++
    }

    // Count 4-connected foreground regions and find the largest one.
    let components = 0
    let largestComponent = 0

    for (let index = 0; index < total; index++) {
      if (!foreground[index] || visited[index]) continue

      components++
      let head = 0
      let tail = 0
      queue[tail++] = index
      visited[index] = 1

      while (head < tail) {
        const currentIndex = queue[head++]
        const x = currentIndex % width

        const neighbors = [
          currentIndex >= width ? currentIndex - width : -1,
          currentIndex + width < total ? currentIndex + width : -1,
          x > 0 ? currentIndex - 1 : -1,
          x < width - 1 ? currentIndex + 1 : -1
        ]

        for (const neighbor of neighbors) {
          if (
            neighbor >= 0 &&
            foreground[neighbor] &&
            !visited[neighbor]
          ) {
            visited[neighbor] = 1
            queue[tail++] = neighbor
          }
        }
      }

      largestComponent = Math.max(largestComponent, tail)
    }

    if (token !== analysisToken) return

    structure.value = {
      components,
      dominant: largestComponent / foregroundCount * 100,
      edge: edgePixelCount / foregroundCount * 100,
      compactness: perimeter > 0
        ? 4 * Math.PI * foregroundCount / (perimeter * perimeter)
        : 0
    }
    analysisState.value = 'ready'
    analysisError.value = ''
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    const isCorsError = /taint|cross-origin|security/i.test(message)
    setAnalysisError(
      isCorsError
        ? '蒙版跨域读取受限，请检查后端 CORS 配置'
        : `蒙版分析失败：${message}`,
      token
    )
  }
}

function handleImageError(event: Event) {
  const img = event.target as HTMLImageElement
  if (img.getAttribute('src') !== maskUrl.value) return
  setAnalysisError('蒙版图片加载失败，请检查蒙版接口是否可访问', analysisToken)
}

watch(
  () => props.result?.mask_version,
  () => {
    stop()
    selected.value = Math.max(0, history.value.length - 1)
  },
  { immediate: true }
)

watch(
  maskUrl,
  () => {
    analysisToken++
    structure.value = null
    analysisError.value = ''
    analysisState.value = maskUrl.value ? 'loading' : 'idle'
  },
  { immediate: true }
)

watch(speed, () => {
  if (!playing.value) return
  stop()
  playing.value = true
  timer = setInterval(() => {
    if (selected.value >= history.value.length - 1) {
      stop()
    } else {
      selected.value++
    }
  }, 850 / speed.value)
})

onBeforeUnmount(() => {
  stop()
  analysisToken++
})
</script>

<template>
  <section v-if="result && history.length" class="iteration-card">
    <header class="iteration-heading">
      <div>
        <strong>迭代分析</strong>
        <small>GRABCUT CONVERGENCE</small>
      </div>
      <span class="iteration-count">{{ history.length }} / {{ result.iterations }}</span>
    </header>

    <div class="iteration-stats">
      <div>
        <b>{{ (current?.mask_change_rate ?? 0).toFixed(3) }}%</b>
        <small>蒙版变化率</small>
      </div>
      <div>
        <b>{{ ((current?.foreground_ratio ?? 0) * 100).toFixed(2) }}%</b>
        <small>前景比例</small>
      </div>
      <div>
        <b>{{ (current?.processing_time_ms ?? 0).toFixed(1) }}ms</b>
        <small>本轮耗时</small>
      </div>
    </div>

    <div class="iteration-preview">
      <img
        v-if="maskUrl"
        :src="maskUrl"
        :key="maskUrl"
        crossorigin="anonymous"
        alt="当前迭代蒙版预览"
        @load="analyzeMask"
        @error="handleImageError"
      />
      <span>第 {{ current?.iteration }} 轮蒙版</span>
    </div>

    <div class="iteration-playback">
      <button
        type="button"
        class="play-button"
        :disabled="history.length < 2"
        @click="togglePlayback"
      >
        {{ playing ? 'Ⅱ 暂停' : selected >= history.length - 1 ? '↻ 重新播放' : '▶ 播放迭代' }}
      </button>
      <label>
        速度
        <select v-model.number="speed" :disabled="playing">
          <option :value="0.5">0.5×</option>
          <option :value="1">1×</option>
          <option :value="1.5">1.5×</option>
          <option :value="2">2×</option>
        </select>
      </label>
      <span>{{ selected + 1 }} / {{ history.length }}</span>
    </div>

    <input
      v-model.number="selected"
      class="iteration-scrubber"
      aria-label="迭代回放进度"
      type="range"
      min="0"
      :max="history.length - 1"
      step="1"
      @pointerdown="stop"
    />

    <div class="iteration-timeline">
      <button
        v-for="(item, index) in history"
        :key="item.iteration"
        type="button"
        :class="{ active: selected === index }"
        @click="stop(); selected = index"
      >
        {{ item.iteration }}
      </button>
    </div>

    <div class="iteration-chart-wrap">
      <div class="chart-title">
        <span>蒙版变化率</span>
        <small>单位：%</small>
      </div>
      <svg viewBox="0 0 320 100" role="img" aria-label="逐轮蒙版变化率曲线">
        <line x1="8" y1="8" x2="8" y2="92" />
        <line x1="8" y1="92" x2="312" y2="92" />
        <polyline v-if="points" :points="points" />
        <circle
          v-for="(item, index) in history"
          :key="item.iteration"
          :cx="history.length === 1 ? 160 : 8 + index * 304 / (history.length - 1)"
          :cy="84 - item.mask_change_rate / maxRate * 76"
          r="3.5"
          :class="{ chosen: selected === index }"
          @click="stop(); selected = index"
        />
      </svg>
    </div>

    <div class="quality-check">
      <div class="quality-heading">
        <strong>蒙版结构辅助检查</strong>
        <small>非语义准确率评价</small>
      </div>

      <div class="quality-grid">
        <div>
          <b>{{ structure?.components ?? '—' }}</b>
          <small>连通区域数</small>
          <em>{{ dominantLabel }}</em>
        </div>
        <div>
          <b>{{ structure ? `${structure.dominant.toFixed(1)}%` : '—' }}</b>
          <small>最大主体占比</small>
          <em>{{ edgeLabel }}</em>
        </div>
        <div>
          <b>{{ structure ? `${structure.edge.toFixed(2)}%` : '—' }}</b>
          <small>触及图像边缘</small>
          <em>边界辅助指标</em>
        </div>
        <div>
          <b>{{ structure ? structure.compactness.toFixed(3) : '—' }}</b>
          <small>轮廓紧致度</small>
          <em>形状描述量</em>
        </div>
      </div>

      <p v-if="analysisState === 'loading'" class="analysis-message">
        正在分析当前迭代蒙版…
      </p>
      <p v-else-if="analysisState === 'error'" class="analysis-message error">
        {{ analysisError }}
      </p>
      <p v-else>
        根据缩略蒙版统计连通区域与边缘接触情况，可辅助发现零散噪点或主体贴边；不能替代人工检查或带标注数据的 IoU 评价。
      </p>
    </div>

    <div class="iteration-footer">
      <span>{{ result.stop_reason }}</span>
      <span>总耗时 {{ result.processing_time_ms.toFixed(1) }} ms</span>
    </div>
  </section>
</template>

<style scoped>
.iteration-card{padding:14px;border:1px solid #c5a47d;border-radius:12px;background:linear-gradient(145deg,#fbf0df,#f1dfc5);color:#503019;box-shadow:0 5px 16px #62432312}.iteration-heading,.iteration-stats,.chart-title,.iteration-footer{display:flex;justify-content:space-between;align-items:center;gap:8px}.iteration-heading strong{display:block;font-size:14px}.iteration-heading small,.iteration-stats small,.chart-title small{display:block;color:#8b6b4d;font-size:10px;letter-spacing:.06em}.iteration-count{padding:4px 8px;border-radius:20px;background:#e9d5b7;color:#765333;font-size:11px;font-variant-numeric:tabular-nums}.iteration-stats{margin:12px 0}.iteration-stats>div{flex:1;min-width:0;padding:8px 5px;border-radius:8px;background:#fff8ed;text-align:center}.iteration-stats b{display:block;font-size:14px;font-variant-numeric:tabular-nums}.iteration-preview{position:relative;display:grid;place-items:center;min-height:132px;overflow:hidden;border:1px solid #d5bd9b;border-radius:8px;background:repeating-conic-gradient(#ddd 0% 25%,#fff 0% 50%) 50%/16px 16px}.iteration-preview img{width:100%;height:170px;object-fit:contain}.iteration-preview span{position:absolute;left:8px;bottom:7px;padding:4px 7px;border-radius:5px;background:#503019d9;color:#fff6e7;font-size:10px}.iteration-playback{display:flex;align-items:center;gap:9px;margin-top:9px;color:#765333;font-size:11px}.play-button{padding:6px 10px;border:1px solid #b28b50;border-radius:7px;background:linear-gradient(#fff8ed,#ead5b6);color:#604225;font-weight:650;cursor:pointer}.play-button:hover:not(:disabled){box-shadow:0 2px 8px #805a3033;transform:translateY(-1px)}.play-button:disabled{opacity:.45;cursor:not-allowed}.iteration-playback label{display:flex;align-items:center;gap:4px}.iteration-playback select{padding:4px;border:1px solid #d1b48d;border-radius:6px;background:#fff8ed;color:#604225}.iteration-playback>span{margin-left:auto;font-variant-numeric:tabular-nums}.iteration-scrubber{display:block;width:100%;margin:8px 0 0;accent-color:#78924d;cursor:pointer}.iteration-timeline{display:flex;gap:5px;overflow-x:auto;padding:8px 0}.iteration-timeline button{flex:0 0 28px;height:27px;padding:0;border:1px solid #c9ad88;border-radius:7px;background:#fff7e9;color:#765333;font-size:11px;cursor:pointer}.iteration-timeline button.active{border-color:#6f8a4b;background:#6f8a4b;color:#fff}.iteration-chart-wrap{padding:9px 10px 4px;border-radius:8px;background:#fff8ed}.chart-title{font-size:11px;color:#765333}.iteration-chart-wrap svg{display:block;width:100%;height:95px;overflow:visible}.iteration-chart-wrap line{stroke:#d9c5a9;stroke-width:1}.iteration-chart-wrap polyline{fill:none;stroke:#8d7047;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round}.iteration-chart-wrap circle{fill:#b28b59;cursor:pointer}.iteration-chart-wrap circle.chosen{fill:#6f8a4b;stroke:#fff;stroke-width:2}.quality-check{margin-top:10px;padding:10px;border:1px solid #dfc7a5;border-radius:8px;background:#fff8ed}.quality-heading{display:flex;justify-content:space-between;align-items:center;gap:6px}.quality-heading strong{font-size:11px}.quality-heading small{font-size:9px;color:#967a5c}.quality-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:8px}.quality-grid>div{min-width:0;padding:7px 4px;border-radius:7px;background:#f5e8d4;text-align:center}.quality-grid b{display:block;font-size:13px;font-variant-numeric:tabular-nums}.quality-grid small,.quality-grid em{display:block;font-size:9px;color:#876849;font-style:normal}.quality-grid em{margin-top:3px;color:#668044}.quality-check p{margin:8px 0 0;font-size:9px;line-height:1.5;color:#927759}.quality-check .analysis-message{color:#80613f}.quality-check .analysis-message.error{color:#a94335}.iteration-footer{margin-top:10px;color:#856749;font-size:10px;line-height:1.4}.iteration-footer span:first-child{max-width:65%}
@media(prefers-reduced-motion:no-preference){.iteration-preview img{animation:maskReveal .28s ease-out}@keyframes maskReveal{from{opacity:.35;transform:translateY(4px)}to{opacity:1;transform:translateY(0)}}}
</style>
