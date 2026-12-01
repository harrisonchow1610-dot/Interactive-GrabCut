<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
type Kind = 'original' | 'mask' | 'result'
const props = defineProps<{kind: Kind; original: string; mask: string; result: string}>()
const emit = defineEmits<{(e:'update:kind', value: Kind):void; (e:'close'):void}>()
const dialog = ref<HTMLDialogElement|null>(null)
const zoom = ref(1)
const compare = ref(false)
const split = ref(50)
const size = ref({width:0,height:0})
const viewport = ref<HTMLElement|null>(null)
const source = computed(()=>props[props.kind])
const tabs: {id:Kind; label:string}[] = [{id:'original',label:'原图'},{id:'mask',label:'蒙版'},{id:'result',label:'分割结果'}]
const dimensions = computed(()=>({width:`${size.value.width*zoom.value}px`,height:`${size.value.height*zoom.value}px`}))
function fit(event: Event) { const img=event.target as HTMLImageElement; const vp=viewport.value; if(!vp || !img.naturalWidth)return; const k=Math.min((vp.clientWidth-24)/img.naturalWidth,(vp.clientHeight-24)/img.naturalHeight,1); size.value={width:Math.max(1,img.naturalWidth*k),height:Math.max(1,img.naturalHeight*k)} }
function close(){dialog.value?.close();emit('close')}
function setZoom(n:number){zoom.value=Math.min(5,Math.max(1,n))}
watch(()=>props.kind,()=>{zoom.value=1;compare.value=false;split.value=50})
onMounted(()=>dialog.value?.showModal())
</script>
<template>
    <dialog ref="dialog" class="detail-dialog" aria-label="沉浸式图像预览" @cancel.prevent="close">
        <header class="detail-header"><strong>图像细节预览</strong><div class="detail-tabs"><button v-for="t in tabs" :key="t.id" type="button" :disabled="!props[t.id]" :aria-pressed="kind===t.id" @click="emit('update:kind',t.id)">{{t.label}}</button></div><button autofocus type="button" aria-label="关闭预览" @click="close">关闭 ×</button></header>
        <div ref="viewport" class="detail-viewport" tabindex="0" aria-label="预览区域，可滚动查看放大图像">
            <div class="detail-center"><div class="detail-image" :class="{'checker':kind==='result'}" :style="size.width ? dimensions : undefined">
                <img :key="source" :src="source" alt="当前预览图像" @load="fit" />
                <img v-if="compare && result && kind==='result'" :src="original" alt="原图对比" class="compare-image" :style="{clipPath:`inset(0 ${100-split}% 0 0)`}" />
            </div></div>
        </div>
        <footer class="detail-footer"><button type="button" :disabled="zoom<=1" @click="setZoom(zoom/1.25)">−</button><button type="button" @click="setZoom(1)">{{Math.round(zoom*100)}}% · 适应窗口</button><button type="button" :disabled="zoom>=5" @click="setZoom(zoom*1.25)">+</button><label v-if="kind==='result' && original"><input v-model="compare" type="checkbox"/> 原图对比</label><input v-if="compare" v-model.number="split" type="range" min="0" max="100" aria-label="原图对比位置" /></footer>
    </dialog>
</template>
<style scoped>
.detail-dialog{width:min(94vw,1400px);height:90vh;max-width:94vw;max-height:90vh;border:1px solid #c39b50;border-radius:12px;padding:0;background:#fff6e7;color:#503019;overflow:hidden;box-shadow:0 20px 80px #21150e99}.detail-dialog[open]{display:flex;flex-direction:column}.detail-dialog::backdrop{background:#21150ed9}.detail-header,.detail-footer{display:flex;align-items:center;gap:10px;padding:12px 16px;flex-wrap:wrap}.detail-header strong{margin-right:auto}.detail-tabs{display:flex;gap:4px}.detail-dialog button{border:1px solid #c9ab7c;border-radius:5px;background:#f5e6cf;color:#503019;padding:6px 10px;cursor:pointer}.detail-dialog button[aria-pressed=true]{background:#704323;color:#fff6e7}.detail-dialog button:hover:not(:disabled){box-shadow:inset 0 0 0 1px #c39b50}.detail-viewport{flex:1;min-height:0;overflow:auto;background:#30251d;overscroll-behavior:contain}.detail-center{display:grid;place-items:center;min-width:100%;min-height:100%;width:max-content;height:max-content;padding:12px;box-sizing:border-box}.detail-image{position:relative;flex:none}.detail-image img{width:100%;height:100%;display:block;object-fit:contain}.detail-image.checker{background:repeating-conic-gradient(#e1d7c8 0% 25%,#faf4e9 0% 50%) 0 0/16px 16px}.compare-image{position:absolute;inset:0}.detail-footer{justify-content:center}.detail-footer input[type=range]{accent-color:#896b51;max-width:130px}
</style>
