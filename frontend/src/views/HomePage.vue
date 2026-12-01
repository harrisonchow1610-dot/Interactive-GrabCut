<script setup lang="ts">
import { Play, FolderOpen, Plus } from '@lucide/vue'
import HalftoneReveal from '../components/home/HalftoneReveal.vue'
import dog from '../assets/home/golden-retriever.webp'
defineProps<{busy:boolean; error:string}>()
const emit=defineEmits<{(e:'start'):void;(e:'new'):void;(e:'open'):void}>()
</script>
<template>
  <main class="cover">
    <HalftoneReveal class="cover-art" :src="dog" :cell-size="6" :reveal-radius="215" :linger="1.2" />
    <div class="cover-light" aria-hidden="true" />
    <section class="cover-copy" aria-labelledby="cover-title">
      <div class="paper-pin left" aria-hidden="true"/><div class="paper-pin right" aria-hidden="true"/>
      <h1 id="cover-title">Interactive<br>GrabCut Studio</h1>
      <p class="subtitle">交互式图像分割工作台</p>
      <div class="rule" aria-hidden="true" />
      <p class="intro" lang="en">Human-in-the-loop image segmentation for precise foreground extraction. Upload an image, sketch guidance, refine the mask, and export clean results.</p>
      <div class="cover-actions">
        <button class="primary" type="button" :disabled="busy" @click="emit('start')"><Play :size="19" fill="currentColor"/> 开始体验</button>
        <button type="button" :disabled="busy" @click="emit('new')"><Plus :size="19"/> 新建项目</button>
        <button type="button" :disabled="busy" @click="emit('open')"><FolderOpen :size="19"/> 打开项目</button>
      </div>
      <p class="cover-status" aria-live="polite" :class="{error}">{{ error || (busy?'正在读取项目…':'') }}</p>
    </section>
    <p class="reveal-hint">移动鼠标，显影真实图像 · 点击释放光波</p>
  </main>
</template>
<style scoped>
.cover{position:relative;isolation:isolate;width:100%;height:100dvh;overflow:auto;display:flex;align-items:center;padding:clamp(24px,7vw,120px);background:#865631 url('../assets/textures/desk-wood.webp') center/cover;color:#452514}
.cover-art{position:absolute;inset:0;z-index:-3;min-height:100%;background:radial-gradient(ellipse at 77% 40%,#f7dda8bd,transparent 75%),url('../assets/textures/desk-wood.webp') center/cover;mix-blend-mode:normal}
.cover-light{position:absolute;inset:0;z-index:-2;pointer-events:none;background:radial-gradient(ellipse at 8% 10%,#ffd89460,transparent 42%),radial-gradient(ellipse at 65% 42%,transparent 35%,#2b160d80 100%);box-shadow:inset 0 0 90px #28130960}
.cover-copy{width:min(49vw,730px);min-width:430px;position:relative;padding:clamp(30px,3.7vw,65px) clamp(26px,3.2vw,55px) 22px;background:radial-gradient(ellipse at 15% 0%,#fff0c98a,transparent 70%),linear-gradient(120deg,#f6d9a9ad,#dfb779a0),url('../assets/textures/kraft-paper.webp') center/cover;border:1px solid #d9ad72;border-radius:6px 13px 7px 12px;box-shadow:0 24px 65px #2d170d70,0 4px 0 #bc8954,inset 0 0 50px #8b4c1b2e;transform:rotate(-.7deg);animation:paper-in .8s cubic-bezier(.2,.8,.2,1) both}
.paper-pin{position:absolute;top:13px;width:10px;height:10px;background:radial-gradient(circle at 30% 25%,#fff0c2,#bc9251 48%,#6d4825);border:1px solid #a07136;border-radius:50%;box-shadow:1px 2px 4px #50301970}.paper-pin.left{left:15px}.paper-pin.right{right:15px}
h1{font-family:Georgia,'Times New Roman',serif;font-size:clamp(43px,4.6vw,82px);font-style:italic;line-height:1.01;letter-spacing:-.045em;margin:0;color:#4d2814;text-shadow:0 1px 0 #fff1cc}
.subtitle{font-size:clamp(18px,1.6vw,27px);font-weight:600;letter-spacing:.09em;margin:18px 0 0;color:#5b341c}.rule{height:1px;background:linear-gradient(90deg,#956037, #95603750 75%,transparent);margin:24px 0}.intro{font:italic clamp(17px,1.55vw,25px)/1.48 Georgia,'Times New Roman',serif;color:#59341c;margin:0;max-width:32em}
.cover-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:clamp(24px,3vw,42px)}.cover-actions button{position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;gap:7px;min-height:49px;padding:10px clamp(12px,1.1vw,20px);border:1px solid #ad7c42;border-radius:8px;background:linear-gradient(145deg,#ffe8bd,#dfb87d);color:#4e2e16;box-shadow:0 3px 0 #9b6839,0 6px 10px #53301638,inset 0 1px 2px #fff8db;font-size:clamp(13px,1vw,17px);font-weight:650;transition:transform .2s,box-shadow .2s;white-space:nowrap}.cover-actions button.primary{background:linear-gradient(135deg,#78854c,#4c592c);border-color:#677039;color:#fff5da;box-shadow:0 3px 0 #354321,0 6px 10px #40290e55,inset 0 1px 2px #c3c58180}.cover-actions button::after{content:'';position:absolute;inset:-20% -50%;background:linear-gradient(110deg,transparent 35%,#fff8d45e 49%,transparent 63%);transform:translateX(-90%);transition:transform .75s cubic-bezier(.2,.8,.2,1);pointer-events:none}.cover-actions button:hover:not(:disabled){transform:translateY(-3px);box-shadow:0 6px 14px #50301950}.cover-actions button:hover:not(:disabled)::after{transform:translateX(90%)}.cover-actions button:active:not(:disabled){transform:translateY(2px)}.cover-actions button:focus-visible{outline:3px solid #fff7de;outline-offset:3px}.cover-status{min-height:1.5em;margin:14px 0 0;font-size:12px;color:#795131}.cover-status.error{color:#963d2d}
.reveal-hint{position:absolute;right:clamp(20px,5vw,80px);bottom:clamp(16px,4vh,40px);margin:0;color:#fff1d5;text-shadow:0 1px 4px #2f180d;font-size:12px;letter-spacing:.08em;pointer-events:none}
@keyframes paper-in{from{opacity:0;transform:translateX(-24px) rotate(-1.4deg)}to{opacity:1;transform:rotate(-.7deg)}}
@media(max-width:860px){.cover{align-items:flex-end;padding:24px;min-height:100dvh}.cover-copy{width:min(100%,610px);min-width:0;margin-top:35vh;padding:25px 24px 12px;transform:none}.cover-art{min-height:100%;}.reveal-hint{top:18px;bottom:auto;right:20px}h1{font-size:clamp(36px,7.5vw,60px)}.rule{margin:15px 0}.intro{font-size:17px}.cover-actions{gap:8px;margin-top:20px}.cover-actions button{min-height:44px;padding:9px 12px}}
@media(max-height:640px) and (min-width:861px){.cover{padding:24px 6vw}.cover-copy{padding:24px 30px 12px}h1{font-size:clamp(34px,4vw,61px)}.rule{margin:12px 0}.cover-actions{margin-top:15px}}
@media(prefers-reduced-motion:reduce){.cover-copy{animation:none}.cover-actions button,.cover-actions button::after{transition:none}}
</style>
