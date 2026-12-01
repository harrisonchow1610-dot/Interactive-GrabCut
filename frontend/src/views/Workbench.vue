
<script setup lang="ts">
import {
    ref,
    computed,
    onMounted,
    onBeforeUnmount,
    nextTick,
    watch
} from 'vue'

import {
    X,
    CheckCircle2,
    LoaderCircle,
    AlertCircle,
    Settings2,
    Activity,
    Images,
    Play,
    RotateCcw,
    GripVertical
} from '@lucide/vue'

import TopToolbar from '../components/layout/TopToolbar.vue'
import PleinAirBackdrop from '../components/background/PleinAirBackdrop.vue'
import NewProjectDialog from '../components/home/NewProjectDialog.vue'

import PencilCase from '../components/tools/PencilCase.vue'

import UploadPocket from '../components/common/UploadPocket.vue'
import ImageCanvas from '../components/canvas/ImageCanvas.vue'
import PreviewDialog from '../components/preview/PreviewDialog.vue'
import MaskOptimization from '../components/settings/MaskOptimization.vue'
import IterationAnalysis from '../components/settings/IterationAnalysis.vue'
import { defaultPostprocessOptions, optimizeMask, releaseOptimized, type OptimizedMask, type PostprocessOptions } from '../api/postprocess'
import { eraseStrokes } from '../components/canvas/eraseStrokes'

import {
    uploadImage,
    deleteSession,
    getOriginalImageUrl,
    getMaskUrl,
    getResultUrl,
    initializeSegmentation,
    refineSegmentation
} from '../api/grabcut'

import { API_BASE_URL, getErrorMessage } from '../api/client'

import type {
    SessionInfo,
    SegmentationResult
} from '../api/grabcut'

import type { ToolType, Rectangle, Stroke, Point } from '../types'
import { saveProject, type ProjectData } from '../composables/projectFile'
import { createEmptyLocalProject, saveLocalProject } from '../composables/projectLibrary'

const props = defineProps<{initialProject?:ProjectData|null;initialProjectName?:string}>()
const emit = defineEmits<{(e:'home'):void;(e:'open-library'):void}>()
const photoPocket = ref<InstanceType<typeof UploadPocket>|null>(null)
const activeProjectFile = ref<File|null>(null)
const projectWorking = ref(false)
const projectNotice = ref('')
const projectName = ref(props.initialProjectName || props.initialProject?.name || '')
const projectLibraryId = ref(props.initialProject?.libraryId || '')
const newProjectDialog = ref<InstanceType<typeof NewProjectDialog>|null>(null)
const projectAction = ref<'reset'|'new'|'home'|'open'>('reset')
let pendingProject:ProjectData|null = null


/* ====================================
   1. 工作台状态
==================================== */

const activeTool = ref<ToolType>('rectangle')

const session = ref<SessionInfo | null>(null)

const result = ref<SegmentationResult | null>(null)
const optimizing = ref(false)
const optimized = ref<OptimizedMask | null>(null)
const postOptions = ref<PostprocessOptions>(defaultPostprocessOptions())
const appliedOptions = ref<PostprocessOptions | null>(null)
let postGeneration = 0
function clearOptimized(resetParameters = false) {
    postGeneration++
    releaseOptimized(optimized.value)
    optimized.value = null
    appliedOptions.value = null
    if (resetParameters) postOptions.value = defaultPostprocessOptions()
}
watch(result, () => clearOptimized(), {flush:'sync'})
watch(session, () => clearOptimized(true), {flush:'sync'})
async function applyOptimization() {
    if (busy.value || !session.value || !result.value) return
    const generation = ++postGeneration
    const options = {...postOptions.value}
    const original = imageUrl.value
    const rawMask = getMaskUrl(result.value)
    optimizing.value = true
    errorMessage.value = ''
    try {
        const value = await optimizeMask(original, rawMask, options)
        if (generation !== postGeneration) { releaseOptimized(value); return }
        releaseOptimized(optimized.value)
        optimized.value = value
        appliedOptions.value = options
    } catch (error) {
        if (generation === postGeneration) errorMessage.value = getErrorMessage(error)
    } finally {
        optimizing.value = false
    }
}
function restoreRawMask() {
    if (!busy.value) clearOptimized(true)
}
type DisplayMode = 'original' | 'annotation' | 'overlay' | 'result' | 'compare'
const displayMode = ref<DisplayMode>('annotation')
const showAnnotations = ref(true)
const comparePosition = ref(50)
const overlayOpacity = ref(0.35)
const displayModes: {value: DisplayMode; label: string; needsResult: boolean}[] = [
    {value:'original',label:'原图',needsResult:false},
    {value:'annotation',label:'标注',needsResult:false},
    {value:'overlay',label:'蒙版叠加',needsResult:true},
    {value:'result',label:'分割结果',needsResult:true},
    {value:'compare',label:'前后对比',needsResult:true}
]
watch(result, value => { if (!value && !['original','annotation'].includes(displayMode.value)) displayMode.value = 'annotation' })
watch(session, () => { displayMode.value = 'annotation'; showAnnotations.value = true; comparePosition.value = 50 })
watch(activeTool, tool => { if (['rectangle','foreground','background','eraser'].includes(tool)) { if (!['annotation','overlay'].includes(displayMode.value)) displayMode.value = 'annotation'; showAnnotations.value = true } })

const uploading = ref(false)
const resetting = ref(false)
const exporting = ref(false)
const segmenting = ref(false)
const serverInitialized = ref(false)
const hasRunSegmentation = ref(false)
interface Snapshot { rectangle: Rectangle | null; strokes: Stroke[] }
const history = ref<Snapshot[]>([{ rectangle: null, strokes: [] }])
const historyIndex = ref(0)
const edit = computed(() => history.value[historyIndex.value]!)
const canUndo = computed(() => historyIndex.value > 0 && !busy.value)
const canRedo = computed(() => historyIndex.value < history.value.length - 1 && !busy.value)
const canClear = computed(() => !!edit.value.rectangle && !busy.value)
function resetHistory() {
    history.value = [{ rectangle: null, strokes: [] }]
    historyIndex.value = 0
    serverInitialized.value = false
    hasRunSegmentation.value = false
}
function commit(snapshot: Snapshot) {
    if (busy.value || !session.value) return
    const next = [...history.value.slice(0, historyIndex.value + 1), snapshot]
    history.value = next.slice(-80)
    historyIndex.value = history.value.length - 1
    result.value = null
    errorMessage.value = ''
}
function setRectangle(rectangle: Rectangle) {
    commit({ rectangle, strokes: [] })
}
function addStroke(stroke: Stroke) {
    if (!edit.value.rectangle) return
    commit({ rectangle: edit.value.rectangle, strokes: [...edit.value.strokes, stroke] })
}
function eraseAnnotation(value: {points: Point[]; radius: number}) {
    if (busy.value || !edit.value.rectangle) return
    try {
        const next = eraseStrokes(edit.value.strokes, value.points, value.radius)
        if (next !== edit.value.strokes) commit({rectangle: edit.value.rectangle, strokes: next})
    } catch (error) { errorMessage.value = getErrorMessage(error) }
}
const previewKind = ref<'original' | 'mask' | 'result' | null>(null)
function undo() {
    if (!canUndo.value) return
    historyIndex.value--
    result.value = null
    errorMessage.value = ''
    if (hasRunSegmentation.value && edit.value.rectangle) void segment()
}
function redo() {
    if (!canRedo.value) return
    historyIndex.value++
    result.value = null
    errorMessage.value = ''
    if (hasRunSegmentation.value && edit.value.rectangle) void segment()
}
function clearCanvas() {
    if (!canClear.value) return
    commit({ rectangle: null, strokes: [] })
    activeTool.value = 'rectangle'
}
async function segment() {
    if (busy.value || !session.value || !edit.value.rectangle) return
    const id = session.value.session_id
    const { rectangle, strokes } = edit.value
    segmenting.value = true
    errorMessage.value = ''
    result.value = null
    try {
        const iterationOptions = {
            adaptive: adaptiveIterations.value,
            convergence_threshold: convergenceThreshold.value,
            stable_iterations: stableIterations.value
        }
        // One request per user action: when strokes exist, the backend can
        // initialize directly from the rectangle + hard foreground/background labels.
        result.value = strokes.length
            ? await refineSegmentation(id, rectangle, strokes, iterations.value, iterationOptions)
            : await initializeSegmentation(id, rectangle, iterations.value, iterationOptions)
        serverInitialized.value = true
        hasRunSegmentation.value = true
    } catch (error) {
        errorMessage.value = getErrorMessage(error)
        serverInitialized.value = false
    } finally {
        segmenting.value = false
    }
}
function handleShortcut(event: KeyboardEvent) {
    if (event.isComposing || busy.value || !session.value || resetDialog.value?.open || previewKind.value) return
    if (event.target instanceof HTMLElement && (event.target.matches('input, textarea, select') || event.target.isContentEditable)) return
    const key = event.key.toLowerCase()
    if (event.ctrlKey || event.metaKey) {
        if (key === 'z') { event.preventDefault(); event.shiftKey ? redo() : undo() }
        else if (key === 'y') { event.preventDefault(); redo() }
        return
    }
    if (event.altKey) return
    const shortcuts: Partial<Record<string, ToolType>> = { r: 'rectangle', f: 'foreground', b: 'background', h: 'pan', z: 'zoom', e: 'eraser', m: 'magnifier' }
    const tool = shortcuts[key]
    if (tool) { event.preventDefault(); activeTool.value = tool }
}

const photoFlying = ref(false)
const clipOpened = ref(false)
const clipSettling = ref(false)

const errorMessage = ref('')

const iterations = ref(5)
const adaptiveIterations = ref(false)
const convergenceThreshold = ref(0.5)
const stableIterations = ref(2)
const brushRadius = ref(15)

const photoCount = ref(0)
const pocketVersion = ref(0)

const resetDialog =
    ref<HTMLDialogElement | null>(null)

const workspace =
    ref<HTMLElement | null>(null)

const drawingPaper =
    ref<HTMLElement | null>(null)


const sidebarWidth = ref(310)

const resizing = ref(false)

const boardWidth = ref(0)
const boardHeight = ref(0)

let resizeObserver: ResizeObserver | null = null

let settleTimer: number | undefined

let resizeStartX = 0
let resizeStartWidth = 0

const toolNames: Record<ToolType, string> = {
    rectangle: '矩形选区',
    foreground: '前景画笔',
    background: '背景画笔',
    pan: '平移画布',
    zoom: '缩放画布',
    eraser: '橡皮擦',
    magnifier: '局部放大镜'
}


/* ====================================
   2. 计算属性
==================================== */

const busy = computed(() =>
    projectWorking.value ||
    uploading.value ||
    resetting.value ||
    exporting.value ||
    photoFlying.value ||
    segmenting.value ||
    optimizing.value
)

const imageUrl = computed(() =>
    session.value
        ? getOriginalImageUrl(
            session.value.session_id
        )
        : ''
)

const maskUrl = computed(() =>
    optimized.value?.maskUrl || (result.value ? getMaskUrl(result.value) : '')
)

const resultUrl = computed(() =>
    optimized.value?.resultUrl || (result.value ? getResultUrl(result.value) : '')
)

const imageDimensions = computed(() =>
    session.value
        ? `${session.value.width} × ${session.value.height}`
        : '未载入图像'
)

const processingTime = computed(() =>
    result.value
        ? `${(
            result.value.processing_time_ms / 1000
        ).toFixed(3)} s`
        : '—'
)

/*
 * 照片按照原始宽高比显示，
 * 并且顶部靠近黄铜夹片。
 */

const mountedPhotoStyle = computed(() => {
    if (!session.value) {
        return {
            width: '0px',
            height: '0px'
        }
    }

    const availableWidth =
        Math.max(1, boardWidth.value - 24)

    const availableHeight =
        Math.max(1, boardHeight.value - (window.innerHeight <= 740 ? 230 : 260) - (boardWidth.value < 430 ? 32 : 0))

    const scale = Math.min(
        availableWidth / session.value.width,
        availableHeight / session.value.height
    )

    return {
        width:
            `${session.value.width * scale}px`,

        height:
            `${session.value.height * scale}px`
    }
})

const statusText = computed(() => {
    if (projectWorking.value) return '正在处理项目文件'
    if (optimizing.value) return '正在优化蒙版'
    if (segmenting.value) return '正在计算 GrabCut'

    if (resetting.value) return '正在重置'

    if (uploading.value) return '正在载入照片'

    if (photoFlying.value) return '正在装夹照片'

    if (exporting.value) return '正在导出'

    if (errorMessage.value) return '操作失败'

    if (optimized.value) return '蒙版优化完成'
    if (result.value) return '分割完成'

    if (edit.value.rectangle) return '标注已更新，待分割'

    if (session.value) return '照片已装夹'

    if (photoCount.value > 0) {
        return '请选择照片'
    }

    return '系统就绪'
})


/* ====================================
   3. 画板尺寸监测
==================================== */

function measureBoard() {
    if (!drawingPaper.value) return

    const bounds =
        drawingPaper.value.getBoundingClientRect()

    boardWidth.value = bounds.width

    boardHeight.value = bounds.height
}

onMounted(() => {
    window.addEventListener('keydown', handleShortcut)
    window.addEventListener('pagehide', releaseOnPageHide)
    resizeObserver = new ResizeObserver(
        measureBoard
    )

    if (drawingPaper.value) {
        resizeObserver.observe(
            drawingPaper.value
        )
    }

    measureBoard()
    if (props.initialProject) void restoreProject(props.initialProject)
})


/* ====================================
   4. 拖拽调整画板宽度
==================================== */

function getMaximumSidebarWidth(): number {
    if (!workspace.value) return 460

    const bodyWidth =
        workspace.value.clientWidth

    const pouch =
        workspace.value.querySelector<HTMLElement>(
            '.pencil-case'
        )

    const pouchWidth =
        pouch?.getBoundingClientRect().width || 72

    return Math.max(
        220,
        Math.min(
            520,
            bodyWidth - pouchWidth - 380
        )
    )
}

function setSidebarWidth(width: number) {
    sidebarWidth.value = Math.min(
        getMaximumSidebarWidth(),
        Math.max(220, width)
    )
}

function startResize(event: PointerEvent) {
    if (busy.value) return

    if (
        event.pointerType === 'mouse' &&
        event.button !== 0
    ) {
        return
    }

    event.preventDefault()

    resizing.value = true

    resizeStartX = event.clientX

    resizeStartWidth =
        sidebarWidth.value

    document.body.classList.add(
        'is-resizing'
    )

    window.addEventListener(
        'pointermove',
        handleResize
    )

    window.addEventListener(
        'pointerup',
        stopResize
    )

    window.addEventListener(
        'pointercancel',
        stopResize
    )

    window.addEventListener(
        'blur',
        stopResize
    )
}

function handleResize(event: PointerEvent) {
    if (!resizing.value) return

    const delta =
        resizeStartX - event.clientX

    setSidebarWidth(
        resizeStartWidth + delta
    )
}

function stopResize() {
    resizing.value = false

    document.body.classList.remove(
        'is-resizing'
    )

    window.removeEventListener(
        'pointermove',
        handleResize
    )

    window.removeEventListener(
        'pointerup',
        stopResize
    )

    window.removeEventListener(
        'pointercancel',
        stopResize
    )

    window.removeEventListener(
        'blur',
        stopResize
    )
}

function handleResizeKey(event: KeyboardEvent) {
    if (busy.value) return

    if (event.key === 'ArrowLeft') {
        event.preventDefault()

        setSidebarWidth(
            sidebarWidth.value + 20
        )
    }

    if (event.key === 'ArrowRight') {
        event.preventDefault()

        setSidebarWidth(
            sidebarWidth.value - 20
        )
    }
}

function resetBoardWidth() {
    if (!busy.value) {
        setSidebarWidth(310)
    }
}


/* ====================================
   5. 图片预加载
==================================== */

function preloadImage(url: string) {
    return new Promise<void>((resolve, reject) => {

        const image = new window.Image()

        const timeout = window.setTimeout(() => {
            image.onload = null
            image.onerror = null

            reject(
                new Error('图片加载超时')
            )
        }, 15000)

        image.onload = () => {
            window.clearTimeout(timeout)

            resolve()
        }

        image.onerror = () => {
            window.clearTimeout(timeout)

            reject(
                new Error('图片加载失败')
            )
        }

        image.src = url
    })
}


/* ====================================
   6. 图片上传
==================================== */

const pendingSessionCleanup = new Set<string>()

async function releaseSession(id: string): Promise<void> {
    pendingSessionCleanup.add(id)
    try {
        await deleteSession(id)
        pendingSessionCleanup.delete(id)
    } catch (error) {
        // An already expired/deleted session needs no further cleanup.
        if ((error as { response?: { status?: number } })?.response?.status === 404) {
            pendingSessionCleanup.delete(id)
            return
        }
        console.warn('会话清理失败，将在下次切换时重试', error)
    }
}

function releaseOnPageHide(event: PageTransitionEvent) {
    if (event.persisted) return
    const ids = new Set(pendingSessionCleanup)
    if (session.value) ids.add(session.value.session_id)
    for (const id of ids) {
        void fetch(`${API_BASE_URL}/sessions/${encodeURIComponent(id)}`, {
            method: 'DELETE', keepalive: true
        }).catch(() => {})
    }
}

async function handleUpload(
    file: File
): Promise<boolean> {
    if (
        uploading.value ||
        resetting.value ||
        exporting.value ||
        segmenting.value ||
        optimizing.value
    ) {
        return false
    }

    uploading.value = true

    errorMessage.value = ''

    const previousSession =
        session.value

    let newSession:
        SessionInfo | null = null

    try {
        // Wait for previous cleanup retries before consuming another session slot.
        await Promise.all([...pendingSessionCleanup].map(releaseSession))
        newSession =
            await uploadImage(file)

        await preloadImage(
            getOriginalImageUrl(
                newSession.session_id
            )
        )

        session.value = newSession
        activeProjectFile.value = file
        projectNotice.value = ''
        resetHistory()

        result.value = null

        activeTool.value = 'rectangle'

        await nextTick()

        measureBoard()

        if (previousSession) {
            await releaseSession(previousSession.session_id)
        }

        return true

    } catch (error) {
        if (newSession) {
            await releaseSession(newSession.session_id)
        }

        errorMessage.value =
            getErrorMessage(error)

        return false

    } finally {
        uploading.value = false
    }
}


/* ====================================
   7. 夹片开合动画
==================================== */

function handleFlightStart() {
    window.clearTimeout(settleTimer)

    photoFlying.value = true

    clipOpened.value = true

    clipSettling.value = false

    errorMessage.value = ''
}

function handleFlightEnd() {
    photoFlying.value = false

    clipOpened.value = false

    if (session.value) {
        clipSettling.value = true

        window.clearTimeout(settleTimer)

        settleTimer = window.setTimeout(() => {
            clipSettling.value = false
        }, 420)
    }
}


/* ====================================
   8. 工作台重置
==================================== */

function requestOpenProject(data: ProjectData): boolean {
    if (busy.value) {
        errorMessage.value = '当前工作台正在处理任务，请稍后再打开项目。'
        return false
    }
    pendingProject = data
    requestAction('open')
    return true
}

function requestAction(action:'reset'|'new'|'home'|'open') {
    if (busy.value) return
    projectAction.value=action
    if (session.value || photoCount.value>0) resetDialog.value?.showModal()
    else void confirmProjectAction()
}
async function createNamedProject(name:string){
    if(busy.value)return
    const success=await handleReset()
    if(success){
        projectName.value=name
        try {
            const blankProject=await createEmptyLocalProject(name)
            projectLibraryId.value=blankProject.libraryId||''
            projectNotice.value=`已创建项目：${name}`
        } catch (error) {
            projectLibraryId.value=''
            projectNotice.value=`已创建项目：${name}（本地项目册暂不可用）`
        }
    }
}
function requestReset(){requestAction('reset')}
function cancelReset(){pendingProject=null;resetDialog.value?.close()}
async function confirmProjectAction(){
    resetDialog.value?.close()
    if(projectAction.value==='home'){emit('home');return}
    if(projectAction.value==='open'){
        const data=pendingProject;pendingProject=null
        if(data) await restoreProject(data)
        return
    }
    await handleReset()
}
async function restoreProject(data:ProjectData){
    if(busy.value)return
    if (!data.file) {
        const cleared = await handleReset()
        if (cleared) {
            projectName.value=data.name||''
            projectLibraryId.value=data.libraryId||''
            projectNotice.value='空白项目已打开'
        }
        return
    }
    projectWorking.value=true;errorMessage.value='';projectNotice.value=''
    let loaded=false
    try{
        loaded=await handleUpload(data.file)
        if(!loaded)return
        await photoPocket.value?.restoreProjectPhoto(data.file)
        iterations.value=data.settings.iterations
        adaptiveIterations.value=data.settings.adaptive
        convergenceThreshold.value=data.settings.threshold
        stableIterations.value=data.settings.stable
        brushRadius.value=data.settings.brushRadius
        history.value=[{rectangle:null,strokes:[]}]
        if(data.rectangle)history.value.push({rectangle:data.rectangle,strokes:data.strokes})
        historyIndex.value=history.value.length-1
        projectName.value=data.name||''
        projectLibraryId.value=data.libraryId||''
        projectNotice.value='项目已打开'
    }catch(error){loaded=false;errorMessage.value=getErrorMessage(error)}finally{projectWorking.value=false}
    if(loaded&&data.segmented&&data.rectangle){
        await segment()
        if(result.value&&data.optimization){postOptions.value={...data.optimization};await applyOptimization()}
    }
}
async function handleSaveProject(){
    if(busy.value||!activeProjectFile.value||!session.value)return
    projectWorking.value=true;errorMessage.value='';projectNotice.value=''
    const data:ProjectData={
        name:projectName.value,
        libraryId:projectLibraryId.value||undefined,
        file:activeProjectFile.value,
        rectangle:edit.value.rectangle,
        strokes:edit.value.strokes,
        settings:{iterations:iterations.value,adaptive:adaptiveIterations.value,threshold:convergenceThreshold.value,stable:stableIterations.value,brushRadius:brushRadius.value},
        segmented:!!result.value,
        optimization:appliedOptions.value?{...appliedOptions.value}:null
    }
    try{
        let storedLocally = false
        try {
            projectLibraryId.value=await saveLocalProject(data)
            storedLocally = true
        } catch (storageError) {
            errorMessage.value = `本地项目册保存失败：${getErrorMessage(storageError)}`
        }
        await saveProject({...data,libraryId:projectLibraryId.value})
        projectNotice.value=storedLocally
            ? '已保存到本地项目册，并导出 .grabcut 备份'
            : '项目文件已导出；本地项目册暂不可用'
    }catch(error){errorMessage.value=getErrorMessage(error)}finally{projectWorking.value=false}
}

async function handleReset() {
    if (busy.value) return false

    resetDialog.value?.close()

    resetting.value = true

    errorMessage.value = ''

    try {
        if (session.value) {
            await deleteSession(
                session.value.session_id
            )
        }

        session.value = null
        activeProjectFile.value = null
        projectLibraryId.value = ''
        projectNotice.value = ''
        resetHistory()

        result.value = null

        activeTool.value = 'rectangle'

        iterations.value = 5
        adaptiveIterations.value = false
        convergenceThreshold.value = 0.5
        stableIterations.value = 2

        brushRadius.value = 15

        photoCount.value = 0

        pocketVersion.value++

        clipOpened.value = false

        clipSettling.value = false
        return true

    } catch (error) {
        errorMessage.value =
            getErrorMessage(error)
        return false

    } finally {
        resetting.value = false
    }
}


/* ====================================
   9. 导出
==================================== */

async function handleExport(
    type: 'original' | 'result' | 'mask'
) {
    if (!session.value || busy.value) {
        return
    }

    const urls = {
        original: imageUrl.value,
        result: resultUrl.value,
        mask: maskUrl.value
    }

    const url = urls[type]

    if (!url) {
        errorMessage.value = '暂无可导出图像'

        return
    }

    const filename =
        session.value.filename.replace(
            /\.[^.]+$/,
            ''
        )

    exporting.value = true

    errorMessage.value = ''

    try {
        const response = await fetch(url)

        if (!response.ok) {
            throw new Error('图像导出失败')
        }

        const blob = await response.blob()

        const objectUrl =
            URL.createObjectURL(blob)

        const anchor =
            document.createElement('a')

        anchor.href = objectUrl

        anchor.download =
            `${filename}_${type}${optimized.value && type !== 'original' ? '_optimized' : ''}.png`

        document.body.appendChild(anchor)

        anchor.click()

        anchor.remove()

        window.setTimeout(() => {
            URL.revokeObjectURL(objectUrl)
        }, 1000)

    } catch (error) {
        errorMessage.value =
            getErrorMessage(error)

    } finally {
        exporting.value = false
    }
}

function noteProjectRenamed(id: string, name: string) {
    if (projectLibraryId.value !== id) return
    projectName.value = name
    projectNotice.value = `项目已重命名为：${name}`
}
function noteProjectDeleted(id: string) {
    if (projectLibraryId.value !== id) return
    projectLibraryId.value = ''
    projectNotice.value = '该项目已从本地项目册删除；工作台中的内容仍在，重新保存将创建新条目。'
}
defineExpose({refreshBoard:measureBoard,requestOpenProject,noteProjectRenamed,noteProjectDeleted})

onBeforeUnmount(() => {
    clearOptimized()
    window.removeEventListener('keydown', handleShortcut)
    window.removeEventListener('pagehide', releaseOnPageHide)
    if (session.value) void releaseSession(session.value.session_id)
    resizeObserver?.disconnect()

    stopResize()

    window.clearTimeout(settleTimer)
})
</script>

<template>
    <main class="studio">

        <PleinAirBackdrop />
        <TopToolbar
            :has-image="!!session"
            :has-result="!!result"
            :can-reset="!!session || photoCount > 0"
            :busy="busy"
            :project-enabled="true"
            :project-name="projectName"
            @home="requestAction('home')"
            @new-project="newProjectDialog?.open()"
            @open-project="emit('open-library')"
            @save-project="handleSaveProject"
            @reset="requestReset"
            @export="handleExport"
        />

        <section
            ref="workspace"
            class="studio-body"
            :class="{ resizing }"
        >

            <!-- 左侧工具袋 -->

            <PencilCase
                v-model:active-tool="activeTool"
                v-model:brush-radius="brushRadius"
                :can-undo="canUndo"
                :can-redo="canRedo"
                :can-clear="canClear"
                :busy="busy"
                @undo="undo"
                @redo="redo"
                @clear="clearCanvas"
            />

            <!-- 中央画板 -->

            <section
                class="board-region"
                :class="{
                    'has-photo': !!session,
                    'photo-flying': photoFlying
                }"
            >

                <div class="wooden-board">

                    <div class="board-bevel"></div>

                    <div class="board-edge"></div>

                    <!-- 黄铜机械夹 -->

                    <div
                        class="metal-clip"
                        :class="{
                            opened: clipOpened,
                            settling: clipSettling
                        }"
                    >

                        <div class="clip-base">
                            <span class="clip-hole"></span>

                            <span class="clip-rivet left"></span>

                            <span class="clip-rivet right"></span>
                        </div>

                        <div class="clip-hinge">
                            <i></i>
                            <i></i>
                            <i></i>
                        </div>

                        <div class="clip-jaw">
                            <span class="jaw-highlight"></span>

                            <span class="jaw-edge"></span>
                        </div>

                    </div>

                    <!-- 木板表面 -->

                    <div
                        ref="drawingPaper"
                        class="drawing-paper"
                    >
                        <div
                            v-if="!session"
                            class="board-engraving"
                        >
                            <span>GRABCUT</span>

                            <small>ARTIST STUDIO</small>
                        </div>

                        <div
                            v-if="imageUrl"
                            class="mounted-photo"
                            :style="mountedPhotoStyle"
                        >
                            <ImageCanvas
                                v-if="session"
                                :key="session.session_id"
                                :src="imageUrl"
                                :width="session.width"
                                :height="session.height"
                                :tool="activeTool"
                                :rectangle="edit.rectangle"
                                :strokes="edit.strokes"
                                :radius="brushRadius"
                                :disabled="busy || resizing"
                                :display-mode="displayMode"
                                :show-annotations="showAnnotations"
                                :result-src="resultUrl"
                                :mask-src="maskUrl"
                                :compare-position="comparePosition"
                                :overlay-opacity="overlayOpacity"
                                @rectangle="setRectangle"
                                @stroke="addStroke"
                                @erase="eraseAnnotation"
                                @radius="brushRadius = $event"
                                @error="errorMessage = $event"
                            />
                        </div>

                        <div v-if="session" class="view-controls" aria-label="画板显示模式">
                            <button v-for="m in displayModes" :key="m.value" type="button" :disabled="busy || (m.needsResult && !result)" :aria-pressed="displayMode === m.value" :class="{ selected: displayMode === m.value }" @click="displayMode = m.value">{{ m.label }}</button>
                            <label class="annotation-toggle"><input v-model="showAnnotations" type="checkbox" :disabled="!['annotation','overlay'].includes(displayMode) || busy" /> 标注</label>
                        </div>

                        <div v-if="session && displayMode === 'compare'" class="view-slider"><label for="compare-position">原图 / 结果</label><input id="compare-position" v-model.number="comparePosition" type="range" min="0" max="100" :disabled="busy" /><span>{{ comparePosition }}%</span></div>
                        <div v-if="session && displayMode === 'overlay'" class="view-slider"><label for="overlay-opacity">前景蒙版透明度</label><input id="overlay-opacity" v-model.number="overlayOpacity" type="range" min="0.1" max="0.8" step="0.05" :disabled="busy" /><span>{{ Math.round(overlayOpacity * 100) }}%</span></div>
                        <div
                            v-if="session"
                            class="board-caption"
                        >
                            <span>
                                {{ session.filename }}
                            </span>

                            <span>
                                {{ imageDimensions }} px
                            </span>
                        </div>
                    </div>

                </div>

                <!-- 与画板重叠的照片袋 -->

                <div class="pocket-position">
                    <UploadPocket
                        ref="photoPocket"
                        :key="pocketVersion"
                        :loading="
                            projectWorking ||
                            uploading ||
                            resetting ||
                            exporting ||
                            segmenting ||
                            optimizing
                        "
                        :select-photo="handleUpload"
                        target-selector=".drawing-paper"
                        @flight-start="handleFlightStart"
                        @flight-end="handleFlightEnd"
                        @count-change="photoCount = $event"
                        @error="errorMessage = $event"
                    />
                </div>

            </section>

            <!-- 画板拖拽分隔条 -->

            <div
                class="resize-handle"
                :class="{
                    active: resizing,
                    disabled: busy
                }"
                role="separator"
                aria-label="调整画板和预览面板宽度"
                aria-orientation="vertical"
                aria-valuemin="220"
                :aria-valuemax="getMaximumSidebarWidth()"
                :aria-valuenow="sidebarWidth"
                :aria-disabled="busy"
                :tabindex="busy ? -1 : 0"
                title="拖动调整宽度，双击恢复默认"
                @pointerdown="startResize"
                @keydown="handleResizeKey"
                @dblclick="resetBoardWidth"
            >
                <div class="resize-line"></div>

                <span class="resize-grip">
                    <GripVertical :size="17" />
                </span>
            </div>

            <!-- 右侧预览及属性 -->

            <aside
                class="right-panel"
                :style="{
                    width: `${sidebarWidth}px`
                }"
            >

                <section class="panel-card">

                    <div class="card-heading">
                        <div class="heading-title">
                            <Images :size="19" />

                            <h3>结果预览</h3>
                        </div>

                        <small>PREVIEW</small>
                    </div>

                    <div class="preview-label">
                        原始图像
                    </div>

                    <div class="preview-image">
                        <button v-if="imageUrl" type="button" class="preview-open" aria-label="放大原始图像" title="放大原始图像" @click="previewKind = 'original'">⤢</button>
                        <img
                            v-if="imageUrl"
                            :key="imageUrl"
                            :src="imageUrl"
                            alt="原始图像预览"
                        />

                        <span v-else>
                            暂无图片
                        </span>
                    </div>

                    <div class="preview-grid">

                        <div>
                            <div class="preview-label">
                                分割蒙版
                            </div>

                            <div class="preview-small mask-preview">
                        <button v-if="maskUrl" type="button" class="preview-open" aria-label="放大分割蒙版" title="放大分割蒙版" @click="previewKind = 'mask'">⤢</button>
                                <img
                                    v-if="maskUrl"
                                    :key="maskUrl"
                                    :src="maskUrl"
                                    alt="分割蒙版"
                                />

                                <span v-else>
                                    暂无 Mask
                                </span>
                            </div>
                        </div>

                        <div>
                            <div class="preview-label">
                                分割结果
                            </div>

                            <div class="preview-small transparent-preview">
                        <button v-if="resultUrl" type="button" class="preview-open" aria-label="放大分割结果" title="放大分割结果" @click="previewKind = 'result'">⤢</button>
                                <img
                                    v-if="resultUrl"
                                    :key="resultUrl"
                                    :src="resultUrl"
                                    alt="分割结果"
                                />

                                <span v-else>
                                    暂无结果
                                </span>
                            </div>
                        </div>

                    </div>

                </section>

                <section class="panel-card">

                    <div class="card-heading">
                        <div class="heading-title">
                            <Settings2 :size="19" />

                            <h3>参数设置</h3>
                        </div>

                        <small>GRABCUT</small>
                    </div>

                    <div class="algorithm-row">
                        <span>分割算法</span>

                        <strong>GrabCut</strong>
                    </div>

                    <div class="iteration-control">
                        <div class="iteration-control-heading">
                            <label for="iterations">迭代次数</label>
                            <output for="iterations">{{ iterations }} <small>轮</small></output>
                        </div>
                        <div class="iteration-range-row">
                            <button type="button" class="iteration-step" aria-label="减少迭代次数"
                                :disabled="busy || iterations <= 1" @click="iterations = Math.max(1, iterations - 1); result = null">−</button>
                            <input
                                id="iterations"
                                v-model.number="iterations"
                                @change="result = null"
                                type="range"
                                min="1"
                                max="20"
                                step="1"
                                :style="{ '--iteration-progress': `${((iterations - 1) / 19) * 100}%` }"
                                :disabled="busy"
                            />
                            <button type="button" class="iteration-step" aria-label="增加迭代次数"
                                :disabled="busy || iterations >= 20" @click="iterations = Math.min(20, iterations + 1); result = null">+</button>
                        </div>
                        <div class="iteration-scale"><span>1 轮</span><span>5</span><span>10</span><span>15</span><span>20 轮</span></div>
                        <div class="iteration-presets">
                            <button v-for="count in [3,5,8,10,15,20]" :key="count" type="button"
                                :class="{ active: iterations === count }" :disabled="busy"
                                @click="iterations = count; result = null">{{ count }}</button>
                        </div>
                    </div>

                    <label class="iteration-mode-row">
                        <input v-model="adaptiveIterations" type="checkbox" :disabled="busy" />
                        <span>启用自适应收敛停止</span>
                    </label>
                    <div v-if="adaptiveIterations" class="iteration-adaptive-options">
                        <label class="parameter-row" for="convergence-threshold"><span>变化率阈值</span><strong>{{ convergenceThreshold.toFixed(1) }}%</strong></label>
                        <input id="convergence-threshold" v-model.number="convergenceThreshold" type="range" min="0.1" max="5" step="0.1" :disabled="busy" />
                        <label class="parameter-row" for="stable-iterations"><span>连续稳定轮数</span><strong>{{ stableIterations }}</strong></label>
                        <input id="stable-iterations" v-model.number="stableIterations" type="range" min="1" max="5" step="1" :disabled="busy" />
                    </div>

                    <label
                        for="brush-radius"
                        class="parameter-row"
                    >
                        <span>画笔粗细（直径）</span>

                        <strong>
                            {{ brushRadius * 2 }} px
                        </strong>
                    </label>

                    <input
                        id="brush-radius"
                        v-model.number="brushRadius"
                        type="range"
                        min="1"
                        max="200"
                        step="1"
                        :disabled="busy"
                    />

                    <button
                        class="segment-button"
                        :disabled="busy || !edit.rectangle"
                        @click="segment"
                    >
                        <LoaderCircle v-if="segmenting" class="spinner" :size="16" />
                        <Play v-else :size="16" />

                        {{ segmenting ? '正在分割' : edit.strokes.length ? '更新分割' : '执行分割' }}
                    </button>

                    <p class="parameter-hint">
                        {{
                            session
                                ? (edit.rectangle ? '绿色标记保留区域，红色标记删除区域；执行分割以更新结果' : '请在照片上拖动绘制矩形选区')
                                : '请先选择一张照片'
                        }}
                    </p>

                </section>

                <MaskOptimization
                    v-model="postOptions"
                    :available="!!result"
                    :original-url="imageUrl"
                    :raw-mask-url="result ? getMaskUrl(result) : ''"
                    :raw-result-url="result ? getResultUrl(result) : ''"
                    :busy="busy"
                    :processing="optimizing"
                    :optimized="optimized"
                    :applied="appliedOptions"
                    @apply="applyOptimization"
                    @restore="restoreRawMask"
                />

                <IterationAnalysis :result="result" />

                <section class="panel-card">

                    <div class="card-heading">
                        <div class="heading-title">
                            <Activity :size="19" />

                            <h3>任务状态</h3>
                        </div>

                        <small>SESSION</small>
                    </div>

                    <div
                        class="ready-state"
                        :class="{
                            'error-state': !!errorMessage,
                            'busy-state': busy
                        }"
                        aria-live="polite"
                    >
                        <LoaderCircle
                            v-if="busy"
                            class="spinner"
                            :size="17"
                        />

                        <AlertCircle
                            v-else-if="errorMessage"
                            :size="17"
                        />

                        <CheckCircle2
                            v-else
                            :size="17"
                        />

                        {{ statusText }}
                    </div>

                    <div class="information-row">
                        <span>图像尺寸</span>

                        <strong>
                            {{ imageDimensions }}
                        </strong>
                    </div>

                    <div class="information-row">
                        <span>图像格式</span>

                        <strong>
                            {{ session?.format || '—' }}
                        </strong>
                    </div>

                    <div class="information-row">
                        <span>照片数量</span>

                        <strong>{{ photoCount }}</strong>
                    </div>

                    <div class="information-row">
                        <span>Mask 版本</span>

                        <strong>
                            {{ result?.mask_version || 0 }}
                        </strong>
                    </div>

                    <div class="information-row">
                        <span>处理耗时</span>

                        <strong>
                            {{ processingTime }}
                        </strong>
                    </div>

                    <div class="information-row">
                        <span>GrabCut 原始前景比例</span>

                        <strong>
                            {{
                                result
                                    ? (
                                        result.foreground_ratio *
                                        100
                                    ).toFixed(2) + '%'
                                    : '—'
                            }}
                        </strong>
                    </div>

                </section>

            </aside>

        </section>

        <!-- 底部状态栏 -->

        <footer class="studio-status">

            <span class="status-indicator">
                <i
                    :class="{
                        'error-dot': !!errorMessage,
                        'busy-dot': busy
                    }"
                ></i>

                {{ statusText }}
            </span>

            <span>
                当前工具：{{ toolNames[activeTool] }}
            </span>

            <span>
                {{ imageDimensions }}
            </span>

            <span>
                适应画板
            </span>

            <span>
                处理耗时：{{ processingTime }}
            </span>

            <span class="session-id">
                Session:
                {{
                    session
                        ? session.session_id.slice(0, 8)
                        : '未创建'
                }}
            </span>

        </footer>

        <PreviewDialog v-if="previewKind" :kind="previewKind" @update:kind="previewKind = $event" :original="imageUrl" :mask="maskUrl" :result="resultUrl" @close="previewKind = null" />
        <!-- 重置确认窗口 -->

        <NewProjectDialog ref="newProjectDialog" :replace-existing="!!session || photoCount > 0" @create="createNamedProject" />
        <dialog
            ref="resetDialog"
            class="reset-dialog"
            @cancel="pendingProject = null"
            aria-labelledby="reset-title"
            aria-describedby="reset-description"
        >
            <div class="dialog-icon">
                <RotateCcw :size="27" />
            </div>

            <h2 id="reset-title">
                {{ projectAction === 'home' ? '返回首页' : projectAction === 'open' ? '打开其他项目' : projectAction === 'new' ? '新建项目' : '重置工作台' }}
            </h2>

            <p id="reset-description">
                当前图片、照片袋和未保存的编辑状态将被清除。请先保存需要保留的项目。
            </p>

            <div class="dialog-actions">
                <button
                    class="dialog-cancel"
                    autofocus
                    @click="cancelReset"
                >
                    取消
                </button>

                <button
                    class="dialog-confirm"
                    @click="confirmProjectAction"
                >
                    {{ projectAction === 'home' ? '确认返回' : projectAction === 'open' ? '确认打开' : projectAction === 'new' ? '确认新建' : '确认重置' }}
                </button>
            </div>
        </dialog>

        <p v-if="projectNotice && !errorMessage" class="project-notice" role="status">{{ projectNotice }} <button type="button" aria-label="关闭提示" @click="projectNotice = ''">×</button></p>
        <Transition name="toast">
            <div
                v-if="errorMessage"
                class="error-toast"
                role="alert"
            >
                <AlertCircle :size="21" />

                <span>{{ errorMessage }}</span>

                <button
                    aria-label="关闭错误提示"
                    @click="errorMessage = ''"
                >
                    <X :size="17" />
                </button>
            </div>
        </Transition>

    </main>
</template>

<style scoped>
/* ====================================
   1. 原木桌面
==================================== */

.studio {
    position: relative;
    isolation: isolate;
    width: 100%;
    height: 100dvh;

    display: flex;
    flex-direction: column;

    /* Full-bleed outdoor landscape sits behind the wooden board and tool panels. */
    background:
        radial-gradient(ellipse at 76% 18%, #fff0c9 0%, transparent 34%),
        linear-gradient(180deg, #e7d5b6 0%, #aab39a 55%, #607765 100%);

    background-color: #aab39a;
}

.studio-body {
    position: relative;
    z-index: 1;
    flex: 1;

    min-height: 0;

    display: flex;

    align-items: center;

    gap: 12px;

    padding: 20px 20px 10px;
}


/* ====================================
   2. 画板动态布局
==================================== */

.board-region {
    position: relative;

    flex: 1;

    min-width: 300px;
    min-height: 0;

    height: 100%;

    padding: 15px 0 12px;

    display: flex;

    flex-direction: column;
}

.wooden-board {
    position: relative;

    flex: 1;
    min-height: 0;

    padding: 28px 18px 20px;

    border: 1px solid #a7794a;
    border-radius: 19px;

    background:
        radial-gradient(
            ellipse at 30% 15%,
            #fff5df55,
            #b6a28b45
        ),
        url('../assets/textures/board-wood.webp')
        center / cover;

    background-color: #d6aa77;

    box-shadow:
        0 3px 0 #a5794c,
        0 6px 0 #956b41,
        0 9px 0 #805a35,
        4px 17px 27px #59391f40,
        inset 0 2px 3px #fff4d090,
        inset -3px -3px 6px #95603535;

    overflow: visible;
}

.board-bevel {
    position: absolute;

    inset: 6px;

    border: 1px solid #fff1d450;

    border-radius: 13px;

    pointer-events: none;

    box-shadow:
        0 1px 2px #70432312;
}

.board-edge {
    position: absolute;

    left: 14px;
    right: 14px;
    bottom: -8px;

    height: 6px;

    border-radius: 0 0 12px 12px;

    background:
        linear-gradient(
            #a77a4b,
            #805a35
        );

    pointer-events: none;
}


/* ====================================
   3. 木板表面
==================================== */

.drawing-paper {
    position: relative;

    width: 100%;
    height: 100%;

    min-height: 0;

    display: flex;

    align-items: center;
    flex-direction: column;

    border-radius: 6px;

    background:
        radial-gradient(
            ellipse at center,
            #fff6e708,
            #70432308
        );

    overflow: hidden;
}

.board-engraving {
    position: absolute;

    bottom: 28px;
    right: 20px;

    display: flex;

    align-items: flex-end;
    flex-direction: column;

    gap: 4px;

    font-family: Georgia, serif;

    color: #70432355;

    text-shadow:
        0 1px 0 #fff6e760;

    pointer-events: none;

    user-select: none;
}

.board-engraving span {
    font-size: 16px;
    letter-spacing: 5px;
}

.board-engraving small {
    font-size: 9px;
    letter-spacing: 3px;
}


/* ====================================
   4. 黄铜机械夹
==================================== */

.metal-clip {
    position: absolute;

    z-index: 12;

    top: -14px;
    left: 50%;

    width: 146px;
    height: 64px;

    transform:
        translateX(-50%);

    perspective: 350px;

    pointer-events: none;
}

.clip-base {
    position: absolute;

    top: 0;
    left: 5px;
    right: 5px;

    height: 42px;

    border: 1px solid #90703f;

    border-radius: 10px 10px 5px 5px;

    background:
        repeating-linear-gradient(
            90deg,
            transparent 0 2px,
            #ffffff07 3px
        ),
        linear-gradient(
            180deg,
            #f2dfb1,
            #d6b97d 20%,
            #b18a4e 50%,
            #d2b273 78%,
            #95703c
        );

    box-shadow:
        0 4px 6px #50301955,
        inset 0 2px 2px #fff8df90;
}

.clip-hole {
    position: absolute;

    top: 8px;
    left: 50%;

    width: 30px;
    height: 10px;

    transform:
        translateX(-50%);

    border-radius: 7px;

    background: #73572e;

    box-shadow:
        inset 0 2px 4px #39220d80,
        0 1px 1px #fff6e755;
}

.clip-rivet {
    position: absolute;

    top: 16px;

    width: 9px;
    height: 9px;

    border: 1px solid #91703e;

    border-radius: 50%;

    background:
        radial-gradient(
            circle at 30% 25%,
            #ffedb8,
            #bf9956 55%,
            #84602d
        );
}

.clip-rivet.left {
    left: 11px;
}

.clip-rivet.right {
    right: 11px;
}

.clip-hinge {
    position: absolute;

    z-index: 3;

    top: 29px;
    left: 12px;
    right: 12px;

    height: 12px;

    display: flex;

    align-items: center;
    justify-content: space-evenly;

    border: 1px solid #90703f;
    border-radius: 7px;

    background:
        linear-gradient(
            #e4c88c,
            #92703c,
            #c1a063
        );

    box-shadow:
        0 2px 3px #50301945;
}

.clip-hinge i {
    width: 25%;
    height: 8px;

    border-radius: 5px;

    background:
        linear-gradient(
            #f2dca6,
            #a6844b
        );

    border: 1px solid #a5844d;
}


/* 可活动夹片 */

.clip-jaw {
    position: absolute;

    z-index: 4;

    left: 0;
    right: 0;
    top: 37px;

    height: 27px;

    border: 1px solid #96713b;

    border-radius: 4px 4px 8px 8px;

    background:
        repeating-linear-gradient(
            90deg,
            transparent 0 2px,
            #ffffff09 3px
        ),
        linear-gradient(
            180deg,
            #d8bb81,
            #f2dbab 25%,
            #ba9557 65%,
            #95713e
        );

    transform-origin: top center;

    transform:
        rotateX(0deg)
        translateY(0);

    box-shadow:
        0 3px 4px #50301960,
        inset 0 1px 3px #fff6df80;

    transition:
        transform 340ms
            cubic-bezier(.2,.85,.25,1),

        box-shadow 340ms ease;
}

.jaw-highlight {
    position: absolute;

    top: 4px;
    left: 7px;
    right: 7px;

    height: 2px;

    background: #fff0c480;

    border-radius: 2px;
}

.jaw-edge {
    position: absolute;

    left: 3px;
    right: 3px;
    bottom: 2px;

    height: 3px;

    border-radius: 2px;

    background: #8d6b3a;
}


/* 夹片抬起 */

.metal-clip.opened .clip-jaw {
    transform:
        rotateX(-65deg)
        translateY(-4px);

    box-shadow:
        0 12px 16px #50301940;
}


/* 夹片落下后的短促回弹 */

.metal-clip.settling .clip-jaw {
    animation:
        clip-settle 450ms
        cubic-bezier(.2,.75,.3,1);
}

@keyframes clip-settle {
    0% {
        transform: rotateX(-65deg);
    }

    55% {
        transform: rotateX(3deg);
    }

    76% {
        transform: rotateX(-6deg);
    }

    100% {
        transform: rotateX(0deg);
    }
}


/* ====================================
   5. 照片装夹
==================================== */

.mounted-photo {
    position: relative;

    flex-shrink: 0;

    margin-top: 0;

    border-radius: 1px;

    background: #fff6e7;

    box-shadow:
        0 1px 2px #50301930,
        2px 5px 10px #50301935;

    transform-origin: top center;
}

.mounted-photo img {
    width: 100%;
    height: 100%;

    object-fit: contain;

    user-select: none;
}

.photo-flying .mounted-photo {
    visibility: hidden;
}

.board-caption {
    width: 100%;

    display: flex;

    justify-content: space-between;

    gap: 10px;

    padding: 10px 5px;

    color: #fff6e7;
    text-shadow: 0 1px 2px #503019;
    font-size: 11px;
}

.board-caption span:first-child {
    min-width: 0;

    white-space: nowrap;

    overflow: hidden;

    text-overflow: ellipsis;
}

.board-caption span:last-child {
    flex-shrink: 0;
}


/* ====================================
   6. 照片袋与画板重叠
==================================== */

.pocket-position {
    position: absolute;

    z-index: 20;

    left: 0;
    right: 0;

    /*
     * 初始状态：
     * 纸袋覆盖在木板下方区域。
     */

    bottom: 65px;

    display: flex;

    justify-content: center;

    transform:
        translateY(0);

    transition:
        bottom var(--pocket-slide-duration)
            var(--ease-natural),

        transform var(--pocket-slide-duration)
            var(--ease-natural);

    /*
     * 只有照片袋本身接受鼠标事件，
     * 避免透明容器遮挡画板。
     */

    pointer-events: none;
}

.pocket-position > * {
    pointer-events: auto;
}


/* 已选择照片：纸袋下滑 */

.board-region.has-photo .pocket-position {
    bottom: 12px;

    transform:
        translateY(0);
}


/* ====================================
   7. 可拖拽分隔条
==================================== */

.resize-handle {
    position: relative;

    flex-shrink: 0;

    align-self: stretch;

    width: 13px;

    margin: 18px -5px;

    display: flex;

    align-items: center;
    justify-content: center;

    cursor: col-resize;

    touch-action: none;
}

.resize-line {
    position: absolute;

    top: 0;
    bottom: 0;

    width: 2px;

    border-radius: 3px;

    background: #896b5130;

    transition:
        background 180ms ease;
}

.resize-grip {
    position: relative;

    z-index: 2;

    width: 16px;
    height: 48px;

    display: grid;

    place-items: center;

    border: 1px solid #ae8758;

    border-radius: 6px;

    background:
        linear-gradient(
            90deg,
            #e4c393,
            #c19a68
        );

    color: #79532f;

    box-shadow:
        1px 2px 4px #50301925;
}

.resize-handle:hover .resize-line,
.resize-handle.active .resize-line {
    background: #956035;
}

.resize-handle:hover .resize-grip,
.resize-handle.active .resize-grip {
    background: #e8cb87;

    color: #704323;
}

.resize-handle.disabled {
    opacity: .4;

    cursor: not-allowed;
}

.resize-handle:focus-visible {
    outline: 2px solid #c39b50;
}

.resizing .wooden-board,
.resizing .mounted-photo,
.resizing .right-panel {
    transition: none;
}


/* ====================================
   8. 右侧属性面板
==================================== */

.right-panel {
    flex-shrink: 0;

    align-self: stretch;

    min-width: 220px;

    display: flex;
    flex-direction: column;

    gap: 13px;

    padding: 1px 3px 5px;

    overflow-y: auto;

    scrollbar-gutter: stable;
}

.panel-card {
    flex-shrink: 0;

    padding: 16px;

    border: 1px solid #c7a57b;

    border-radius: 9px;

    background:
        linear-gradient(
            135deg,
            #fff6e8,
            #f1dfc4
        );

    box-shadow:
        0 3px 8px #70432318,
        inset 0 1px 1px #ffffff80;
}

.card-heading {
    display: flex;

    align-items: center;
    justify-content: space-between;

    gap: 8px;

    margin-bottom: 13px;

    padding-bottom: 10px;

    border-bottom: 1px solid #dec6a7;
}

.heading-title {
    display: flex;

    align-items: center;

    gap: 8px;

    color: #704323;
}

.heading-title h3 {
    margin: 0;

    font-size: 15px;
    font-weight: 600;
}

.card-heading small {
    color: #a68a66;

    font-family: Georgia, serif;

    font-size: 9px;

    letter-spacing: 1px;
}


/* ====================================
   9. 图像预览
==================================== */

.preview-label {
    margin-bottom: 7px;

    color: #896b51;

    font-size: 11px;
}

.preview-image,
.preview-small {
    position: relative;

    display: grid;

    place-items: center;

    border: 1px solid #cfb591;

    border-radius: 5px;

    background: #ebdeca;

    color: #a38a6c;

    overflow: hidden;

    font-size: 11px;
}

.preview-image {
    aspect-ratio: 16 / 10;
}

.preview-small {
    aspect-ratio: 4 / 3;
}

.preview-image img,
.preview-small img {
    position: absolute;

    width: 100%;
    height: 100%;

    object-fit: contain;
}

.preview-grid {
    display: grid;

    grid-template-columns: 1fr 1fr;

    gap: 10px;

    margin-top: 14px;
}

.preview-grid > div {
    min-width: 0;
}

.mask-preview {
    background: #d9cdbd;
}

.transparent-preview {
    background:
        repeating-conic-gradient(
            #e1d7c8 0% 25%,
            #faf4e9 0% 50%
        );

    background-size: 16px 16px;
}


/* ====================================
   10. 算法参数
==================================== */

.algorithm-row {
    display: flex;

    align-items: center;
    justify-content: space-between;

    padding: 8px 0 12px;

    border-bottom: 1px dashed #ddc7aa;

    font-size: 12px;

    color: #79532f;
}

.algorithm-row strong {
    padding: 5px 12px;

    border: 1px solid #cdb18a;

    border-radius: 5px;

    background: #fff6e7;

    font-family: Georgia, serif;
}

.parameter-row {
    display: flex;

    align-items: center;
    justify-content: space-between;

    margin: 13px 0 9px;

    font-size: 12px;
}

.parameter-row strong {
    min-width: 42px;

    padding: 4px 7px;

    border: 1px solid #d9bfa0;
    border-radius: 5px;

    background: #fff6e7;

    color: #79532f;

    text-align: center;

    font-weight: 500;
}

input[type="range"] {
    width: 100%;

    margin: 5px 0;

    accent-color: #9a7048;

    cursor: pointer;
}

.segment-button {
    width: 100%;

    display: flex;
    align-items: center;
    justify-content: center;

    gap: 8px;

    padding: 11px;

    margin-top: 18px;

    border: 1px solid #476b30;

    border-radius: 6px;

    background:
        linear-gradient(
            #789b52,
            #56833b
        );

    color: #fff6e7;

    font-size: 13px;

    font-weight: 600;
}

.parameter-hint {
    margin: 9px 0 0;

    color: #896b51;

    font-size: 10px;

    text-align: center;
}


/* ====================================
   11. 任务状态
==================================== */

.ready-state {
    display: flex;

    align-items: center;

    gap: 8px;

    margin-bottom: 13px;

    padding: 10px;

    border-radius: 5px;

    background: #dce8c5;

    color: #45652d;

    font-size: 13px;
}

.ready-state.error-state {
    background: #f3d4cb;

    color: #a33f31;
}

.ready-state.busy-state {
    background: #f4dfb7;

    color: #89612f;
}

.information-row {
    display: flex;

    align-items: center;
    justify-content: space-between;

    gap: 8px;

    padding: 9px 0;

    border-top: 1px solid #ddc7aa;

    color: #896b51;

    font-size: 11px;
}

.information-row strong {
    color: #593a25;

    font-weight: 500;

    text-align: right;
}

.spinner {
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to {
        transform: rotate(360deg);
    }
}


/* ====================================
   12. 底部状态栏
==================================== */

.studio-status {
    position: relative;

    z-index: 25;

    flex-shrink: 0;

    height: var(--status-height);

    display: flex;

    align-items: center;
    justify-content: space-between;

    gap: 10px;

    padding: 0 22px;

    border-top: 1px solid #a67c4a;

    background:
        linear-gradient(
            #795032,
            #654024
        );

    color: #f0ddc2;

    font-size: 11px;
}

.studio-status > span {
    white-space: nowrap;
}

.status-indicator {
    display: flex;

    align-items: center;

    gap: 7px;
}

.status-indicator i {
    width: 8px;
    height: 8px;

    border-radius: 50%;

    background: #91bd68;
}

.status-indicator .error-dot {
    background: #d36c50;
}

.status-indicator .busy-dot {
    background: #e8cb87;

    animation: gentle-pulse 1s infinite;
}


/* ====================================
   13. 重置窗口
==================================== */

.reset-dialog {
    width: min(390px, 90vw);

    padding: 28px;

    border: 1px solid #b99570;

    border-radius: 13px;

    background: #f6e7cf;

    color: #593a25;

    box-shadow: var(--shadow-deep);

    text-align: center;
}

.reset-dialog::backdrop {
    background: #39220d70;

    backdrop-filter: blur(3px);
}

.dialog-icon {
    width: 52px;
    height: 52px;

    display: grid;
    place-items: center;

    margin: 0 auto 18px;

    border-radius: 50%;

    background: #ead4b6;

    color: #89612f;
}

.reset-dialog h2 {
    margin: 0 0 12px;

    font-size: 19px;
}

.reset-dialog p {
    margin: 0;

    color: #896b51;

    font-size: 13px;

    line-height: 1.8;
}

.dialog-actions {
    display: flex;

    gap: 12px;

    margin-top: 24px;
}

.dialog-actions button {
    flex: 1;

    padding: 10px 14px;

    border-radius: 6px;

    font-size: 13px;
}

.dialog-cancel {
    border: 1px solid #c7a57b;

    background: #fff6e7;

    color: #704323;
}

.dialog-confirm {
    border: 1px solid #a14434;

    background: #b84939;

    color: #fff6e7;
}


/* ====================================
   14. 错误提示
==================================== */

.error-toast {
    position: fixed;

    z-index: 200;

    bottom: 65px;
    left: 50%;

    transform: translateX(-50%);

    display: flex;

    align-items: center;

    gap: 12px;

    max-width: 80vw;

    padding: 14px 18px;

    border: 1px solid #c38a76;

    border-radius: 9px;

    background: #fff0df;

    color: #a33f31;

    box-shadow: var(--shadow-deep);

    font-size: 13px;
}

.error-toast button {
    display: flex;

    padding: 4px;

    border: none;

    background: transparent;

    color: inherit;
}

.toast-enter-active,
.toast-leave-active {
    transition:
        opacity 180ms ease,
        transform 180ms ease;
}

.toast-enter-from,
.toast-leave-to {
    opacity: 0;

    transform:
        translate(-50%, 10px);
}


/* ====================================
   15. 响应式布局
==================================== */

@media (max-height: 740px) {
    .studio-body {
        padding: 12px 14px 6px;
    }

    .board-region {
        padding-top: 9px;
    }

    .pocket-position {
        bottom: 45px;
    }

    .board-region.has-photo .pocket-position {
        bottom: 8px;
    }

    .panel-card {
        padding: 12px;
    }

    .right-panel {
        gap: 9px;
    }
}

@media (max-width: 900px) {
    .studio-body {
        overflow-x: auto;
    }

    .session-id {
        display: none;
    }

    .studio-status > span:nth-child(4) {
        display: none;
    }
}

@media (max-width: 650px) {
    .studio-status {
        padding: 0 10px;
    }

    .studio-status > span:nth-child(5) {
        display: none;
    }
}

.view-controls { display:flex; flex-wrap:wrap; align-items:center; justify-content:center; gap:4px; flex-shrink:0; width:100%; min-height:36px; margin: 8px 0 0; z-index:2; }
.view-controls button { background:#fff1d9; color:#503019; border:1px solid #b28b50; border-radius:5px; padding:5px 9px; font-size:11px; cursor:pointer; }
.view-controls button.selected { background:#785332; color:#fff6e7; border-color:#e4c88c; }
.view-controls button:hover:not(:disabled) { box-shadow:inset 0 0 0 1px #a47b41; }
.annotation-toggle { display:flex; align-items:center; gap:4px; padding:4px 7px; border-radius:5px; background:#fff1d9; color:#503019; font-size:11px; }
.annotation-toggle input,.view-slider input { accent-color:#89633e; }
.view-slider { display:flex; align-items:center; flex-shrink:0; gap:10px; margin-top:7px; padding:5px 10px; background:#fff1d9; color:#503019; border-radius:5px; font-size:11px; max-width:100%; }
.view-slider input { width:clamp(70px, 18vw, 210px); }

.preview-open { position:absolute; inset:0; z-index:2; border:0; background:transparent; cursor:zoom-in; color:transparent; text-align:right; padding:8px; font-size:22px; }
.preview-open:hover, .preview-open:focus-visible { color:#fff6e7; text-shadow:0 1px 4px #352415; box-shadow:inset 0 0 0 2px #c39b50; }

.iteration-mode-row{display:flex;align-items:center;gap:9px;margin:10px 0 6px;font-size:12px;color:var(--text-primary,#503019)}
.iteration-mode-row input{accent-color:#78924d}
.iteration-adaptive-options{padding:8px 10px;margin:6px 0 10px;border:1px solid #d8c09e;border-radius:9px;background:#f8ead6}
.iteration-adaptive-options input[type=range]{width:100%;accent-color:#987047}

.iteration-control{margin:2px 0 12px;padding:10px 11px 9px;border:1px solid #d8c09e;border-radius:10px;background:linear-gradient(145deg,#fff5e5,#f2dfc5);box-shadow:inset 0 1px #fff9ed}
.iteration-control-heading{display:flex;align-items:center;justify-content:space-between;gap:10px;color:#68472a;font-size:12px;font-weight:650}
.iteration-control-heading output{min-width:58px;padding:4px 8px;border:1px solid #c8a77b;border-radius:8px;background:#fffaf1;color:#567b3b;text-align:center;font-size:16px;font-weight:750;font-variant-numeric:tabular-nums;box-shadow:0 1px 2px #55391a12}
.iteration-control-heading output small{font-size:10px;font-weight:500;color:#987b58}
.iteration-range-row{display:flex;align-items:center;gap:8px;margin-top:9px}
.iteration-range-row input[type=range]{flex:1;min-width:0;width:100%;height:7px;margin:0;border-radius:99px;appearance:none;background:linear-gradient(to right,#78924d 0%,#78924d var(--iteration-progress),#d9c5a8 var(--iteration-progress),#d9c5a8 100%);cursor:pointer;outline:none}
.iteration-range-row input[type=range]::-webkit-slider-thumb{width:17px;height:17px;appearance:none;border:2px solid #fff8eb;border-radius:50%;background:linear-gradient(145deg,#9d7848,#654525);box-shadow:0 1px 4px #4b321f66;transition:transform .15s,box-shadow .15s}
.iteration-range-row input[type=range]::-webkit-slider-thumb:hover{transform:scale(1.16);box-shadow:0 0 0 4px #78924d2b}
.iteration-range-row input[type=range]::-moz-range-thumb{width:14px;height:14px;border:2px solid #fff8eb;border-radius:50%;background:#795a35;box-shadow:0 1px 4px #4b321f66}
.iteration-step{flex:0 0 25px;width:25px;height:25px;border:1px solid #c7a77d;border-radius:7px;background:linear-gradient(#fff9ee,#ead6b8);color:#6b4a2c;font-size:17px;line-height:1;cursor:pointer;transition:transform .15s,box-shadow .15s}
.iteration-step:hover:not(:disabled){transform:translateY(-1px);box-shadow:0 2px 6px #6243232a}
.iteration-step:disabled{opacity:.4;cursor:not-allowed}
.iteration-scale{display:flex;justify-content:space-between;margin:5px 32px 0;color:#9b7b58;font-size:9px;font-variant-numeric:tabular-nums}
.iteration-presets{display:flex;gap:5px;flex-wrap:wrap;margin-top:8px}
.iteration-presets button{flex:1;min-width:27px;padding:4px 3px;border:1px solid #d2b994;border-radius:6px;background:#fff8ec;color:#795a39;font-size:10px;cursor:pointer;transition:background .15s,border-color .15s,transform .15s}
.iteration-presets button:hover:not(:disabled){transform:translateY(-1px);border-color:#9b815b}
.iteration-presets button.active{border-color:#6f8a4b;background:#6f8a4b;color:white;font-weight:700}
.iteration-presets button:disabled{opacity:.5;cursor:not-allowed}

 .project-notice{position:fixed;z-index:100;bottom:58px;left:50%;transform:translateX(-50%);background:#eef0d8;border:1px solid #9baf73;color:#4c6536;padding:10px 16px;border-radius:8px;box-shadow:0 5px 18px #50301938;font-size:13px}.project-notice button{background:none;border:0;color:inherit;margin-left:12px;font-size:18px}
</style>
