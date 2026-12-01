<script setup lang="ts">
import { ref, shallowRef, nextTick } from 'vue'
import HomePage from './views/HomePage.vue'
import Workbench from './views/Workbench.vue'
import NewProjectDialog from './components/home/NewProjectDialog.vue'
import ProjectLibraryDialog from './components/home/ProjectLibraryDialog.vue'
import { readProject, type ProjectData } from './composables/projectFile'
import { createBlankProjectData, createEmptyLocalProject, loadLocalProject, saveLocalProject } from './composables/projectLibrary'

const screen = ref<'home' | 'workbench'>('home')
const initialProject = shallowRef<ProjectData | null>(null)
const projectName = ref('')
const projectPicker = ref<HTMLInputElement | null>(null)
const createDialog = ref<InstanceType<typeof NewProjectDialog> | null>(null)
const libraryDialog = ref<InstanceType<typeof ProjectLibraryDialog> | null>(null)
const workbench = ref<InstanceType<typeof Workbench> | null>(null)
const busy = ref(false)
const transitioning = ref(false)
const error = ref('')

function go(target: 'home' | 'workbench') {
  if (screen.value === target || transitioning.value) return
  transitioning.value = true
  screen.value = target
}

async function enter(name = '') {
  if (busy.value || transitioning.value) return
  initialProject.value = null
  projectName.value = name
  error.value = ''
  if (name.trim()) {
    busy.value = true
    try {
      initialProject.value = await createEmptyLocalProject(name)
    } catch (cause) {
      // Keep project creation usable even when browser storage is unavailable.
      initialProject.value = createBlankProjectData(name)
      error.value = cause instanceof Error ? `项目已创建，但无法加入本地项目册：${cause.message}` : '本地项目册暂不可用。'
    } finally {
      busy.value = false
    }
  }
  go('workbench')
}

function home() {
  if (transitioning.value) return
  go('home')
  initialProject.value = null
  projectName.value = ''
  error.value = ''
}

async function openSelectedProject(data: ProjectData) {
  libraryDialog.value?.close()
  error.value = ''
  if (screen.value === 'workbench') {
    const accepted = workbench.value?.requestOpenProject(data)
    if (accepted === false) libraryDialog.value?.open()
    return
  }
  initialProject.value = data
  projectName.value = data.name || ''
  go('workbench')
}

async function openLocalProject(id: string) {
  if (busy.value || transitioning.value) return
  busy.value = true
  error.value = ''
  try {
    const data = await loadLocalProject(id)
    await openSelectedProject(data)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '无法打开本地项目。'
  } finally {
    busy.value = false
  }
}

async function openProject(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || busy.value || transitioning.value) return
  busy.value = true
  error.value = ''
  try {
    const data = await readProject(file)
    try {
      data.libraryId = await saveLocalProject(data)
    } catch {
      // The .grabcut file can still be opened even if IndexedDB is unavailable.
    }
    await openSelectedProject(data)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '无法打开项目。'
  } finally {
    busy.value = false
  }
}

function syncRenamedProject(id: string, name: string) {
  if (initialProject.value?.libraryId === id) {
    initialProject.value = { ...initialProject.value, name }
    projectName.value = name
  }
  workbench.value?.noteProjectRenamed(id, name)
}

function syncDeletedProject(id: string) {
  if (initialProject.value?.libraryId === id) {
    initialProject.value = { ...initialProject.value, libraryId: undefined }
  }
  workbench.value?.noteProjectDeleted(id)
}

async function settled() {
  transitioning.value = false
  await nextTick()
  if (screen.value === 'workbench') workbench.value?.refreshBoard()
}
</script>

<template>
  <div class="studio-scene" :class="{ 'scene-to-workbench': screen === 'workbench', 'scene-moving': transitioning }">
    <input ref="projectPicker" type="file" accept=".grabcut,application/json" hidden @change="openProject" />
    <Transition name="cover-depth">
      <div v-if="screen === 'home'" class="scene-layer scene-cover" :inert="transitioning">
        <HomePage
          :busy="busy || transitioning"
          :error="error"
          @start="enter()"
          @new="createDialog?.open()"
          @open="libraryDialog?.open()"
        />
      </div>
    </Transition>
    <Transition name="workbench-depth" @after-enter="settled" @after-leave="settled">
      <div v-if="screen === 'workbench'" class="scene-layer scene-workbench" :inert="transitioning">
        <Workbench
          ref="workbench"
          :initial-project="initialProject"
          :initial-project-name="projectName"
          @home="home"
          @open-library="libraryDialog?.open()"
        />
      </div>
    </Transition>
    <div v-if="error && screen === 'workbench'" class="project-open-banner" role="alert">
      <span>{{ error }}</span>
      <button type="button" aria-label="关闭项目错误" @click="error = ''">×</button>
    </div>
    <NewProjectDialog ref="createDialog" @create="enter($event)" />
    <ProjectLibraryDialog
      ref="libraryDialog"
      @select="openLocalProject"
      @import="projectPicker?.click()"
      @renamed="syncRenamedProject"
      @deleted="syncDeletedProject"
    />
  </div>
</template>

<style>
.studio-scene{position:relative;isolation:isolate;width:100%;height:100dvh;overflow:hidden;background:linear-gradient(180deg,#e7d5b6 0%,#aab39a 55%,#607765 100%);perspective:1600px;perspective-origin:50% 48%}
.scene-layer{position:absolute;inset:0;min-width:0;min-height:0;transform-origin:50% 48%;backface-visibility:hidden}
.scene-cover{z-index:1}.scene-workbench{z-index:2}.scene-moving .scene-layer{pointer-events:none}
/* Both directions share one lens/depth curve; the entering page expands as the outgoing page is absorbed. */
.cover-depth-leave-active,.workbench-depth-leave-active,.cover-depth-enter-active,.workbench-depth-enter-active{transition:transform 1.68s cubic-bezier(.2,.76,.16,1),opacity 1.48s cubic-bezier(.2,.76,.16,1),filter 1.58s cubic-bezier(.2,.76,.16,1),clip-path 1.68s cubic-bezier(.2,.76,.16,1);will-change:transform,opacity,filter,clip-path}
.cover-depth-leave-to,.workbench-depth-leave-to,.cover-depth-enter-from,.workbench-depth-enter-from{transform:scale(.78) rotate(-.18deg);opacity:0;filter:blur(15px) brightness(.72) saturate(.82);clip-path:ellipse(22% 28% at 50% 48%)}
.cover-depth-leave-from,.workbench-depth-leave-from,.cover-depth-enter-to,.workbench-depth-enter-to{transform:scale(1) rotate(0);opacity:1;filter:blur(0) brightness(1) saturate(1);clip-path:ellipse(150% 150% at 50% 48%)}
.scene-moving::after{content:'';position:absolute;z-index:4;inset:-10%;pointer-events:none;opacity:0;background:radial-gradient(ellipse at 50% 48%,#fff0c866 0%,#d5ad7938 12%,#79563a14 27%,transparent 48%),radial-gradient(ellipse at 50% 50%,transparent 38%,#29190c32 100%);animation:depth-lens 1.68s cubic-bezier(.2,.76,.16,1) both}
@keyframes depth-lens{0%{opacity:0;transform:scale(1.16);filter:blur(0)}34%{opacity:.92;transform:scale(.98);filter:blur(4px)}72%{opacity:.42;transform:scale(.86);filter:blur(10px)}100%{opacity:0;transform:scale(.72);filter:blur(16px)}}
@media(prefers-reduced-motion:reduce){.cover-depth-enter-active,.cover-depth-leave-active,.workbench-depth-enter-active,.workbench-depth-leave-active{transition:none!important}.cover-depth-enter-from,.cover-depth-leave-to,.workbench-depth-enter-from,.workbench-depth-leave-to{transform:none;filter:none;opacity:1;clip-path:none}.scene-moving::after{display:none}}
.project-open-banner{position:fixed;z-index:500;left:50%;bottom:65px;display:flex;align-items:center;gap:14px;max-width:min(620px,calc(100vw - 28px));padding:12px 16px;transform:translateX(-50%);border:1px solid #b96f52;border-radius:9px;background:#fae4d3;color:#7a3627;box-shadow:0 10px 30px #2919104d;font-size:13px}.project-open-banner button{border:0;background:transparent;color:inherit;font-size:22px;cursor:pointer}
</style>
