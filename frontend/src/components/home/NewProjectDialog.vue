<script setup lang="ts">
import { ref, nextTick, useId } from 'vue'
const props=withDefaults(defineProps<{replaceExisting?:boolean}>(),{replaceExisting:false})
const emit=defineEmits<{(e:'create',name:string):void}>()
const dialog=ref<HTMLDialogElement|null>(null), field=ref<HTMLInputElement|null>(null)
const name=ref(''), error=ref('')
const inputId=useId(), helpId=useId()
function open(){name.value='未命名项目';error.value='';dialog.value?.showModal();void nextTick(()=>{field.value?.focus();field.value?.select()})}
function close(){dialog.value?.close()}
function create(){const value=name.value.trim();if(!value||value.length>60||/[\\/:*?"<>|\u0000-\u001f]/.test(value)||/[. ]$/.test(value)){error.value='请输入 1–60 个字符的项目名称，避免文件名中的特殊字符。';field.value?.focus();return}close();emit('create',value)}
defineExpose({open})
</script>
<template>
  <dialog ref="dialog" class="new-project-dialog" aria-label="新建项目" @cancel="error=''">
    <form novalidate @submit.prevent="create">
      <div class="new-project-heading"><span class="project-stamp" aria-hidden="true">＋</span><div><h2>新建项目</h2><p lang="en">Create a new project</p></div></div>
      <label :for="inputId" class="new-project-label">项目名称</label>
      <input :id="inputId" ref="field" v-model="name" maxlength="60" autocomplete="off" placeholder="例如：金毛犬图像分割" :aria-invalid="!!error" :aria-describedby="helpId" @input="error=''" />
      <p :id="helpId" class="new-project-help" :class="{invalid:!!error}" aria-live="polite">{{error||'创建后进入空白工作台，上传图片即可开始分割。'}}</p>
      <p v-if="props.replaceExisting" class="new-project-warning">当前照片及未保存的编辑将被清除，请先保存需要保留的项目。</p>
      <div class="new-project-actions"><button type="button" @click="close">取消</button><button type="submit" class="create-project">创建项目</button></div>
    </form>
  </dialog>
</template>
<style scoped>
.new-project-dialog{width:min(460px,calc(100vw - 32px));max-height:calc(100dvh - 32px);overflow:auto;padding:32px;color:#57351f;border:1px solid #bf945d;border-radius:15px;background:radial-gradient(ellipse at 0 0,#fff1d3,transparent 75%),linear-gradient(135deg,#f5dfba,#e5c599);box-shadow:0 30px 90px #24120899,inset 0 1px 0 #fff7e3;animation:project-dialog-in .32s cubic-bezier(.16,1,.3,1) both}.new-project-dialog::backdrop{background:#26160db0;backdrop-filter:blur(8px)}
.new-project-heading{display:flex;gap:14px;align-items:center;margin-bottom:26px}.project-stamp{display:grid;place-items:center;width:48px;height:48px;border:1px solid #a47a42;border-radius:9px;background:linear-gradient(145deg,#fce4ad,#ba8b4f);box-shadow:inset 0 1px 2px #fff4d5;font-size:29px}.new-project-heading h2{margin:0;font-size:25px;letter-spacing:.04em}.new-project-heading p{margin:4px 0 0;font:italic 15px Georgia,serif;color:#8c6241}.new-project-label{display:block;margin-bottom:8px;font-weight:650;font-size:14px}.new-project-dialog input{width:100%;height:48px;padding:10px 13px;background:#fff7e6;border:1px solid #bb956c;border-radius:7px;color:#57351f;box-shadow:inset 0 2px 5px #9b6d3510;outline:none}.new-project-dialog input:focus{border-color:#687d42;box-shadow:0 0 0 3px #73834e30}.new-project-help{font-size:12px;line-height:1.6;min-height:38px;margin:8px 0 4px;color:#755233}.new-project-help.invalid{color:#a43f2c}.new-project-warning{font-size:13px;line-height:1.6;background:#b9742420;border-left:3px solid #b68143;padding:9px 12px;margin:0 0 15px}.new-project-actions{display:flex;justify-content:flex-end;gap:10px;border-top:1px solid #bb956b80;padding-top:18px}.new-project-actions button{min-height:43px;padding:10px 18px;border-radius:7px;border:1px solid #b28d59;background:#f8e5c8;color:#58391e;transition:transform .18s,box-shadow .18s}.new-project-actions button:hover{transform:translateY(-2px);box-shadow:0 4px 10px #5c3b2440}.new-project-actions button.create-project{background:linear-gradient(135deg,#75854c,#4e622e);color:#fff9e9;border-color:#60743b;font-weight:650}.new-project-actions button:focus-visible{outline:3px solid #98713b;outline-offset:3px}@keyframes project-dialog-in{from{opacity:0;transform:translateY(12px) scale(.95)}to{opacity:1;transform:none}}@media(prefers-reduced-motion:reduce){.new-project-dialog{animation:none}.new-project-actions button{transition:none}}
</style>
