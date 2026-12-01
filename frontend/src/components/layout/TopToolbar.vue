
<script setup lang="ts">
import {
    FolderOpen,
    Plus,
    Save,
    RotateCcw,
    Scan
} from '@lucide/vue'

import ExportMenu from '../common/ExportMenu.vue'

const props = withDefaults(
    defineProps<{
        hasImage?: boolean
        hasResult?: boolean
        canReset?: boolean
        busy?: boolean
        projectEnabled?: boolean
        projectName?: string
    }>(),
    {
        hasImage: false,
        hasResult: false,
        canReset: false,
        busy: false,
        projectEnabled: false,
        projectName: ''
    }
)

const emit = defineEmits<{
    (e: 'home'): void
    (e: 'new-project'): void
    (e: 'open-project'): void
    (e: 'save-project'): void
    (e: 'reset'): void
    (
        e: 'export',
        type: 'original' | 'result' | 'mask'
    ): void
}>()
</script>

<template>
    <header class="top-toolbar">

        <!-- 品牌标识 -->
        <button type="button" class="toolbar-brand brand-home" title="返回首页" aria-label="返回首页" :disabled="props.busy" @click="emit('home')">
            <div class="brand-mark">
                <Scan
                    :size="25"
                    :stroke-width="1.4"
                />
            </div>

            <div class="brand-text">
                <h1>
                    Interactive GrabCut Studio
                </h1>

                <p>
                    <span :title="props.projectName || '交互式图像分割工作台'">{{ props.projectName ? `项目 · ${props.projectName}` : '交互式图像分割工作台' }}</span>
                </p>
            </div>
        </button>

        <!-- 项目操作 -->
        <nav class="toolbar-actions">
            <div class="action-group">
                <button class="toolbar-button" :disabled="props.busy || !props.projectEnabled" title="新建项目" @click="emit('new-project')">
                    <Plus :size="18" /><span>新建项目</span>
                </button>
                <button
                    class="toolbar-button"
                    :disabled="
                        !props.projectEnabled ||
                        props.busy
                    "
                    title="打开本地项目列表或导入 .grabcut 文件"
                    @click="emit('open-project')"
                >
                    <FolderOpen :size="18" />

                    <span>项目列表</span>
                </button>

                <button
                    class="toolbar-button"
                    :disabled="
                        !props.projectEnabled ||
                        !props.hasImage ||
                        props.busy
                    "
                    title="保存当前照片与编辑参数"
                    @click="emit('save-project')"
                >
                    <Save :size="18" />

                    <span>保存项目</span>
                </button>

            </div>

            <div class="toolbar-divider"></div>

            <div class="action-group">
                <button
                    class="toolbar-button"
                    :disabled="
                        !props.canReset ||
                        props.busy
                    "
                    title="重置工作台"
                    @click="emit('reset')"
                >
                    <RotateCcw :size="18" />

                    <span>重置</span>
                </button>
            </div>
        </nav>

        <!-- 独立导出区域 -->
        <div class="export-region">
            <ExportMenu
                :has-image="
                    props.hasImage &&
                    !props.busy
                "
                :has-result="
                    props.hasResult &&
                    !props.busy
                "
                @export="emit('export', $event)"
            />
        </div>

    </header>
</template>

<style scoped>
.brand-text p span{display:block;max-width:clamp(160px,28vw,420px);overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.top-toolbar {
    position: relative;

    z-index: 30;

    flex-shrink: 0;

    height: var(--header-height);

    display: flex;

    align-items: center;
    justify-content: space-between;

    gap: 20px;

    padding: 0 24px;

    background:
        repeating-linear-gradient(
            2deg,
            transparent 0,
            transparent 5px,
            #ffffff04 6px
        ),
        linear-gradient(
            180deg,
            #865532,
            #654024 65%,
            #59351d
        );

    border-bottom: 2px solid #a67c4a;

    box-shadow:
        0 4px 13px #70432340,
        inset 0 1px 2px #ffffff20;
}


/* 品牌区域 */

.toolbar-brand {
    display: flex;

    align-items: center;

    gap: 12px;

    flex-shrink: 0;
}

.brand-mark {
    display: grid;
    place-items: center;

    width: 42px;
    height: 42px;

    border: 1px solid #c39b50;
    border-radius: 9px;

    color: #f0d8a5;

    background:
        linear-gradient(
            135deg,
            #9c7047,
            #704323
        );

    box-shadow:
        inset 0 0 0 3px #c39b5025;
}

.brand-text h1 {
    margin: 0;

    font-family: Georgia, serif;

    font-size: clamp(17px, 1.7vw, 27px);

    font-style: italic;

    font-weight: 600;

    letter-spacing: .3px;

    color: #fff2dd;

    white-space: nowrap;
}

.brand-text p {
    margin: 5px 0 0;

    font-size: 10px;

    letter-spacing: 2px;

    color: #d8b892;
}


/* 操作区域 */

.toolbar-actions,
.action-group {
    display: flex;

    align-items: center;

    gap: 8px;
}

.toolbar-actions {
    margin-left: auto;

    gap: 15px;
}

.toolbar-button {
    display: flex;

    align-items: center;
    justify-content: center;

    gap: 7px;

    min-height: 38px;

    padding: 9px 12px;

    border: 1px solid #b38b60;

    border-radius: 6px;

    background:
        linear-gradient(
            180deg,
            #a97d54,
            #865735
        );

    color: #fff1dc;

    font-size: 12px;

    white-space: nowrap;

    box-shadow:
        inset 0 1px 2px #ffffff20,
        0 2px 4px #38200e25;

    transition:
        background 180ms ease,
        transform 180ms ease;
}

.toolbar-button:not(:disabled):hover {
    background: #b98e64;

    transform: translateY(-1px);
}

.toolbar-button:not(:disabled):active {
    transform: translateY(1px);
}

.toolbar-button:disabled {
    opacity: .4;
}

.toolbar-divider {
    width: 1px;
    height: 30px;

    background: #bb94685c;
}


/* 独立导出 */

.export-region {
    flex-shrink: 0;

    padding-left: 12px;

    border-left: 1px solid #bb94685c;
}


/* 响应式设计 */

@media (max-width: 1200px) {
    .top-toolbar {
        padding: 0 16px;
        gap: 12px;
    }

    .toolbar-button {
        padding: 9px;
    }

    .toolbar-actions {
        gap: 8px;
    }

    .action-group {
        gap: 5px;
    }
}

@media (max-width: 1000px) {
    .toolbar-button span {
        display: none;
    }

    .brand-text h1 {
        font-size: 18px;
    }

    .brand-text p {
        font-size: 9px;
    }
}

@media (max-width: 760px) {
    .brand-text {
        display: none;
    }

    .toolbar-divider {
        display: none;
    }

    .top-toolbar {
        gap: 6px;

        padding: 0 9px;
    }

    .toolbar-button {
        padding: 7px;
    }

    .export-region {
        padding-left: 6px;
    }
}
 .brand-home{border:0;background:transparent;padding:0;text-align:left;color:inherit;cursor:pointer}.brand-home:hover:not(:disabled){filter:brightness(1.13)}.brand-home:disabled{cursor:not-allowed}
</style>
