
<script setup lang="ts">
import { ref } from 'vue'

import {
    Scan,
    Paintbrush,
    Eraser,
    Search,
    Hand,
    ZoomIn,
    Undo2,
    Redo2,
    RotateCcw,
    ChevronLeft,
    ChevronRight
} from '@lucide/vue'

import type { ToolType } from '../../types'

const props = withDefaults(
    defineProps<{
        activeTool?: ToolType
        canUndo?: boolean
        canRedo?: boolean
        canClear?: boolean
        busy?: boolean
        brushRadius?: number
    }>(),
    {
        activeTool: 'rectangle',
        canUndo: false,
        canRedo: false,
        canClear: false,
        busy: false,
        brushRadius: 15
    }
)

const emit = defineEmits<{
    (e: 'update:activeTool', tool: ToolType): void
    (e: 'update:brushRadius', radius: number): void
    (e: 'toggle', expanded: boolean): void
    (e: 'undo'): void
    (e: 'redo'): void
    (e: 'clear'): void
}>()

const expanded = ref(false)

const tools = [
    {
        id: 'rectangle',
        label: '矩形选区',
        description: '框选目标区域',
        icon: Scan,
        shortcut: 'R',
        color: '#896b51'
    },
    {
        id: 'foreground',
        label: '前景画笔',
        description: '标记保留区域',
        icon: Paintbrush,
        shortcut: 'F',
        color: '#56833b'
    },
    {
        id: 'background',
        label: '背景画笔',
        description: '标记删除区域',
        icon: Paintbrush,
        shortcut: 'B',
        color: '#b84939'
    },
    { id: 'eraser', label: '橡皮擦', description: '局部擦除标注', icon: Eraser, shortcut: 'E', color: '#896b51' },
    { id: 'magnifier', label: '局部放大镜', description: '观察像素细节', icon: Search, shortcut: 'M', color: '#896b51' },
    {
        id: 'pan',
        label: '平移画布',
        description: '移动图像位置',
        icon: Hand,
        shortcut: 'H',
        color: '#896b51'
    },
    {
        id: 'zoom',
        label: '缩放画布',
        description: '调整观察比例',
        icon: ZoomIn,
        shortcut: 'Z',
        color: '#896b51'
    }
] as const

function togglePouch() {
    expanded.value = !expanded.value
    emit('toggle', expanded.value)
}

function selectTool(tool: ToolType) {
    emit('update:activeTool', tool)
}
</script>

<template>
    <aside
        class="pencil-case"
        :class="{ 'is-expanded': expanded }"
    >
        <div class="leather-shell">

            <!-- 皮革缝线 -->
            <div class="stitch-line"></div>

            <!-- 黄铜铆钉 -->
            <span class="rivet rivet-top-left"></span>
            <span class="rivet rivet-top-right"></span>
            <span class="rivet rivet-bottom-left"></span>
            <span class="rivet rivet-bottom-right"></span>

            <!-- 收起状态 -->
            <div
                class="closed-decoration"
                aria-hidden="true"
            >
                <div class="pouch-label">
                    TOOLS
                </div>

                <!-- 装饰画笔 -->
                <div class="brush-decoration">
                    <div class="decor-pencil"></div>

                    <div class="decor-brush">
                        <span class="brush-hair"></span>
                        <span class="brush-metal"></span>
                    </div>
                </div>

                <!-- 动态竖排标题 -->
                <div class="vertical-label">
                    <span>绘</span>
                    <span>图</span>
                    <span>工</span>
                    <span>具</span>
                </div>
            </div>

            <!-- 展开状态 -->
            <div
                class="linen-panel"
                :inert="!expanded"
                :aria-hidden="!expanded"
            >
                <header class="panel-heading">
                    <span class="heading-line"></span>

                    <div>
                        <h2>绘图工具</h2>
                        <p>ARTIST TOOLS</p>
                    </div>

                    <span class="heading-line"></span>
                </header>

                <!-- 工具列表 -->
                <div class="tool-list">
                    <button
                        v-for="tool in tools"
                        :key="tool.id"
                        class="tool-button"
                        :class="{
                            active: props.activeTool === tool.id
                        }"
                        :aria-pressed="props.activeTool === tool.id"
                        :disabled="props.busy"
                        :title="tool.description"
                        @click="selectTool(tool.id)"
                    >
                        <span
                            class="tool-icon"
                            :style="{ color: tool.color }"
                        >
                            <component
                                :is="tool.icon"
                                :size="23"
                                :stroke-width="1.6"
                            />
                        </span>

                        <span class="tool-text">
                            <strong>{{ tool.label }}</strong>
                            <small>{{ tool.description }}</small>
                        </span>

                        <kbd>{{ tool.shortcut }}</kbd>
                    </button>
                </div>

                <section class="brush-adjust" aria-label="画笔粗细">
                    <label for="pouch-brush-radius" class="brush-adjust-heading">
                        <span>画笔粗细</span><strong>{{ props.brushRadius * 2 }} px</strong>
                    </label>
                    <div class="brush-adjust-controls">
                        <span class="brush-preview" aria-hidden="true">
                            <span :style="{ width: `${4 + 24 * Math.sqrt(props.brushRadius / 200)}px`, height: `${4 + 24 * Math.sqrt(props.brushRadius / 200)}px`, background: props.activeTool === 'eraser' ? '#896b51' : props.activeTool === 'background' ? '#b84939' : '#56833b' }"></span>
                        </span>
                        <input id="pouch-brush-radius" type="range" min="1" max="200" step="1"
                            :value="props.brushRadius" :disabled="props.busy"
                            :aria-valuetext="`直径 ${props.brushRadius * 2} 像素`"
                            @input="emit('update:brushRadius', Number(($event.target as HTMLInputElement).value))" />
                    </div>
                    <small>原图像素 · 滚轮可调整笔刷与橡皮</small>
                </section>
                <div class="linen-divider"></div>

                <!-- 操作历史 -->
                <div class="history-heading">
                    操作历史
                </div>

                <div class="history-tools">
                    <button
                        class="history-button"
                        :disabled="!props.canUndo"
                        @click="emit('undo')"
                    >
                        <Undo2 :size="21" />
                        <span>撤销</span>
                    </button>

                    <button
                        class="history-button"
                        :disabled="!props.canRedo"
                        @click="emit('redo')"
                    >
                        <Redo2 :size="21" />
                        <span>重做</span>
                    </button>
                </div>

                <button type="button" class="history-button clear-canvas" :disabled="!props.canClear" @click="emit('clear')"><RotateCcw :size="17" /> <span>重置画布</span></button>

                <div class="pouch-footer">
                    GRABCUT STUDIO
                </div>
            </div>

        </div>

        <!-- 独立侧边拉扣 -->
        <button
            class="leather-strap"
            :aria-expanded="expanded"
            :aria-label="expanded ? '收起笔袋' : '展开笔袋'"
            :title="expanded ? '收起笔袋' : '展开笔袋'"
            @click="togglePouch"
        >
            <span class="strap-stitch"></span>

            <span class="brass-clasp">
                <ChevronLeft
                    v-if="expanded"
                    :size="17"
                />

                <ChevronRight
                    v-else
                    :size="17"
                />
            </span>
        </button>

    </aside>
</template>

<style scoped>

/* ========================================
   1. 笔袋外部容器
======================================== */

.pencil-case {
    position: relative;

    flex-shrink: 0;

    width: var(--pouch-collapsed-width);
    height: 94%;

    min-height: 0;

    /* 为侧边拉扣预留空间 */
    margin-right: 28px;

    container-type: size;
    container-name: pencil-pouch;

    transition:
        width var(--transition-smooth);
}

.pencil-case.is-expanded {
    width: var(--pouch-expanded-width);
}


/* ========================================
   2. 皮革外壳
======================================== */

.leather-shell {
    position: relative;

    width: 100%;
    height: 100%;

    border-radius: 19px;

    background:
        repeating-linear-gradient(
            127deg,
            transparent 0,
            transparent 3px,
            rgba(255,255,255,.025) 4px,
            transparent 5px
        ),
        linear-gradient(
            110deg,
            #b37a4f 0%,
            #995f38 26%,
            #89512e 75%,
            #704021 100%
        );

    border: 1px solid #63391f;

    box-shadow:
        inset 2px 2px 6px rgba(255,219,169,.3),
        inset -4px -4px 12px rgba(58,26,9,.28),
        4px 8px 18px rgba(79,42,20,.32);
}

.stitch-line {
    position: absolute;

    inset: 7px;

    border: 1px dashed var(--leather-stitch);

    border-radius: 12px;

    pointer-events: none;
}


/* ========================================
   3. 黄铜铆钉
======================================== */

.rivet {
    position: absolute;

    width: 8px;
    height: 8px;

    z-index: 3;

    border-radius: 50%;

    background:
        radial-gradient(
            circle at 30% 25%,
            #ffebac,
            #c39b50 50%,
            #80602d 100%
        );

    border: 1px solid #86602a;

    box-shadow:
        0 1px 3px rgba(0,0,0,.3);
}

.rivet-top-left {
    top: 13px;
    left: 13px;
}

.rivet-top-right {
    top: 13px;
    right: 13px;
}

.rivet-bottom-left {
    bottom: 13px;
    left: 13px;
}

.rivet-bottom-right {
    bottom: 13px;
    right: 13px;
}


/* ========================================
   4. 笔袋收起状态
======================================== */

.closed-decoration {
    position: absolute;

    inset: 0;

    display: flex;
    flex-direction: column;

    align-items: center;

    padding-top: clamp(18px, 6cqh, 48px);
    padding-bottom: clamp(20px, 5cqh, 40px);

    overflow: hidden;

    opacity: 1;

    transition:
        opacity 180ms ease,
        transform 300ms ease;

    pointer-events: none;
}

.is-expanded .closed-decoration {
    opacity: 0;

    transform: translateX(-12px);
}

.pouch-label {
    flex-shrink: 0;

    color: #f3d7b1;

    font-family: Georgia, serif;

    font-size: clamp(8px, 1.6cqh, 12px);

    letter-spacing: 3px;

    text-shadow:
        0 1px 2px #63391f;

    user-select: none;
}


/* ========================================
   5. 装饰画笔
======================================== */

.brush-decoration {
    position: relative;

    flex-shrink: 0;

    width: 48px;

    height: clamp(65px, 20cqh, 155px);

    margin-top: clamp(12px, 4cqh, 32px);
}

.decor-pencil {
    position: absolute;

    left: 9px;
    top: 12px;

    width: 9px;
    height: 80%;

    border-radius: 2px;

    background:
        linear-gradient(
            90deg,
            #9b6535,
            #e5bc77 35%,
            #f2d19b 60%,
            #ad783e
        );

    transform: rotate(-12deg);

    box-shadow:
        2px 3px 5px #59391f70;
}

.decor-pencil::before {
    content: '';

    position: absolute;

    top: -17px;
    left: 0;

    width: 0;
    height: 0;

    border-left: 4.5px solid transparent;
    border-right: 4.5px solid transparent;
    border-bottom: 17px solid #ddb887;
}

.decor-pencil::after {
    content: '';

    position: absolute;

    top: -17px;
    left: 3px;

    width: 3px;
    height: 6px;

    background: #473629;

    border-radius: 50% 50% 0 0;
}

.decor-brush {
    position: absolute;

    left: 27px;
    top: 25%;

    width: 8px;
    height: 70%;

    border-radius: 4px;

    background:
        linear-gradient(
            90deg,
            #40582d,
            #85a363,
            #435d31
        );

    transform: rotate(10deg);

    box-shadow:
        2px 3px 5px #59391f70;
}

.brush-metal {
    position: absolute;

    left: -1px;
    top: -10px;

    width: 10px;
    height: 16px;

    background:
        linear-gradient(
            90deg,
            #96763c,
            #e4ce94,
            #a78342
        );

    border-radius: 2px;
}

.brush-hair {
    position: absolute;

    left: -2px;
    top: -28px;

    width: 12px;
    height: 20px;

    background:
        linear-gradient(
            90deg,
            #433224,
            #806549,
            #423023
        );

    border-radius: 70% 15% 20% 20%;
}


/* ========================================
   6. 动态竖排标题
======================================== */

.vertical-label {
    display: flex;
    flex-direction: column;

    align-items: center;
    justify-content: space-evenly;

    flex: 1;

    min-height: 0;

    width: 100%;

    margin-top: clamp(8px, 3cqh, 28px);

    padding: 0 0 clamp(8px, 4cqh, 32px);

    color: #f3d7b1;

    font-size: clamp(10px, 2.8cqh, 23px);

    font-weight: 500;

    line-height: 1.2;

    text-shadow:
        0 1px 2px #59391f80;

    user-select: none;
}

.vertical-label span {
    display: block;

    flex-shrink: 0;

    text-align: center;
}


/* ========================================
   7. 帆布内衬
======================================== */

.linen-panel {
    position: absolute;

    inset: 30px 11px;

    padding: 14px 10px;

    display: flex;
    flex-direction: column;

    background:
        repeating-linear-gradient(
            0deg,
            transparent 0,
            transparent 3px,
            rgba(136,101,63,.04) 4px
        ),
        repeating-linear-gradient(
            90deg,
            transparent 0,
            transparent 3px,
            rgba(136,101,63,.04) 4px
        ),
        linear-gradient(
            135deg,
            #fff3df,
            #eddbbd
        );

    border: 1px solid #c7a47c;

    border-radius: 9px;

    box-shadow:
        inset 0 2px 8px #986b3925,
        0 2px 6px #51301540;

    opacity: 0;

    visibility: hidden;

    overflow-x: hidden;
    overflow-y: auto;

    transform: translateX(-10px);

    transition:
        opacity 160ms ease,
        transform var(--transition-normal),
        visibility 0s linear 160ms;
}

.is-expanded .linen-panel {
    opacity: 1;

    visibility: visible;

    transform: translateX(0);

    transition-delay:
        130ms,
        100ms,
        0ms;
}


/* ========================================
   8. 展开状态标题
======================================== */

.panel-heading {
    display: flex;

    align-items: center;
    justify-content: center;

    flex-shrink: 0;

    gap: 8px;

    margin-bottom: clamp(8px, 2.5cqh, 24px);

    white-space: nowrap;
}

.panel-heading h2 {
    margin: 0;

    font-size: clamp(12px, 7.5cqw, 19px);

    font-weight: 600;

    letter-spacing: clamp(1px, 1.5cqw, 3px);

    text-align: center;
}

.panel-heading p {
    margin: 5px 0 0;

    text-align: center;

    font-family: Georgia, serif;

    font-size: clamp(7px, 4cqw, 10px);

    letter-spacing: 1.5px;

    color: var(--text-secondary);
}

.heading-line {
    height: 1px;

    width: 16px;

    background: #b99a75;
}


/* ========================================
   9. 绘图工具列表
======================================== */

.tool-list {
    display: flex;
    flex-direction: column;

    flex-shrink: 0;

    gap: clamp(5px, 1.3cqh, 12px);

    min-width: 0;
}

.tool-button {
    width: 100%;

    min-height: clamp(40px, 8.5cqh, 68px);

    display: flex;
    align-items: center;

    gap: 8px;

    padding: 7px;

    border: 1px solid #d4bfa1;

    border-radius: 7px;

    background:
        linear-gradient(
            135deg,
            #fff8ed,
            #f1e2cc
        );

    color: var(--text-primary);

    text-align: left;

    transition:
        background 180ms ease,
        box-shadow 180ms ease,
        transform 180ms ease;
}

.tool-button:hover {
    transform: translateX(2px);

    background: #fff9ee;

    box-shadow:
        0 3px 7px #8d62331a;
}

.tool-button:active {
    transform: scale(.98);
}

.tool-button.active {
    background:
        linear-gradient(
            135deg,
            #e9f0d8,
            #cdddb7
        );

    border-color: #8ca66d;

    box-shadow:
        inset 3px 0 0 #56833b,
        0 2px 4px #526b3020;
}

.tool-icon {
    display: flex;

    align-items: center;
    justify-content: center;

    flex-shrink: 0;

    width: 28px;
}

.tool-text {
    display: flex;
    flex-direction: column;

    gap: 4px;

    flex: 1;

    white-space: nowrap;
}

.tool-text strong {
    font-size: clamp(11px, 2cqh, 14px);

    font-weight: 600;
}

.tool-text small {
    font-size: clamp(8px, 1.4cqh, 10px);

    color: var(--text-secondary);
}

kbd {
    font-family: inherit;

    font-size: 10px;

    padding: 2px 4px;

    border-radius: 3px;

    border: 1px solid #bdab91;

    background: #ffffff50;

    color: #896b51;
}


/* ========================================
   10. 撤销与重做
======================================== */

.linen-divider {
    flex-shrink: 0;

    margin:
        clamp(10px, 2.5cqh, 22px)
        0
        10px;

    border-top: 1px dashed #c1a583;
}

.history-heading {
    flex-shrink: 0;

    font-size: 10px;

    letter-spacing: 2px;

    color: var(--text-secondary);

    margin-bottom: 9px;
}

.history-tools {
    display: flex;

    flex-shrink: 0;

    gap: 8px;
}

.history-button {
    display: flex;

    flex: 1;

    align-items: center;
    justify-content: center;

    gap: 5px;

    padding: clamp(6px, 1.4cqh, 12px) 3px;

    border: 1px solid #cdb598;

    border-radius: 6px;

    background: #fff6e7;

    color: var(--text-primary);

    font-size: 11px;

    transition:
        background 180ms ease,
        transform 180ms ease;
}

.history-button:not(:disabled):hover {
    background: #e9d9bf;
}

.history-button:not(:disabled):active {
    transform: scale(.96);
}

.pouch-footer {
    margin-top: auto;

    padding-top: 15px;

    font-family: Georgia, serif;

    font-size: 8px;

    letter-spacing: 2px;

    color: #a48b6e;

    text-align: center;

    white-space: nowrap;
}


/* ========================================
   11. 独立侧边拉扣（核心修改）
======================================== */

.leather-strap {
    position: absolute;

    z-index: 5;

    top: 50%;

    /* 按钮仅与笔袋边缘重叠 8px */
    right: -28px;

    width: 36px;
    height: 46px;

    padding: 0;

    transform: translateY(-50%);

    border-radius: 5px 12px 12px 5px;

    border: 1px solid #623718;

    background:
        linear-gradient(
            135deg,
            #ab7146,
            #794323
        );

    box-shadow:
        2px 3px 6px #56301d55,
        inset 0 1px 2px #ffffff30;

    display: flex;

    align-items: center;
    justify-content: center;

    transition:
        filter 180ms ease,
        transform 180ms ease,
        box-shadow 180ms ease;
}

.leather-strap:hover {
    filter: brightness(1.12);

    box-shadow:
        3px 4px 9px #56301d65,
        inset 0 1px 2px #ffffff40;
}

.leather-strap:active {
    transform: translateY(-50%) scale(.96);
}

.strap-stitch {
    position: absolute;

    inset: 4px;

    border: 1px dashed #d5ac81;

    border-radius: 3px 8px 8px 3px;

    pointer-events: none;
}

.brass-clasp {
    position: relative;

    width: 24px;
    height: 24px;

    display: flex;

    align-items: center;
    justify-content: center;

    border-radius: 50%;

    background:
        radial-gradient(
            circle at 30% 25%,
            #ffe8a7,
            #c39b50 55%,
            #8d682c
        );

    border: 1px solid #80602d;

    color: #65451e;

    box-shadow:
        inset 0 0 0 2px #e2c27c60,
        0 2px 4px #4b290e60;
}


/* ========================================
   12. 容器响应式布局
======================================== */

@container pencil-pouch (max-height: 580px) {
    .linen-panel {
        inset: 25px 10px;

        padding: 10px 8px;
    }

    .panel-heading {
        margin-bottom: 9px;
    }

    .tool-list {
        gap: 5px;
    }

    .tool-button {
        min-height: 42px;

        padding: 5px;
    }

    .linen-divider {
        margin: 10px 0 7px;
    }

    .pouch-footer {
        display: none;
    }
}

@container pencil-pouch (max-height: 420px) {
    .closed-decoration {
        padding-top: 18px;

        padding-bottom: 12px;
    }

    .brush-decoration {
        height: 65px;

        margin-top: 14px;
    }

    .vertical-label {
        margin-top: 8px;

        font-size: clamp(10px, 3cqh, 15px);
    }

    .tool-text small {
        display: none;
    }

    .panel-heading p {
        display: none;
    }

    .tool-button {
        min-height: 36px;
    }
}

@container pencil-pouch (max-height: 280px) {
    .brush-decoration {
        display: none;
    }

    .vertical-label {
        padding-bottom: 6px;
    }
}

.clear-canvas { width: 100%; margin-top: 7px; flex: 0 0 auto; flex-direction: row; justify-content: center; gap: 6px; }

.brush-adjust { flex: 0 0 auto; margin-top: 10px; padding: 8px 7px 6px; background: #fff6e7a8; border: 1px solid #cbb18e; border-radius: 7px; color: var(--text-primary); }
.brush-adjust-heading { display: flex; justify-content: space-between; align-items: center; gap: 4px; font-size: 11px; }
.brush-adjust-heading strong { font-variant-numeric: tabular-nums; font-size: 11px; }
.brush-adjust-controls { display: flex; align-items: center; gap: 6px; min-height: 32px; }
.brush-preview { width: 32px; height: 32px; display: grid; place-items: center; flex: 0 0 32px; }
.brush-preview span { display: block; border-radius: 50%; opacity: .85; }
.brush-adjust input { flex: 1; width: 0; min-width: 0; accent-color: #926339; cursor: pointer; }
.brush-adjust input:disabled { cursor: not-allowed; }
.brush-adjust small { display: block; font-size: 9px; color: var(--text-secondary); }
</style>
