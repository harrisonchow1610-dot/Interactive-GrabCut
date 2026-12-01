<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { defaultPostprocessOptions, optimizeMask, releaseOptimized, type OptimizedMask, type PostprocessOptions } from '../../api/postprocess'
const props = defineProps<{modelValue:PostprocessOptions; available:boolean; busy:boolean; processing:boolean; optimized:OptimizedMask|null; applied:PostprocessOptions|null; originalUrl:string; rawMaskUrl:string; rawResultUrl:string}>()
const emit = defineEmits<{ 'update:modelValue':[value:PostprocessOptions]; apply:[]; restore:[] }>()
const dialog=ref<HTMLDialogElement|null>(null), opened=ref(false), draft=ref(defaultPostprocessOptions()), preview=ref<OptimizedMask|null>(null)
const running=ref(false), pending=ref(false), error=ref(''), position=ref(50), mode=ref<'mask'|'result'>('result')
let timer:ReturnType<typeof setTimeout>|undefined, revision=0, ready=-1
const fields: {key:keyof PostprocessOptions; label:string; min:number; max:number; step:number; unit:string; hint:string}[] = [
 {key:'min_area',label:'去除孤立前景',min:0,max:10000,step:50,unit:'px²',hint:'删除小块误保留区域；先试 100'},
 {key:'max_hole',label:'填补内部孔洞',min:0,max:10000,step:50,unit:'px²',hint:'填补目标内部小黑洞；先试 100'},
 {key:'smooth',label:'边缘平滑',min:0,max:12,step:1,unit:'px',hint:'减少毛刺；先试 1–3'},
 {key:'shift',label:'收缩 / 扩张',min:-20,max:20,step:1,unit:'px',hint:'负值缩小前景，正值扩大前景'},
 {key:'feather',label:'边缘羽化',min:0,max:20,step:1,unit:'px',hint:'仅影响透明结果；先试 1–3'}]
const presets=[{name:'原始',value:defaultPostprocessOptions()},{name:'轻度优化',value:{min_area:100,max_hole:100,smooth:1,shift:0,feather:1}},{name:'强力去噪',value:{min_area:1000,max_hole:500,smooth:3,shift:0,feather:2}},{name:'精细抠图',value:{min_area:50,max_hole:50,smooth:1,shift:-1,feather:2}}]
const raw=computed(()=>mode.value==='mask'?props.rawMaskUrl:props.rawResultUrl)
const after=computed(()=>mode.value==='mask'?preview.value?.maskUrl||raw.value:preview.value?.resultUrl||raw.value)
const canApply=computed(()=>opened.value&&!pending.value&&!running.value&&!error.value&&!props.busy)
function schedule(){revision++; pending.value=true; error.value=''; clearTimeout(timer); timer=setTimeout(()=>{void run()},300)}
async function run(){
 if(!opened.value||running.value)return
 const id=revision, options={...draft.value}; running.value=true
 try {
  const value=Object.values(options).every(v=>v===0)?null:await optimizeMask(props.originalUrl,props.rawMaskUrl,options)
  if(!opened.value||id!==revision){releaseOptimized(value);return}
  releaseOptimized(preview.value);preview.value=value;ready=id;pending.value=false
 }catch(e){if(opened.value&&id===revision){error.value=e instanceof Error?e.message:'预览失败，请重试';pending.value=false;ready=id}}
 finally{running.value=false;if(opened.value&&ready!==revision){clearTimeout(timer);timer=setTimeout(()=>{void run()},300)}}
}
function open(){draft.value={...(props.applied||defaultPostprocessOptions())};opened.value=true;position.value=50;dialog.value?.showModal();schedule()}
function cleanup(){opened.value=false;revision++;clearTimeout(timer);pending.value=false;releaseOptimized(preview.value);preview.value=null;error.value=''}
function close(){dialog.value?.close();cleanup()}
function apply(){if(!canApply.value)return;emit('update:modelValue',{...draft.value});emit('apply');close()}
function change(key:keyof PostprocessOptions,e:Event){draft.value={...draft.value,[key]:Number((e.target as HTMLInputElement).value)}}
function presetActive(preset: typeof presets[number]){return fields.every(({key})=>draft.value[key]===preset.value[key])}
watch(draft,()=>{if(opened.value)schedule()},{flush:'sync'})
watch(()=>props.rawMaskUrl,()=>{if(opened.value)close()})
onBeforeUnmount(cleanup)
</script>
<template>
<section class="mask-card"><header><strong>蒙版优化</strong><small>MASK LAB</small></header><p>{{available?'调整参数并实时对比效果':'请先执行 GrabCut 分割'}}</p><button class="primary" :disabled="!available||busy" @click="open">打开蒙版优化实验室</button><button :disabled="!optimized||busy" @click="emit('restore')">恢复原始结果</button><p aria-live="polite">{{processing?'正在应用优化…':optimized?'当前使用优化结果':'当前使用原始结果'}}</p></section>
<dialog ref="dialog" class="lab" aria-labelledby="lab-title" @close="cleanup" @cancel="cleanup" @keydown.stop>
 <header><div><h2 id="lab-title">蒙版优化实验室</h2><small>每次从原始 GrabCut 蒙版计算 · 预览不会改变导出结果</small></div><button class="lab-close" autofocus @click="close">关闭</button></header>
 <div class="lab-body"><div class="visual">
 <div class="switch"><button :aria-pressed="mode==='mask'" @click="mode='mask'">二值蒙版</button><button :aria-pressed="mode==='result'" @click="mode='result'">透明结果</button></div>
 <div class="compare" :class="{binary:mode==='mask'}"><img :src="after" alt="优化预览"/><div class="raw-layer" :style="{clipPath:`inset(0 ${100-position}% 0 0)`}"><img :src="raw" alt="原始分割"/></div><div class="line" :style="{left:position+'%'}"></div></div>
 <input v-model.number="position" type="range" min="0" max="100" aria-label="原始与优化结果对比位置"/><div class="ends"><span>原始分割</span><span>优化预览</span></div>
 <p role="status" class="status">{{error|| (pending||running?'正在计算预览，保留上次结果':'预览已更新')}}</p><button v-if="error" @click="schedule">重试预览</button>
 <p v-if="preview">前景 {{(preview.raw_foreground_ratio*100).toFixed(2)}}% → {{(preview.foreground_ratio*100).toFixed(2)}}% · 变化 {{(preview.changed_ratio*100).toFixed(2)}}% · {{preview.processing_time_ms.toFixed(1)}} ms</p>
 </div><div class="controls"><div class="presets"><button v-for="p in presets" :key="p.name" class="preset-button" :class="{active:presetActive(p)}" :aria-pressed="presetActive(p)" @click="draft={...p.value}">{{p.name}}</button></div>
 <div v-for="f in fields" :key="f.key" class="field"><label :for="'lab-'+f.key">{{f.label}} <output>{{draft[f.key]}} {{f.unit}}</output></label><input :id="'lab-'+f.key" type="range" :min="f.min" :max="f.max" :step="f.step" :value="draft[f.key]" @input="change(f.key,$event)"/><small>{{f.hint}}</small></div>
 </div></div><footer><button @click="close">取消</button><button class="primary" :disabled="!canApply" @click="apply">应用到工作台</button></footer>
</dialog>
</template>
<style scoped>
.mask-card,.lab{background:var(--panel,#f8ead6);color:var(--text-primary,#503019);border:1px solid #c5a47d;border-radius:12px;padding:14px}
.mask-card header,.lab header,.ends,.field label,footer{display:flex;justify-content:space-between;align-items:center;gap:12px}
.mask-card p,.lab p,.lab small{font-size:12px;line-height:1.55;color:#68472d}
.mask-card button{width:100%;margin-top:6px}
button{border:1px solid #b58b5c;border-radius:8px;background:linear-gradient(180deg,#fff8ec,#f0dfc5);color:#4a2b17;padding:9px 12px;font-weight:650;cursor:pointer;box-shadow:inset 0 1px 0 #fff9ed;transition:background .18s,border-color .18s,transform .18s,box-shadow .18s}
button:hover:not(:disabled){background:linear-gradient(180deg,#fff2d9,#e9d0ac);border-color:#94683d;box-shadow:0 3px 9px #58371920,inset 0 1px 0 #fff9ed;transform:translateY(-1px)}
button:active:not(:disabled){transform:translateY(0)}
button:disabled{opacity:.48;cursor:not-allowed}
button:focus-visible,input:focus-visible{outline:3px solid #718d4d;outline-offset:3px}
.primary,button[aria-pressed=true]{background:linear-gradient(145deg,#789652,#4d7135);color:#fffbed;border-color:#3e5f2d;text-shadow:0 1px 1px #2d4724;box-shadow:inset 0 1px 0 #ffffff55,0 2px 4px #40512c30}
.primary:hover:not(:disabled),button[aria-pressed=true]:hover:not(:disabled){background:linear-gradient(145deg,#819e59,#557b3a)}
.lab{width:min(1100px,94vw);max-height:90vh;overflow:auto;margin:auto;padding:20px 22px 18px;box-shadow:0 22px 75px #28190e80;background:linear-gradient(145deg,#fff3df 0%,#f5e5ce 54%,#ead5b7 100%);color:#4b2d19}
.lab::backdrop{background:#21160fc4;backdrop-filter:blur(9px)}
.lab>header{position:sticky;top:-20px;z-index:5;margin:-20px -22px 0;padding:17px 22px 15px;background:linear-gradient(120deg,#fff2dcf5,#ead3b2f7);border-bottom:1px solid #c6a47b;box-shadow:0 4px 14px #68452212}
.lab h2{margin:0 0 5px;font-size:23px;line-height:1.25;font-weight:800;letter-spacing:.025em;color:#432512;text-shadow:0 1px 0 #fff4df}
.lab>header small{display:block;color:#795637;font-size:12px;font-weight:550}
.lab .lab-close{flex:0 0 auto;min-width:66px;padding:9px 15px;border:1px solid #9c7044;background:linear-gradient(180deg,#fff9ef,#e9d2af);color:#482915;font-size:14px;font-weight:750;text-shadow:none;box-shadow:0 2px 5px #4a2d191c,inset 0 1px #fff}
.lab .lab-close:hover{background:linear-gradient(180deg,#fff0d5,#e3c39a)}
.lab-body{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(250px,1fr);gap:22px;margin:18px 0 16px}
.switch,.presets{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:11px}
.switch button{min-height:42px;font-size:14px;font-weight:700}
.presets{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;padding:0 0 12px;border-bottom:1px solid #d5bb98}
.presets .preset-button{min-height:43px;padding:9px 10px;color:#4b2b16;font-size:14px;font-weight:750;letter-spacing:.015em;border:1px solid #b88c5a;background:linear-gradient(180deg,#fff8ec,#edd9bb);text-shadow:0 1px #fff8e9}
.presets .preset-button:hover{color:#38200f;border-color:#94683d;background:linear-gradient(180deg,#fff0d5,#e7cba2)}
.presets .preset-button.active{color:#fffbed;border-color:#3e5f2d;background:linear-gradient(145deg,#789652,#4d7135);text-shadow:0 1px 1px #2d4724;box-shadow:inset 0 1px #ffffff55,0 2px 5px #40512c35}
.compare{position:relative;height:clamp(180px,40vh,460px);overflow:hidden;border:1px solid #c6ad8b;border-radius:8px;background:conic-gradient(#ddd 25%,#fff 0 50%,#ddd 0 75%,#fff 0) 0 0/20px 20px;box-shadow:inset 0 1px 5px #51371920}
.compare.binary{background:#111}
.raw-layer{position:absolute;inset:0;background:conic-gradient(#ddd 25%,#fff 0 50%,#ddd 0 75%,#fff 0) 0 0/20px 20px}
.binary .raw-layer{background:#111}
.compare img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
.line{position:absolute;top:0;bottom:0;width:2px;background:#e8cb87;box-shadow:0 0 4px #38200f;pointer-events:none}
.lab input{width:100%;accent-color:#6f8c49}
.lab input[type=range]{height:7px;cursor:pointer}
.ends{margin-top:6px;color:#5d3d25;font-weight:650}
.field{margin:13px 0;padding-bottom:11px;border-bottom:1px solid #ddc8a9}
.field:last-child{border-bottom:0}
.field label{font-size:14px;font-weight:750;color:#4b2c18}
.field output{min-width:74px;padding:5px 9px;border:1px solid #c6a178;border-radius:8px;background:#fff8ec;color:#5a3920;text-align:center;font-size:13px;font-weight:800;font-variant-numeric:tabular-nums}
.field small{display:block;margin-top:6px;color:#785a3c;font-size:11px}
.status{min-height:2.8em;padding:8px 10px;border-left:3px solid #9a7548;background:#f7ead6;color:#62452b!important}
.lab footer{justify-content:flex-end;border-top:1px solid #cdb18a;padding-top:13px}
.lab footer button{min-width:78px;font-size:14px}
@media(max-width:700px){.lab-body{grid-template-columns:1fr}.lab{padding:12px}.lab>header{top:-12px;margin:-12px -12px 0;padding:13px 12px}.lab h2{font-size:19px}.presets .preset-button{font-size:13px}}
</style>
