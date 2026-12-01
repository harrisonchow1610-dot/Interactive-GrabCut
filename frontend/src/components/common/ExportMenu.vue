
<script setup lang="ts">
import {
    ref,
    onMounted,
    onUnmounted
} from 'vue'

import {
    Download,
    ChevronDown,
    Image,
    Layers
} from '@lucide/vue'

type ExportType =
    | 'original'
    | 'result'
    | 'mask'

const props = withDefaults(
    defineProps<{
        hasImage?: boolean
        hasResult?: boolean
    }>(),
    {
        hasImage: false,
        hasResult: false
    }
)

const emit = defineEmits<{
    (e: 'export', type: ExportType): void
}>()

const opened = ref(false)

const root = ref<HTMLElement | null>(null)

const trigger = ref<HTMLButtonElement | null>(null)

function toggleMenu() {
    opened.value = !opened.value
}

function selectExport(type: ExportType) {
    if (
        type === 'original' &&
        !props.hasImage
    ) {
        return
    }

    if (
        type !== 'original' &&
        !props.hasResult
    ) {
        return
    }

    opened.value = false

    emit('export', type)

    trigger.value?.focus()
}

function handleOutside(event: MouseEvent) {
    if (
        root.value &&
        !root.value.contains(
            event.target as Node
        )
    ) {
        opened.value = false
    }
}

function handleEscape(event: KeyboardEvent) {
    if (
        event.key === 'Escape' &&
        opened.value
    ) {
        opened.value = false

        trigger.value?.focus()
    }
}

onMounted(() => {
    document.addEventListener(
        'click',
        handleOutside
    )

    document.addEventListener(
        'keydown',
        handleEscape
    )
})

onUnmounted(() => {
    document.removeEventListener(
        'click',
        handleOutside
    )

    document.removeEventListener(
        'keydown',
        handleEscape
    )
})
</script>

<template>
    <div
        ref="root"
        class="export-container"
    >
        <!-- 独立导出按钮 -->

        <button
            ref="trigger"
            type="button"
            class="export-trigger"
            :class="{ opened }"
            :aria-expanded="opened"
            aria-controls="export-dropdown"
            @click="toggleMenu"
        >
            <Download
                :size="18"
                :stroke-width="1.7"
            />

            <span>导出结果</span>

            <ChevronDown
                class="dropdown-arrow"
                :size="15"
            />
        </button>

        <!-- 导出菜单 -->

        <Transition name="export-menu">
            <div
                v-if="opened"
                id="export-dropdown"
                class="export-dropdown"
                aria-label="导出选项"
            >
                <!-- 菜单标题 -->

                <div class="menu-heading">
                    <div>
                        <h3>导出图像</h3>

                        <small>EXPORT IMAGE</small>
                    </div>

                    <Download :size="19" />
                </div>

                <div class="menu-divider"></div>

                <!-- 透明背景分割结果 -->

                <button
                    type="button"
                    class="export-option"
                    :disabled="!props.hasResult"
                    @click="selectExport('result')"
                >
                    <span class="option-icon result-icon">
                        <Image :size="21" />
                    </span>

                    <span class="option-content">
                        <strong>分割结果</strong>

                        <small>PNG · 透明背景</small>
                    </span>

                    <span class="format-label">
                        PNG
                    </span>
                </button>

                <!-- 黑白分割蒙版 -->

                <button
                    type="button"
                    class="export-option"
                    :disabled="!props.hasResult"
                    @click="selectExport('mask')"
                >
                    <span class="option-icon mask-icon">
                        <Layers :size="21" />
                    </span>

                    <span class="option-content">
                        <strong>分割蒙版</strong>

                        <small>PNG · 二值 Mask</small>
                    </span>

                    <span class="format-label">
                        PNG
                    </span>
                </button>

                <div class="menu-divider"></div>

                <!-- 原始图像 -->

                <button
                    type="button"
                    class="export-option"
                    :disabled="!props.hasImage"
                    @click="selectExport('original')"
                >
                    <span class="option-icon original-icon">
                        <Image :size="21" />
                    </span>

                    <span class="option-content">
                        <strong>原始图像</strong>

                        <small>PNG · 完整图像</small>
                    </span>

                    <span class="format-label">
                        PNG
                    </span>
                </button>

                <!-- 状态提示 -->

                <div class="menu-footer">
                    {{
                        !props.hasImage
                            ? '请先从照片袋中选择图片'
                            : !props.hasResult
                                ? '完成分割后可导出结果及蒙版'
                                : '选择需要导出的图像'
                    }}
                </div>

            </div>
        </Transition>

    </div>
</template>

<style scoped>

/* =====================================
   1. 导出区域
===================================== */

.export-container {
    position: relative;

    flex-shrink: 0;
}


/* =====================================
   2. 黄铜导出按钮
===================================== */

.export-trigger {
    position: relative;

    display: flex;

    align-items: center;
    justify-content: center;

    gap: 9px;

    min-height: 40px;

    padding: 10px 15px;

    border: 1px solid #94703d;

    border-radius: 7px;

    background:
        linear-gradient(
            180deg,
            #f2dba8,
            #dfbd82 48%,
            #cda568
        );

    color: #503019;

    font-size: 13px;

    font-weight: 600;

    white-space: nowrap;

    box-shadow:
        inset 0 1px 2px #ffffff80,
        inset 0 -2px 3px #96713b30,
        0 3px 5px #39200e40;

    transition:
        filter 180ms ease,
        transform 180ms ease,
        box-shadow 180ms ease;
}

.export-trigger:hover {
    filter: brightness(1.08);

    transform: translateY(-1px);

    box-shadow:
        inset 0 1px 2px #ffffff80,
        0 5px 9px #39200e45;
}

.export-trigger:active {
    transform: translateY(1px);
}

.export-trigger.opened {
    background:
        linear-gradient(
            #e6cb94,
            #d3ad70
        );
}

.dropdown-arrow {
    transition:
        transform 280ms ease;
}

.opened .dropdown-arrow {
    transform: rotate(180deg);
}


/* =====================================
   3. 牛皮纸风格导出菜单
===================================== */

.export-dropdown {
    position: absolute;

    z-index: 100;

    top: calc(100% + 14px);
    right: 0;

    width: 275px;

    padding: 13px;

    border: 1px solid #b89b74;

    border-radius: 11px;

    background:
        repeating-linear-gradient(
            125deg,
            transparent 0 4px,
            #896b5105 5px
        ),
        linear-gradient(
            135deg,
            #fff8e9,
            #ebd7b8
        );

    box-shadow:
        0 12px 28px #39200e45,
        inset 0 1px 2px #ffffff70;

    transform-origin: top right;
}


/* 菜单上方连接箭头 */

.export-dropdown::before {
    content: '';

    position: absolute;

    top: -6px;
    right: 24px;

    width: 11px;
    height: 11px;

    background: #f6e6cd;

    border-top: 1px solid #b89b74;
    border-left: 1px solid #b89b74;

    transform: rotate(45deg);
}


/* =====================================
   4. 菜单标题
===================================== */

.menu-heading {
    display: flex;

    align-items: center;
    justify-content: space-between;

    padding: 8px 9px 10px;

    color: #896b51;
}

.menu-heading h3 {
    margin: 0 0 5px;

    font-size: 15px;

    font-weight: 600;

    letter-spacing: 1px;

    color: #593a25;
}

.menu-heading small {
    font-family: Georgia, serif;

    font-size: 9px;

    letter-spacing: 2px;

    color: #a68a66;
}

.menu-divider {
    margin: 7px 5px;

    border-top:
        1px dashed #c3a681;
}


/* =====================================
   5. 导出选项
===================================== */

.export-option {
    width: 100%;

    display: flex;

    align-items: center;

    gap: 10px;

    padding: 11px 8px;

    border: 1px solid transparent;

    border-radius: 6px;

    background: transparent;

    color: #503019;

    text-align: left;

    transition:
        background 180ms ease,
        border-color 180ms ease,
        transform 180ms ease;
}

.export-option:not(:disabled):hover {
    background: #e5d4b8;

    border-color: #c5a77d;

    transform: translateX(2px);
}

.export-option:not(:disabled):active {
    transform: scale(.98);
}

.export-option:disabled {
    opacity: .45;

    cursor: not-allowed;
}


/* =====================================
   6. 文件图标
===================================== */

.option-icon {
    display: flex;

    align-items: center;
    justify-content: center;

    flex-shrink: 0;

    width: 38px;
    height: 38px;

    border-radius: 6px;
}

.result-icon {
    background: #dce8c5;

    border: 1px solid #b6c79d;

    color: #56833b;
}

.mask-icon {
    background: #e3d9ca;

    border: 1px solid #cbb9a2;

    color: #665545;
}

.original-icon {
    background: #ead0aa;

    border: 1px solid #d0af82;

    color: #956035;
}


/* =====================================
   7. 导出选项文字
===================================== */

.option-content {
    flex: 1;

    min-width: 0;

    display: flex;

    flex-direction: column;

    gap: 5px;
}

.option-content strong {
    font-size: 12px;

    font-weight: 600;
}

.option-content small {
    font-size: 10px;

    color: #896b51;
}

.format-label {
    flex-shrink: 0;

    padding: 3px 5px;

    border: 1px solid #c7b08f;

    border-radius: 3px;

    background: #fff6e755;

    color: #896b51;

    font-family: Georgia, serif;

    font-size: 9px;
}


/* =====================================
   8. 底部状态提示
===================================== */

.menu-footer {
    margin-top: 9px;

    padding: 11px 5px 3px;

    border-top: 1px solid #d5bc99;

    color: #896b51;

    font-size: 10px;

    line-height: 1.6;

    text-align: center;
}


/* =====================================
   9. 展开收起动画
===================================== */

.export-menu-enter-active,
.export-menu-leave-active {
    transition:
        opacity 180ms ease,
        transform 280ms
            cubic-bezier(.22,1,.36,1);
}

.export-menu-enter-from,
.export-menu-leave-to {
    opacity: 0;

    transform:
        translateY(-10px)
        scale(.96);
}


/* =====================================
   10. 响应式适配
===================================== */

@media (max-width: 760px) {
    .export-trigger {
        padding: 8px 10px;

        gap: 6px;

        font-size: 11px;
    }

    .export-dropdown {
        width: min(275px, 85vw);
    }
}

@media (prefers-reduced-motion: reduce) {
    .export-trigger,
    .dropdown-arrow,
    .export-option,
    .export-menu-enter-active,
    .export-menu-leave-active {
        transition: none;
    }
}

</style>
