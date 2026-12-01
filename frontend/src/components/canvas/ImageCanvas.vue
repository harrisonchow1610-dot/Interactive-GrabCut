<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Point, Rectangle, Stroke, ToolType } from '../../types'

const props = defineProps<{
    src: string
    width: number
    height: number
    tool: ToolType
    rectangle: Rectangle | null
    strokes: Stroke[]
    radius: number
    disabled: boolean
    displayMode: 'original' | 'annotation' | 'overlay' | 'result' | 'compare'
    showAnnotations: boolean
    resultSrc: string
    maskSrc: string
    comparePosition: number
    overlayOpacity: number
}>()
const emit = defineEmits<{
    (e: 'rectangle', value: Rectangle): void
    (e: 'stroke', value: Stroke): void
    (e: 'erase', value: { points: Point[]; radius: number }): void
    (e: 'radius', value: number): void
    (e: 'error', value: string): void
}>()
const svg = ref<SVGSVGElement | null>(null)
const hoverPoint = ref<Point | null>(null)
const brushActive = computed(() => !props.disabled && (['foreground', 'background', 'eraser'].includes(props.tool)) && ['annotation', 'overlay'].includes(props.displayMode))
const editingMode = computed(() => ['annotation', 'overlay'].includes(props.displayMode))
const eraseDraft = ref<{ points: Point[]; radius: number } | null>(null)
const cursorRadius = computed(() => draftStroke.value?.radius ?? eraseDraft.value?.radius ?? props.radius)
const lensView = computed(() => { const p = hoverPoint.value; const w = Math.min(props.width, 64), h = Math.min(props.height, 64); return p ? `${Math.max(0, Math.min(props.width-w, p.x-w/2))} ${Math.max(0, Math.min(props.height-h, p.y-h/2))} ${w} ${h}` : `0 0 ${w} ${h}` })
const draftRect = ref<Rectangle | null>(null)
const draftStroke = ref<Stroke | null>(null)
const zoom = ref(1)
const offset = ref({ x: 0, y: 0 })
let pointer: number | null = null
let start: Point | null = null
let panStart: Point | null = null
let mode: ToolType | null = null
const visibleRect = computed(() => draftRect.value ?? props.rectangle)
const visibleStrokes = computed(() => draftStroke.value ? [...props.strokes, draftStroke.value] : props.strokes)
const transform = computed(() => `translate(${offset.value.x}px, ${offset.value.y}px) scale(${zoom.value})`)
const cursor = computed(() => props.disabled ? 'wait' : props.tool === 'pan' ? 'grab' : props.tool === 'zoom' ? 'zoom-in' : brushActive.value ? 'none' : editingMode.value ? 'crosshair' : 'default')

function clearDraft() {
    pointer = null
    start = null
    panStart = null
    mode = null
    draftRect.value = null
    draftStroke.value = null
    eraseDraft.value = null
}
watch(() => props.src, () => { clearDraft(); zoom.value = 1; offset.value = { x: 0, y: 0 } })
watch(() => props.disabled, value => { if (value) { clearDraft(); hoverPoint.value = null } })
watch(() => props.tool, () => { clearDraft(); hoverPoint.value = null })
watch(() => props.displayMode, () => { clearDraft(); hoverPoint.value = null })
function point(event: PointerEvent): Point {
    const box = svg.value!.getBoundingClientRect()
    return {
        x: Math.max(0, Math.min(props.width - 1, Math.floor((event.clientX - box.left) * props.width / box.width))),
        y: Math.max(0, Math.min(props.height - 1, Math.floor((event.clientY - box.top) * props.height / box.height)))
    }
}
function setZoom(next: number) {
    const bounds = svg.value?.getBoundingClientRect()
    const oldZoom = zoom.value
    zoom.value = Math.min(5, Math.max(1, next))
    if (bounds) {
        const mx = bounds.width / oldZoom * (zoom.value - 1) / 2
        const my = bounds.height / oldZoom * (zoom.value - 1) / 2
        offset.value = { x: Math.max(-mx, Math.min(mx, offset.value.x)), y: Math.max(-my, Math.min(my, offset.value.y)) }
    }
    if (zoom.value === 1) offset.value = { x: 0, y: 0 }
}
function wheel(event: WheelEvent) {
    if (props.disabled || pointer !== null || event.deltaY === 0) return
    if (brushActive.value) { event.preventDefault(); emit('radius', Math.max(1, Math.min(200, props.radius + (event.deltaY < 0 ? 1 : -1) * Math.max(1, Math.round(props.radius * 0.12))))); return }
    if (props.tool !== 'zoom') return
    event.preventDefault()
    setZoom(zoom.value * (event.deltaY < 0 ? 1.15 : 1 / 1.15))
}
function down(event: PointerEvent) {
    if (props.disabled || pointer !== null || event.button !== 0 || !svg.value) return
    if (props.tool === 'magnifier') return
    if (!editingMode.value && props.tool !== 'pan' && props.tool !== 'zoom') return
    if (props.tool === 'zoom') { setZoom(zoom.value * (event.shiftKey ? 0.8 : 1.25)); return }
    if ((props.tool === 'foreground' || props.tool === 'background') && !props.rectangle) {
        emit('error', '请先绘制矩形选区，再添加画笔标注')
        return
    }
    if (props.tool === 'foreground' || props.tool === 'background') {
        if (props.strokes.length >= 300 || props.strokes.reduce((n, s) => n + s.points.length, 0) >= 50000) {
            emit('error', '标注数量已达上限，请撤销部分标注或重置画布'); return
        }
    }
    event.preventDefault()
    pointer = event.pointerId
    mode = props.tool
    svg.value.setPointerCapture(pointer)
    if (mode === 'pan') { panStart = { x: event.clientX, y: event.clientY }; return }
    start = point(event)
    if (mode === 'rectangle') draftRect.value = { ...start, width: 1, height: 1 }
    else if (mode === 'eraser') eraseDraft.value = { points: [start], radius: props.radius }
    else if (mode === 'foreground' || mode === 'background') draftStroke.value = { id: crypto.randomUUID(), type: mode, radius: props.radius, points: [start] }
}
function move(event: PointerEvent) {
    if ((brushActive.value || props.tool === 'magnifier') && !props.disabled && svg.value && event.pointerType !== 'touch') {
        const b = svg.value.getBoundingClientRect()
        hoverPoint.value = event.clientX >= b.left && event.clientX <= b.right && event.clientY >= b.top && event.clientY <= b.bottom ? point(event) : null
    } else hoverPoint.value = null
    if (event.pointerId !== pointer || props.disabled) return
    if (mode === 'pan' && panStart) {
        const dx = event.clientX - panStart.x, dy = event.clientY - panStart.y
        const bounds = svg.value!.getBoundingClientRect()
        const mx = bounds.width * (zoom.value - 1) / (2 * zoom.value), my = bounds.height * (zoom.value - 1) / (2 * zoom.value)
        offset.value = { x: Math.max(-mx, Math.min(mx, offset.value.x + dx)), y: Math.max(-my, Math.min(my, offset.value.y + dy)) }
        panStart = { x: event.clientX, y: event.clientY }
        return
    }
    if (!start) return
    const p = point(event)
    if (mode === 'rectangle') draftRect.value = { x: Math.min(start.x, p.x), y: Math.min(start.y, p.y), width: Math.abs(start.x - p.x) + 1, height: Math.abs(start.y - p.y) + 1 }
    if (eraseDraft.value) { const pts = eraseDraft.value.points; const last = pts[pts.length-1]; if (last && (last.x !== p.x || last.y !== p.y) && pts.length < 5000) pts.push(p) }
    if (draftStroke.value) {
        const points = draftStroke.value.points
        const last = points[points.length - 1]
        if (last && (last.x !== p.x || last.y !== p.y) && points.length < 50000 - props.strokes.reduce((n, s) => n + s.points.length, 0)) points.push(p)
    }
}
function up(event: PointerEvent) {
    if (event.pointerId !== pointer) return
    move(event)
    const r = draftRect.value, s = draftStroke.value, erased = eraseDraft.value
    clearDraft()
    if (r) {
        if (r.width < 5 || r.height < 5 || (r.width === props.width && r.height === props.height)) emit('error', '选区至少为 5×5 像素，且应保留部分背景')
        else emit('rectangle', r)
    }
    if (s) emit('stroke', s)
    if (erased) emit('erase', erased)
}
function cancel(event: PointerEvent) { if (event.pointerId === pointer) clearDraft() }
function strokeColor(s: Stroke) { return s.type === 'foreground' ? '#59a83d' : '#d34d43' }
</script>

<template>
    <div class="canvas-viewport" :style="{ cursor }" @wheel="wheel">
        <div class="canvas-content" :style="{ transform }">
            <img :src="src" alt="当前待分割照片" draggable="false" @error="emit('error', '图片显示失败')" />
            <div v-if="displayMode === 'result' && resultSrc" class="result-layer"><img :src="resultSrc" alt="分割结果" /></div>
            <div v-if="displayMode === 'compare' && resultSrc" class="result-layer" :style="{ clipPath: `inset(0 0 0 ${comparePosition}%)` }"><img :src="resultSrc" alt="分割结果" /></div>
            <div v-if="displayMode === 'compare' && resultSrc" class="comparison-divider" :style="{ left: `${comparePosition}%` }" />
            <div v-if="displayMode === 'overlay' && maskSrc" class="mask-overlay" :style="{ maskImage: `url('${maskSrc}')`, opacity: overlayOpacity }" />
            <svg ref="svg" class="annotation-layer" :viewBox="`0 0 ${width} ${height}`" preserveAspectRatio="none" aria-label="图像标注区域" @pointerdown="down" @pointermove="move" @pointerleave="hoverPoint = null" @pointerup="up" @pointercancel="cancel" @lostpointercapture="cancel">
                <rect :width="width" :height="height" fill="transparent" pointer-events="all" />
                <rect v-if="editingMode && showAnnotations && visibleRect" :x="visibleRect.x" :y="visibleRect.y" :width="visibleRect.width" :height="visibleRect.height" fill="none" stroke="#fff9e5" stroke-width="2" stroke-dasharray="7 4" vector-effect="non-scaling-stroke" class="selection-outline" />
                <g v-for="s in (editingMode && showAnnotations ? visibleStrokes : [])" :key="s.id" opacity="0.82">
                    <polyline v-if="s.points.length > 1" :points="s.points.map(p => `${p.x},${p.y}`).join(' ')" fill="none" :stroke="strokeColor(s)" :stroke-width="s.radius * 2" stroke-linejoin="round" stroke-linecap="round" />
                    <circle v-else-if="s.points[0]" :cx="s.points[0].x" :cy="s.points[0].y" :r="s.radius" :fill="strokeColor(s)" />
                </g>
                <g v-if="brushActive && hoverPoint" pointer-events="none">
                    <circle :cx="hoverPoint.x" :cy="hoverPoint.y" :r="cursorRadius" fill="none" stroke="#fff9ed" stroke-width="3" vector-effect="non-scaling-stroke" />
                    <circle :cx="hoverPoint.x" :cy="hoverPoint.y" :r="cursorRadius" fill="none" :stroke="tool === 'eraser' ? '#896b51' : tool === 'foreground' ? '#56833b' : '#b84939'" stroke-width="1.5" vector-effect="non-scaling-stroke" />
                </g>
            </svg>
        </div>
        <aside v-if="tool === 'magnifier' && hoverPoint && !disabled" class="detail-lens" aria-label="局部放大镜">
            <svg :viewBox="lensView" preserveAspectRatio="xMidYMid meet" width="160" height="160">
                <image :href="src" :width="width" :height="height" />
                <g v-if="showAnnotations && editingMode" opacity="0.82">
                    <polyline v-for="s in strokes.filter(s => s.points.length > 1)" :key="s.id" :points="s.points.map(p => `${p.x},${p.y}`).join(' ')" fill="none" :stroke="strokeColor(s)" :stroke-width="s.radius * 2" stroke-linecap="round" stroke-linejoin="round" />
                    <circle v-for="s in strokes.filter(s => s.points.length === 1)" :key="s.id" :cx="s.points[0]?.x" :cy="s.points[0]?.y" :r="s.radius" :fill="strokeColor(s)" />
                </g>
                <path :d="`M${hoverPoint.x-3} ${hoverPoint.y} h6 M${hoverPoint.x} ${hoverPoint.y-3} v6`" stroke="white" stroke-width="1" fill="none" />
            </svg><small>原图细节 · {{ hoverPoint.x }}, {{ hoverPoint.y }}</small>
        </aside>
        <div v-if="zoom > 1 || tool === 'zoom'" class="zoom-controls" @pointerdown.stop>
            <button type="button" :disabled="disabled || zoom <= 1" aria-label="缩小" @click="setZoom(zoom / 1.25)">−</button>
            <button type="button" :disabled="disabled" title="恢复适应画板" @click="setZoom(1)">{{ Math.round(zoom * 100) }}%</button>
            <button type="button" :disabled="disabled || zoom >= 5" aria-label="放大" @click="setZoom(zoom * 1.25)">+</button>
        </div>
    </div>
</template>

<style scoped>
.canvas-viewport { position: absolute; inset: 0; overflow: hidden; touch-action: none; }
.canvas-content { position: absolute; inset: 0; transform-origin: center; }
.canvas-content img { display: block; width: 100%; height: 100%; object-fit: fill; pointer-events: none; }
.annotation-layer { position: absolute; inset: 0; width: 100%; height: 100%; touch-action: none; }
.selection-outline { filter: drop-shadow(0 0 1px #342415); }
.zoom-controls { position: absolute; bottom: 8px; right: 8px; display: flex; gap: 2px; padding: 3px; background: #fff6e7ed; border: 1px solid #c39b50; border-radius: 6px; box-shadow: 0 2px 8px #50301933; }
.zoom-controls button { border: 0; background: transparent; color: #503019; padding: 4px 8px; font-size: 12px; cursor: pointer; }
.zoom-controls button:hover:not(:disabled) { background: #ead5b8; border-radius: 3px; }
 .result-layer, .mask-overlay { position:absolute; inset:0; pointer-events:none; }
.result-layer { background: repeating-conic-gradient(#e1d7c8 0% 25%, #faf4e9 0% 50%) 0 0 / 16px 16px; }
.mask-overlay { background:#72c45a; mask-size:100% 100%; mask-repeat:no-repeat; mask-mode:luminance; }
.comparison-divider { position:absolute; top:0; bottom:0; width:2px; background:#fff6e7; box-shadow:0 0 3px #503019; pointer-events:none; }
 .detail-lens { position:absolute; top:8px; right:8px; width:170px; padding:4px; background:#fff6e7; border:2px solid #c39b50; border-radius:10px; box-shadow:0 5px 18px #30201088; pointer-events:none; z-index:4; text-align:center; color:#503019; }
.detail-lens svg { display:block; width:100%; height:auto; background:#322318; }
.detail-lens small { font-size:10px; }
</style>
