
<script setup lang="ts">
import {
    ref,
    computed,
    onBeforeUnmount
} from 'vue'

import {
    ImagePlus,
    Plus,
    LoaderCircle,
    ChevronLeft,
    ChevronRight
} from '@lucide/vue'

interface Photo {
    id: string
    file: File
    url: string
    width: number
    height: number
}

const props = withDefaults(
    defineProps<{
        loading?: boolean
        targetSelector?: string
        selectPhoto: (file: File) => Promise<boolean>
    }>(),
    {
        loading: false,
        targetSelector: '.drawing-paper'
    }
)

const emit = defineEmits<{
    (e: 'error', message: string): void
    (e: 'flight-start'): void
    (e: 'flight-end'): void
    (e: 'count-change', count: number): void
}>()

const fileInput = ref<HTMLInputElement | null>(null)

const photos = ref<Photo[]>([])

const selectedId = ref('')
const flyingId = ref('')

const preparing = ref(false)
const animating = ref(false)
const dragging = ref(false)

const currentPage = ref(0)

const MAX_PHOTOS = 12
const MAX_FILE_SIZE = 20 * 1024 * 1024
const PAGE_SIZE = 4

let disposed = false

let flyingElement: HTMLDivElement | null = null

let currentAnimation: Animation | null = null

const busy = computed(() =>
    props.loading ||
    preparing.value ||
    animating.value
)

const pageCount = computed(() =>
    Math.max(
        1,
        Math.ceil(photos.value.length / PAGE_SIZE)
    )
)

const visiblePhotos = computed(() => {
    const start = currentPage.value * PAGE_SIZE

    return photos.value.slice(
        start,
        start + PAGE_SIZE
    )
})

function openFilePicker() {
    if (!busy.value) {
        fileInput.value?.click()
    }
}

function previousPage() {
    if (!busy.value && currentPage.value > 0) {
        currentPage.value--
    }
}

function nextPage() {
    if (
        !busy.value &&
        currentPage.value < pageCount.value - 1
    ) {
        currentPage.value++
    }
}

function validateFile(file: File): boolean {
    const types = [
        'image/jpeg',
        'image/png',
        'image/webp'
    ]

    const valid =
        types.includes(file.type) ||
        (
            !file.type &&
            /\.(jpg|jpeg|png|webp)$/i.test(file.name)
        )

    if (!valid) {
        emit(
            'error',
            `${file.name}：不支持该图片格式`
        )

        return false
    }

    if (
        file.size === 0 ||
        file.size > MAX_FILE_SIZE
    ) {
        emit(
            'error',
            `${file.name}：图片大小不符合要求`
        )

        return false
    }

    return true
}

function readSize(url: string) {
    return new Promise<{
        width: number
        height: number
    }>((resolve, reject) => {

        const image = new window.Image()

        image.onload = () => {
            resolve({
                width: image.naturalWidth,
                height: image.naturalHeight
            })
        }

        image.onerror = () => {
            reject(new Error('图像解码失败'))
        }

        image.src = url
    })
}

async function addFiles(files: File[]) {
    if (busy.value) return

    preparing.value = true

    try {
        for (const file of files) {
            if (disposed) break

            if (photos.value.length >= MAX_PHOTOS) {
                emit(
                    'error',
                    `最多保存 ${MAX_PHOTOS} 张照片`
                )

                break
            }

            if (!validateFile(file)) continue

            const duplicated = photos.value.some(
                photo =>
                    photo.file.name === file.name &&
                    photo.file.size === file.size &&
                    photo.file.lastModified ===
                    file.lastModified
            )

            if (duplicated) continue

            const url = URL.createObjectURL(file)

            try {
                const size = await readSize(url)

                if (disposed) {
                    URL.revokeObjectURL(url)

                    break
                }

                if (
                    size.width * size.height >
                    20_000_000
                ) {
                    throw new Error(
                        '图片超过 2000 万像素'
                    )
                }

                photos.value.push({
                    id: crypto.randomUUID(),
                    file,
                    url,
                    width: size.width,
                    height: size.height
                })

                emit(
                    'count-change',
                    photos.value.length
                )

            } catch (error) {
                URL.revokeObjectURL(url)

                emit(
                    'error',
                    error instanceof Error
                        ? error.message
                        : '读取图片失败'
                )
            }
        }

        currentPage.value =
            pageCount.value - 1

    } finally {
        preparing.value = false
    }
}

async function handleChange(event: Event) {
    const input =
        event.target as HTMLInputElement

    const files = Array.from(input.files || [])

    input.value = ''

    await addFiles(files)
}

function handleDragOver(event: DragEvent) {
    if (busy.value) return

    dragging.value = true

    if (event.dataTransfer) {
        event.dataTransfer.dropEffect = 'copy'
    }
}

function handleDragLeave(event: DragEvent) {
    const root =
        event.currentTarget as HTMLElement

    const related =
        event.relatedTarget as Node | null

    if (related && root.contains(related)) {
        return
    }

    dragging.value = false
}

async function handleDrop(event: DragEvent) {
    dragging.value = false

    await addFiles(
        Array.from(event.dataTransfer?.files || [])
    )
}

function getPhotoStyle(index: number) {
    const offset =
        index - (visiblePhotos.value.length - 1) / 2

    return {
        '--rotation': `${offset * 7}deg`,
        '--offset': `${Math.abs(offset) * 4}px`
    }
}

async function animate(
    element: HTMLElement,
    frames: Keyframe[],
    duration: number
) {
    const reduced = window.matchMedia(
        '(prefers-reduced-motion: reduce)'
    ).matches

    const previous = currentAnimation

    const next = element.animate(
        frames,
        {
            duration: reduced ? 1 : duration,

            easing:
                'cubic-bezier(0.3, 0, 0.2, 1)',

            fill: 'forwards'
        }
    )

    currentAnimation = next

    previous?.cancel()

    await next.finished
}

async function handleSelect(
    photo: Photo,
    event: MouseEvent
) {
    if (
        busy.value ||
        selectedId.value === photo.id
    ) {
        return
    }

    const button =
        event.currentTarget as HTMLElement

    const source =
        button.querySelector<HTMLElement>(
            '.photo-print'
        )

    const target =
        document.querySelector<HTMLElement>(
            props.targetSelector
        )

    if (!source || !target) {
        emit('error', '无法定位照片或画板')

        return
    }

    const first =
        source.getBoundingClientRect()

    const clone =
        document.createElement('div')

    const image =
        document.createElement('img')

    image.src = photo.url
    image.alt = ''

    Object.assign(image.style, {
        width: '100%',
        height: '100%',
        objectFit: 'contain',
        display: 'block'
    })

    clone.appendChild(image)

    Object.assign(clone.style, {
        position: 'fixed',

        left: `${first.left}px`,
        top: `${first.top}px`,

        width: `${first.width}px`,
        height: `${first.height}px`,

        padding: '5px',

        background: '#fffaf0',

        borderRadius: '2px',

        boxShadow:
            '0 15px 30px #50301960',

        transformOrigin: 'center center',

        pointerEvents: 'none',

        zIndex: '1000'
    })

    clone.setAttribute('aria-hidden', 'true')

    document.body.appendChild(clone)

    flyingElement = clone

    animating.value = true

    flyingId.value = photo.id

    emit('flight-start')

    try {
        /*
         * 第一段：抽出照片。
         */

        await animate(
            clone,
            [
                {
                    transform: 'translateY(0) rotate(0deg) scale(1)'
                },
                {
                    transform: 'translateY(-76px) rotate(-2deg) scale(1.08)'
                }
            ],
            450
        )

        if (disposed) return

        /*
         * 第二段：载入后端图片。
         */

        const success =
            await props.selectPhoto(photo.file)

        if (!success || disposed) return

        /*
         * 使用真实画板中图片的目标边界。
         *
         * Workbench 在载入成功后会创建
         * .mounted-photo，即使暂时隐藏，
         * 也依然可以获取几何位置。
         */

        await new Promise<void>(resolve => {
            requestAnimationFrame(() => {
                requestAnimationFrame(() => resolve())
            })
        })

        const destination =
            target.querySelector<HTMLElement>(
                '.mounted-photo'
            )

        if (!destination) {
            throw new Error('无法定位照片落板位置')
        }

        const final =
            destination.getBoundingClientRect()

        /*
         * 第三段：滑入黄铜夹片下方。
         */

        await animate(
            clone,
            [
                {
                    left: `${first.left}px`,
                    top: `${first.top}px`,

                    width: `${first.width}px`,
                    height: `${first.height}px`,

                    padding: '5px',

                    transform:
                        'translateY(-65px) rotate(-4deg)'
                },
                {
                    offset: .82,

                    left: `${final.left}px`,
                    top: `${final.top + 12}px`,

                    width: `${final.width}px`,
                    height: `${final.height}px`,

                    padding: '0px',

                    transform:
                        'translateY(0) rotate(0deg)',

                    boxShadow:
                        '0 8px 16px #50301930'
                },
                {
                    left: `${final.left}px`,
                    top: `${final.top}px`,

                    width: `${final.width}px`,
                    height: `${final.height}px`,

                    padding: '0px',

                    transform:
                        'translateY(0) rotate(0deg)',

                    boxShadow:
                        '0 2px 6px #50301920'
                }
            ],
            1100
        )

        selectedId.value = photo.id

    } catch (error) {
        if (!disposed) {
            emit(
                'error',
                error instanceof Error
                    ? error.message
                    : '照片载入失败'
            )
        }

    } finally {
        currentAnimation?.cancel()

        currentAnimation = null

        clone.remove()

        flyingElement = null

        flyingId.value = ''

        animating.value = false

        emit('flight-end')
    }
}

// Restore the selected photo from a portable project without replaying upload animation.
async function restoreProjectPhoto(file: File) {
    const url = URL.createObjectURL(file)
    try {
        const size = await readSize(url)
        if (disposed) { URL.revokeObjectURL(url); return }
        const id = crypto.randomUUID()
        photos.value.forEach(photo => URL.revokeObjectURL(photo.url))
        photos.value = [{ id, file, url, width: size.width, height: size.height }]
        selectedId.value = id
        currentPage.value = 0
        emit('count-change', 1)
    } catch (error) { URL.revokeObjectURL(url); throw error }
}
defineExpose({ restoreProjectPhoto })

onBeforeUnmount(() => {
    disposed = true

    currentAnimation?.cancel()

    flyingElement?.remove()

    photos.value.forEach(photo => {
        URL.revokeObjectURL(photo.url)
    })
})
</script>

<template>
    <section
        class="photo-pocket-stage"
        :class="{ dragging }"
        :aria-busy="busy"
        aria-label="照片袋"
        @dragover.prevent="handleDragOver"
        @dragleave.prevent="handleDragLeave"
        @drop.prevent="handleDrop"
    >
        <input
            ref="fileInput"
            type="file"
            accept=".jpg,.jpeg,.png,.webp"
            multiple
            hidden
            @change="handleChange"
        />

        <div class="pocket">

            <div class="pocket-shadow"></div>

            <div class="pocket-back"></div>

            <div class="pocket-interior"></div>

            <!-- 默认装饰照片 -->

            <div
                v-if="photos.length === 0"
                class="sample-stack"
                aria-hidden="true"
            >
                <div class="sample-photo sample-one">
                    <svg viewBox="0 0 100 90">
                        <rect
                            width="100"
                            height="90"
                            fill="#a6bac4"
                        />

                        <path
                            d="M0 80 L30 20 L65 62 L86 30 L100 65 V90 H0Z"
                            fill="#70858b"
                        />

                        <path
                            d="M21 38 L30 20 L43 36 L32 31Z"
                            fill="#e8e9de"
                        />
                    </svg>
                </div>

                <div class="sample-photo sample-two">
                    <svg viewBox="0 0 100 90">
                        <rect
                            width="100"
                            height="90"
                            fill="#d6ae83"
                        />

                        <circle
                            cx="51"
                            cy="30"
                            r="18"
                            fill="#f6dda1"
                        />

                        <path
                            d="M0 65 Q25 45 60 67 T100 60 V90 H0Z"
                            fill="#8f9d75"
                        />
                    </svg>
                </div>

                <div class="sample-photo sample-three">
                    <svg viewBox="0 0 100 90">
                        <rect
                            width="100"
                            height="90"
                            fill="#bdc79d"
                        />

                        <path
                            d="M0 90 L18 10 L39 90 M25 90 L53 0 L82 90 M65 90 L90 20 L100 70 V90Z"
                            fill="#58764e"
                        />
                    </svg>
                </div>
            </div>

            <!-- 实际照片 -->

            <div v-else class="photo-rail">
                <button
                    v-for="(photo, index) in visiblePhotos"
                    :key="photo.id"
                    type="button"
                    class="photo-slot"
                    :class="{
                        selected: selectedId === photo.id,
                        flying: flyingId === photo.id
                    }"
                    :style="getPhotoStyle(index)"
                    :disabled="busy"
                    :aria-label="`载入 ${photo.file.name}`"
                    :aria-pressed="selectedId === photo.id"
                    :title="photo.file.name"
                    @click="handleSelect(photo, $event)"
                >
                    <div class="photo-print">
                        <img
                            :src="photo.url"
                            :alt="photo.file.name"
                            draggable="false"
                        />

                        <span class="photo-name">
                            {{ photo.file.name }}
                        </span>

                        <span
                            v-if="selectedId === photo.id"
                            class="selected-mark"
                        >
                            使用中
                        </span>
                    </div>
                </button>
            </div>

            <!-- 纸袋正面 -->

            <button
                class="pocket-front"
                type="button"
                :disabled="busy"
                aria-label="上传图片"
                @click="openFilePicker"
            >
                <span class="paper-grain"></span>

                <span class="fold-left"></span>
                <span class="fold-right"></span>

                <span class="pocket-seam"></span>

                <span class="pocket-label">

                    <LoaderCircle
                        v-if="preparing"
                        class="spinner"
                        :size="24"
                    />

                    <ImagePlus
                        v-else-if="photos.length === 0"
                        :size="24"
                        :stroke-width="1.5"
                    />

                    <Plus
                        v-else
                        :size="24"
                    />

                    <span class="label-text">
                        <strong>
                            {{
                                preparing
                                    ? '正在整理照片'
                                    : '上传图片'
                            }}
                        </strong>

                        <small>
                            {{
                                dragging
                                    ? '松开即可添加'
                                    : '或拖拽至此'
                            }}
                        </small>
                    </span>
                </span>

                <span class="pocket-count">
                    {{
                        photos.length
                            ? `${photos.length} PHOTOS`
                            : 'PHOTO ARCHIVE'
                    }}
                </span>
            </button>

            <div
                v-if="pageCount > 1"
                class="pagination"
            >
                <button
                    :disabled="busy || currentPage === 0"
                    aria-label="上一组照片"
                    @click="previousPage"
                >
                    <ChevronLeft :size="15" />
                </button>

                <span>
                    {{ currentPage + 1 }}/{{ pageCount }}
                </span>

                <button
                    :disabled="
                        busy ||
                        currentPage >= pageCount - 1
                    "
                    aria-label="下一组照片"
                    @click="nextPage"
                >
                    <ChevronRight :size="15" />
                </button>
            </div>

        </div>
    </section>
</template>

<style scoped>
.photo-pocket-stage {
    position: relative;
    width: min(470px, 88%);
    height: 150px;
    overflow: visible;
    isolation: isolate;
}

.pocket {
    position: absolute;
    inset: 0;
}

.pocket-shadow {
    position: absolute;
    inset: 55px 12px -5px;

    background: #59391f50;

    border-radius: 12px;

    filter: blur(12px);

    pointer-events: none;
}

.pocket-back {
    position: absolute;
    inset: 30px 9px 0;

    border: 1px solid #a47745;
    border-radius: 8px 8px 3px 3px;

    background:
        url('../../assets/textures/kraft-paper.webp')
        center / cover,
        #bd9464;

    background-blend-mode: multiply;
    background-color: #bd9464;

    box-shadow:
        inset 0 3px 5px #fff2ce40;
}

.pocket-interior {
    position: absolute;

    left: 5%;
    right: 5%;
    top: 34px;

    height: 38px;

    border-radius: 50%;

    background:
        linear-gradient(
            #493019,
            #9e7444
        );

    box-shadow:
        inset 0 8px 12px #39220d70;
}

.sample-stack {
    position: absolute;
    z-index: 2;
    inset: 0;
    pointer-events: none;
}

.sample-photo {
    position: absolute;

    bottom: 36px;

    width: 108px;
    height: 105px;

    padding: 6px 6px 15px;

    border: 1px solid #dbccb7;
    border-radius: 2px;

    background: #fffaf1;

    box-shadow:
        2px 4px 8px #50301955;
}

.sample-photo svg {
    width: 100%;
    height: 100%;
}

.sample-one {
    left: 20%;
    transform: rotate(-13deg);
}

.sample-two {
    left: calc(50% - 54px);
    transform:
        translateY(-14px)
        rotate(3deg);
}

.sample-three {
    right: 20%;
    transform: rotate(13deg);
}

.photo-rail {
    position: absolute;

    /* Independent stacking context: hovering a photo may reorder
       the photos, but must never place it above the pocket front. */
    z-index: 2;
    isolation: isolate;

    left: 8%;
    right: 8%;
    bottom: 38px;

    height: 118px;

    display: flex;

    align-items: flex-end;
    justify-content: center;
}

.photo-slot {
    position: relative;

    flex: 0 1 112px;

    min-width: 0;

    height: 112px;

    margin: 0 -2px;
    padding: 0;

    border: none;
    background: transparent;

    overflow: visible;
}

.photo-print {
    position: absolute;
    inset: 0;

    padding: 5px 5px 19px;

    border: 1px solid #d4c1a5;

    background: #fffaf0;

    box-shadow:
        2px 4px 8px #50301950;

    transform:
        translateY(calc(22px + var(--offset)))
        rotate(var(--rotation));

    transform-origin: bottom center;

    transition:
        transform var(--photo-return-duration, 650ms) var(--ease-natural),
        box-shadow 700ms var(--ease-natural),
        opacity 260ms ease;
    transition-delay: 0ms, 0ms, 0ms;
}

.photo-print img {
    width: 100%;
    height: 100%;

    object-fit: contain;
    background: #eee6d9;

    pointer-events: none;
}

.photo-slot:not(:disabled):hover,
.photo-slot:focus-visible {
    z-index: 15;
}

.photo-slot:not(:disabled):hover .photo-print,
.photo-slot:focus-visible .photo-print {
    transform:
        translateY(-76px)
        rotate(0deg)
        scale(1.36);
    transition-duration: var(--photo-hover-duration), 700ms, 260ms;
    transition-delay: var(--photo-hover-delay), 0ms, 0ms;

    box-shadow:
        0 16px 30px #50301960;
}

.photo-slot:not(:disabled):hover::before {
    content: '';

    position: absolute;
    inset: -125px 0 0;
}

.photo-slot.selected .photo-print {
    border-color: #789b52;
}

.photo-slot.flying .photo-print {
    opacity: 0;
}

.photo-slot:disabled {
    opacity: 1;
}

.photo-name {
    position: absolute;

    bottom: 4px;
    left: 4px;
    right: 4px;

    overflow: hidden;

    white-space: nowrap;
    text-overflow: ellipsis;

    color: #896b51;

    font-size: 9px;
}

.selected-mark {
    position: absolute;

    top: 8px;
    right: 8px;

    padding: 3px 5px;

    border-radius: 3px;

    background: #56833b;
    color: white;

    font-size: 9px;
}

.pocket-front {
    position: absolute;

    /* Opaque foreground always covers the portion still inside. */
    z-index: 5;

    left: 0;
    right: 0;
    bottom: 0;

    width: 100%;
    height: 100px;

    display: flex;
    align-items: center;
    justify-content: center;

    padding: 16px 12px 10px;

    border: 1px solid #b38650;
    border-radius: 4px 4px 8px 8px;

    clip-path:
        polygon(
            0 0,
            50% 10%,
            100% 0,
            97% 100%,
            3% 100%
        );

    background:
        linear-gradient(
            155deg,
            #f1d9b2aa,
            #d7b17f88 55%,
            #bd915eaa
        ),
        url('../../assets/textures/kraft-paper.webp')
        center / cover,
        #d2a875;

    box-shadow:
        inset 0 3px 4px #fff6df70,
        inset 0 -7px 12px #70432320;

    color: #593a25;

    transition:
        filter 220ms ease;
}

.pocket-front:not(:disabled):hover {
    filter: brightness(1.06);
}

.pocket-front:disabled {
    opacity: 1;
}

.paper-grain {
    position: absolute;

    inset: 0;

    background:
        url('../../assets/textures/kraft-paper.webp')
        center / 260px auto;

    opacity: .10;

    mix-blend-mode: multiply;

    pointer-events: none;
}

.fold-left,
.fold-right {
    position: absolute;

    top: 0;
    bottom: 0;

    width: 50%;

    pointer-events: none;
}

.fold-left {
    left: 0;

    background: #79532f12;

    clip-path:
        polygon(0 0, 100% 100%, 0 100%);
}

.fold-right {
    right: 0;

    background: #fff6e71f;

    clip-path:
        polygon(100% 0, 0 100%, 100% 100%);
}

.pocket-seam {
    position: absolute;

    bottom: 9px;
    left: 6%;
    right: 6%;

    height: 1px;

    border-top: 1px dashed #a47b5080;
}

.pocket-label {
    position: relative;

    display: flex;
    align-items: center;

    gap: 12px;

    padding: 9px 20px;

    border: 1px solid #a77a4655;
    border-radius: 3px;

    background: #f3dfb85c;

    pointer-events: none;
}

.label-text {
    display: flex;
    flex-direction: column;

    gap: 5px;

    text-align: left;
}

.label-text strong {
    font-size: 15px;

    font-weight: 600;
    letter-spacing: 2px;
}

.label-text small {
    font-size: 11px;
    color: #795b39;
}

.pocket-count {
    position: absolute;

    right: 7%;
    bottom: 14px;

    font-family: Georgia, serif;

    font-size: 9px;

    letter-spacing: 1px;

    color: #896b51;
}

.pagination {
    position: absolute;

    z-index: 30;

    left: 7%;
    bottom: 12px;

    display: flex;
    align-items: center;
    gap: 5px;

    color: #704323;
    font-size: 10px;
}

.pagination button {
    display: grid;
    place-items: center;

    width: 24px;
    height: 24px;

    padding: 0;

    border: 1px solid #b38650;
    border-radius: 4px;

    background: #efd1a6;

    color: #704323;
}

.dragging .pocket-front {
    background: #dce8c5;
}

.dragging {
    filter: brightness(1.08);
}

.spinner {
    animation: spin 1s linear infinite;
}

@keyframes spin {
    to {
        transform: rotate(360deg);
    }
}

@media (max-height: 740px) {
    .photo-pocket-stage {
        height: 120px;
    }

    .pocket-front {
        height: 76px;
    }

    .sample-photo {
        height: 85px;
        bottom: 24px;
    }

    .photo-rail {
        bottom: 24px;
        height: 96px;
    }

    .photo-slot {
        height: 96px;
    }

    .pocket-count {
        display: none;
    }

    .pocket-label {
        padding: 5px 12px;
    }
}
</style>
