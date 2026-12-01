<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useId } from 'vue'
import { Check, Clock3, FileUp, FolderOpen, Pencil, Search, Trash2, X } from '@lucide/vue'
import {
  deleteLocalProject,
  listLocalProjects,
  renameLocalProject,
  type LocalProjectSummary
} from '../../composables/projectLibrary'

const emit = defineEmits<{
  (event: 'select', id: string): void
  (event: 'import'): void
  (event: 'renamed', id: string, name: string): void
  (event: 'deleted', id: string): void
}>()

const dialog = ref<HTMLDialogElement | null>(null)
const projects = ref<LocalProjectSummary[]>([])
const previewUrls = ref<Record<string, string>>({})
const loading = ref(false)
const error = ref('')
const search = ref('')
const renamingId = ref<string | null>(null)
const renameValue = ref('')
const deletingId = ref<string | null>(null)
const renameInputId = useId()

const filteredProjects = computed(() => {
  const query = search.value.trim().toLocaleLowerCase()
  if (!query) return projects.value
  return projects.value.filter(project =>
    `${project.name} ${project.filename}`.toLocaleLowerCase().includes(query)
  )
})

function releasePreviews() {
  Object.values(previewUrls.value).forEach(url => URL.revokeObjectURL(url))
  previewUrls.value = {}
}

async function refresh() {
  loading.value = true
  error.value = ''
  try {
    const rows = await listLocalProjects()
    releasePreviews()
    projects.value = rows
    const next: Record<string, string> = {}
    for (const row of rows) {
      if (row.previewFile) next[row.id] = URL.createObjectURL(row.previewFile)
    }
    previewUrls.value = next
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '无法读取本地项目列表。'
  } finally {
    loading.value = false
  }
}

async function open() {
  search.value = ''
  renamingId.value = null
  deletingId.value = null
  if (!dialog.value?.open) dialog.value?.showModal()
  await refresh()
}

function close() {
  dialog.value?.close()
}

function choose(id: string) {
  close()
  emit('select', id)
}

function importProject() {
  close()
  emit('import')
}

function beginRename(project: LocalProjectSummary) {
  deletingId.value = null
  renamingId.value = project.id
  renameValue.value = project.name
}

async function commitRename(id: string) {
  const name = renameValue.value.trim()
  if (!name) {
    error.value = '项目名称不能为空。'
    return
  }
  if (name.length > 60) {
    error.value = '项目名称最多 60 个字符。'
    return
  }
  try {
    await renameLocalProject(id, name)
    emit('renamed', id, name)
    renamingId.value = null
    error.value = ''
    await refresh()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '重命名失败。'
  }
}

async function confirmDelete(id: string) {
  try {
    await deleteLocalProject(id)
    emit('deleted', id)
    deletingId.value = null
    if (renamingId.value === id) renamingId.value = null
    await refresh()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '删除项目失败。'
  }
}

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '时间未知'
  return new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
  }).format(date)
}

defineExpose({ open, close, refresh })
onBeforeUnmount(releasePreviews)
</script>

<template>
  <dialog ref="dialog" class="project-library-dialog" aria-labelledby="project-library-title" @click.self="close">
    <header class="library-heading">
      <div class="library-title-group">
        <span class="library-emblem" aria-hidden="true"><FolderOpen :size="25" /></span>
        <div>
          <h2 id="project-library-title">本地项目册</h2>
          <p lang="en">YOUR PROJECT COLLECTION</p>
        </div>
      </div>
      <button class="library-close" type="button" aria-label="关闭项目列表" @click="close"><X :size="21" /></button>
    </header>

    <div class="library-toolbar">
      <label class="library-search">
        <Search :size="17" />
        <input v-model="search" type="search" placeholder="搜索项目名称或原始图片…" aria-label="搜索本地项目" />
      </label>
      <button class="library-import" type="button" :disabled="loading" @click="importProject"><FileUp :size="17" /> 导入 .grabcut</button>
    </div>

    <p class="library-message" :class="{ error }" aria-live="polite">{{ error || '项目保存在当前浏览器中。建议同时导出 .grabcut 文件作为备份。' }}</p>

    <div v-if="loading" class="library-empty"><span class="library-spinner" />正在整理项目册…</div>
    <div v-else-if="!projects.length" class="library-empty">
      <div class="empty-folder"><FolderOpen :size="35" /></div>
      <strong>这里还没有保存的项目</strong>
      <span>进入工作台上传图片，然后点击「保存项目」，项目就会出现在这里。</span>
      <button type="button" @click="importProject"><FileUp :size="16" /> 导入已有项目文件</button>
    </div>
    <div v-else-if="!filteredProjects.length" class="library-empty compact-empty">没有找到匹配的项目，请换一个关键词。</div>
    <div v-else class="library-grid">
      <article v-for="project in filteredProjects" :key="project.id" class="project-card">
        <div class="project-preview">
          <img v-if="previewUrls[project.id]" :src="previewUrls[project.id]" :alt="`${project.name} 的图片预览`" />
          <div v-else class="empty-project-preview"><FolderOpen :size="31" /><span>空白项目</span></div>
          <div class="preview-vignette" />
          <span class="project-state" :class="{ segmented: project.segmented }">{{ project.segmented ? '已完成分割' : '进行中' }}</span>
        </div>
        <div class="project-card-body">
          <template v-if="renamingId === project.id">
            <label class="sr-only" :for="renameInputId">新的项目名称</label>
            <input :id="renameInputId" v-model="renameValue" class="rename-field" maxlength="60" @keydown.enter.prevent="commitRename(project.id)" @keydown.esc="renamingId = null" />
            <div class="rename-actions">
              <button type="button" @click="renamingId = null">取消</button>
              <button type="button" class="confirm-rename" @click="commitRename(project.id)"><Check :size="14" /> 保存名称</button>
            </div>
          </template>
          <template v-else>
            <h3 :title="project.name">{{ project.name }}</h3>
            <p class="project-filename">{{ project.filename || '尚未添加图片' }}</p>
            <p class="project-updated"><Clock3 :size="13" /> 最近保存 {{ formatDate(project.updatedAt) }}</p>
            <div v-if="deletingId === project.id" class="delete-confirm">
              <span>确定从本地项目册删除？</span>
              <div><button type="button" @click="deletingId = null">取消</button><button type="button" class="delete-yes" @click="confirmDelete(project.id)">确认删除</button></div>
            </div>
            <div v-else class="project-actions">
              <button class="project-open" type="button" @click="choose(project.id)"><FolderOpen :size="15" /> 打开项目</button>
              <button type="button" class="project-icon-button" title="重命名" aria-label="重命名项目" @click="beginRename(project)"><Pencil :size="15" /></button>
              <button type="button" class="project-icon-button delete" title="删除" aria-label="删除项目" @click="deletingId = project.id"><Trash2 :size="15" /></button>
            </div>
          </template>
        </div>
      </article>
    </div>

    <footer class="library-footer">
      <span>本地浏览器存储 · 不会自动同步到其他设备</span>
      <button type="button" @click="close">完成</button>
    </footer>
  </dialog>
</template>

<style scoped>
.project-library-dialog{width:min(920px,calc(100vw - 30px));max-height:min(820px,calc(100dvh - 30px));padding:0;overflow:hidden;border:1px solid #bd925d;border-radius:17px;color:#55361f;background:radial-gradient(ellipse at 10% 0%,#fff1d8,transparent 50%),linear-gradient(145deg,#f4dfbf,#e8cba2 70%,#dfbd8e);box-shadow:0 32px 100px #1e1009a6,inset 0 1px #fff8e8;}
.project-library-dialog::backdrop{background:#21130bbd;backdrop-filter:blur(9px)}
.library-heading{display:flex;align-items:center;justify-content:space-between;padding:22px 26px 17px;border-bottom:1px solid #bd966b80;background:linear-gradient(110deg,#fff0d7a8,#e8cba260)}
.library-title-group{display:flex;align-items:center;gap:13px}.library-emblem{display:grid;place-items:center;width:46px;height:46px;border:1px solid #b58b53;border-radius:10px;background:linear-gradient(145deg,#f9e5bd,#c79a61);box-shadow:inset 0 1px 2px #fff9e8;color:#674529}.library-title-group h2{margin:0;font-family:Georgia,'Noto Serif SC',serif;font-size:24px;letter-spacing:.04em}.library-title-group p{margin:4px 0 0;color:#946c43;font:italic 11px Georgia,serif;letter-spacing:.16em}.library-close{display:grid;place-items:center;width:38px;height:38px;border:1px solid #c29b6c;border-radius:8px;background:#fff3df;color:#68482a;cursor:pointer}.library-close:hover{background:#f4dfc0}
.library-toolbar{display:flex;gap:12px;padding:17px 26px 8px}.library-search{display:flex;align-items:center;gap:9px;flex:1;min-width:0;height:42px;padding:0 12px;border:1px solid #c5a078;border-radius:8px;background:#fff8eb;color:#906d48;box-shadow:inset 0 2px 4px #69401b0d}.library-search input{width:100%;border:0;outline:0;background:transparent;color:#56371f;font-size:13px}.library-import{display:flex;align-items:center;gap:7px;padding:0 14px;border:1px solid #ad8150;border-radius:8px;background:linear-gradient(#fff0d6,#e8c89b);color:#654326;font-weight:650;white-space:nowrap;cursor:pointer}.library-import:hover{filter:brightness(1.04);transform:translateY(-1px)}
.library-message{min-height:20px;margin:0;padding:3px 26px 10px;color:#86613d;font-size:11px}.library-message.error{color:#a3422d}
.library-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;max-height:min(510px,calc(100dvh - 260px));overflow:auto;padding:4px 26px 20px;scrollbar-color:#b28a5d #ead5b4;scrollbar-width:thin}
.project-card{min-width:0;overflow:hidden;border:1px solid #c6a27a;border-radius:11px;background:linear-gradient(150deg,#fff4e1,#f0ddc1);box-shadow:0 5px 13px #69401b14,inset 0 1px #fff9eb;transition:transform .2s,box-shadow .2s}.project-card:hover{transform:translateY(-3px);box-shadow:0 9px 20px #69401b26,inset 0 1px #fff9eb}.project-preview{position:relative;height:132px;overflow:hidden;background:repeating-conic-gradient(#e8d8bd 0 25%,#f8eedc 0 50%) 50%/18px 18px}.project-preview img{width:100%;height:100%;object-fit:cover;display:block}.empty-project-preview{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:7px;width:100%;height:100%;color:#98744c;font-size:11px;background:radial-gradient(ellipse at 50% 35%,#fff1d9,#e6cfaa 78%)}.preview-vignette{position:absolute;inset:0;box-shadow:inset 0 -22px 24px #3b241d26;pointer-events:none}.project-state{position:absolute;left:9px;bottom:8px;padding:4px 7px;border:1px solid #d7b17d;border-radius:5px;background:#fff1d9e8;color:#78542e;font-size:10px}.project-state.segmented{border-color:#84985b;background:#e8efcfed;color:#526d35}
.project-card-body{padding:11px 12px 12px}.project-card-body h3{overflow:hidden;margin:0;color:#56371f;font-size:15px;text-overflow:ellipsis;white-space:nowrap}.project-filename{overflow:hidden;margin:5px 0 7px;color:#9a7854;font-size:10px;text-overflow:ellipsis;white-space:nowrap}.project-updated{display:flex;align-items:center;gap:5px;margin:0;color:#886440;font-size:10px}.project-actions{display:flex;gap:6px;margin-top:11px}.project-open{display:flex;align-items:center;justify-content:center;gap:5px;flex:1;min-height:34px;border:1px solid #657a43;border-radius:6px;background:linear-gradient(135deg,#82945a,#586e3a);color:#fff8e8;font-size:11px;font-weight:650;cursor:pointer}.project-open:hover{filter:brightness(1.08)}.project-icon-button{display:grid;place-items:center;width:34px;height:34px;border:1px solid #c5a078;border-radius:6px;background:#fff4e1;color:#795637;cursor:pointer}.project-icon-button:hover{background:#f2dfc3}.project-icon-button.delete:hover{border-color:#bd816a;background:#f5ded0;color:#9d4d36}
.rename-field{width:100%;height:34px;padding:5px 8px;border:1px solid #b58b5a;border-radius:6px;background:#fff8eb;color:#55361f}.rename-actions{display:flex;justify-content:flex-end;gap:6px;margin-top:9px}.rename-actions button,.delete-confirm button{padding:6px 9px;border:1px solid #c3a078;border-radius:5px;background:#fff4e1;color:#654326;font-size:10px;cursor:pointer}.rename-actions .confirm-rename{display:flex;align-items:center;gap:4px;border-color:#637a40;background:#6c8248;color:#fff}.delete-confirm{margin-top:10px;padding:8px;border:1px solid #d6a38b;border-radius:7px;background:#f7e4d8;color:#86442f;font-size:10px}.delete-confirm div{display:flex;justify-content:flex-end;gap:6px;margin-top:7px}.delete-confirm .delete-yes{border-color:#a95c45;background:#a95c45;color:white}
.library-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;min-height:260px;margin:0 26px 20px;padding:24px;border:1px dashed #bd9a70;border-radius:12px;background:#fff2dc70;text-align:center;color:#8b6844}.library-empty strong{color:#634329;font-size:16px}.library-empty span{max-width:390px;font-size:12px;line-height:1.7}.empty-folder{display:grid;place-items:center;width:62px;height:62px;border:1px solid #c6a174;border-radius:50%;background:#f6e3c4;color:#8c6944}.library-empty button{display:flex;align-items:center;gap:7px;margin-top:5px;padding:8px 13px;border:1px solid #b78b56;border-radius:7px;background:#fff1d9;color:#674729;cursor:pointer}.compact-empty{min-height:150px}.library-spinner{width:22px;height:22px;border:2px solid #c9aa81;border-top-color:#6f8348;border-radius:50%;animation:library-spin .8s linear infinite}.library-footer{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 26px;border-top:1px solid #bd966b80;background:#e6c99f80;color:#896641;font-size:10px}.library-footer button{padding:8px 17px;border:1px solid #a77b4b;border-radius:7px;background:linear-gradient(#fff0d6,#e5c18e);color:#5d3c20;font-size:12px;cursor:pointer}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}@keyframes library-spin{to{transform:rotate(360deg)}}
@media(max-width:720px){.library-grid{grid-template-columns:repeat(2,minmax(0,1fr));padding-left:16px;padding-right:16px}.library-heading{padding-left:17px;padding-right:17px}.library-toolbar{padding-left:17px;padding-right:17px}.library-message{padding-left:17px;padding-right:17px}.library-footer{padding-left:17px;padding-right:17px}}
@media(max-width:480px){.library-grid{grid-template-columns:1fr}.project-preview{height:150px}.library-toolbar{flex-direction:column}.library-import{min-height:38px;justify-content:center}.library-footer{align-items:flex-start;flex-direction:column}.library-footer button{align-self:flex-end}}
@media(prefers-reduced-motion:reduce){.project-card,.library-import{transition:none}.library-spinner{animation:none}}
</style>
