<script setup lang="ts">
// Native Vue/Canvas adaptation of the HalftoneReveal interaction concept.
// The image, printed dots and time-decaying reveal mask are separate layers.
import { onMounted, onBeforeUnmount, ref } from 'vue'
const props = withDefaults(defineProps<{src:string; cellSize?:number; revealRadius?:number; linger?:number; inkColor?:string}>(), {
  cellSize: 6, revealRadius: 190, linger: 1.2, inkColor:'#4a2917'
})
const host = ref<HTMLDivElement|null>(null)
const print = ref<HTMLCanvasElement|null>(null)
const reveal = ref<HTMLCanvasElement|null>(null)
const failed = ref(false)
const ready = ref(false)
let cleanup = () => {}
onMounted(() => {
  const el=host.value, pc=print.value, rc=reveal.value
  if(!el||!pc||!rc) return
  const p=pc.getContext('2d'), r=rc.getContext('2d')
  const photo=document.createElement('canvas'), mask=document.createElement('canvas')
  const sample=document.createElement('canvas')
  const ph=photo.getContext('2d'), m=mask.getContext('2d'), s=sample.getContext('2d',{willReadFrequently:true})
  if(!p||!r||!ph||!m||!s){failed.value=true;return}
  const image=new Image()
  let width=1,height=1,dpr=1,raf=0,last=0,alive=true,loaded=false,visible=true
  let pointer:{x:number;y:number}|null=null, previous:{x:number;y:number}|null=null
  let trailUntil=0, introAt=0
  const bursts:{x:number;y:number;start:number}[]=[]
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const maskScale=.5
  const schedule=()=>{if(alive&&visible&&loaded&&!document.hidden&&!raf)raf=requestAnimationFrame(frame)}
  function resize(){
    if(!loaded||!alive) return
    width=Math.max(1,el!.clientWidth);height=Math.max(1,el!.clientHeight)
    dpr=Math.min(window.devicePixelRatio||1,1.5)
    pc!.width=rc!.width=photo.width=Math.round(width*dpr)
    pc!.height=rc!.height=photo.height=Math.round(height*dpr)
    mask.width=Math.max(1,Math.round(width*maskScale));mask.height=Math.max(1,Math.round(height*maskScale))
    sample.width=Math.max(1,Math.round(width));sample.height=Math.max(1,Math.round(height))
    const scale=Math.max(width/image.naturalWidth,height/image.naturalHeight)
    const iw=image.naturalWidth*scale,ih=image.naturalHeight*scale
    // Right-anchored crop retains the golden retriever at narrow widths.
    const left=(width-iw)*.92,top=(height-ih)*.5
    ph!.setTransform(dpr,0,0,dpr,0,0);ph!.drawImage(image,left,top,iw,ih)
    s!.drawImage(image,left,top,iw,ih)
    const pixels=s!.getImageData(0,0,sample.width,sample.height).data
    p!.setTransform(dpr,0,0,dpr,0,0);p!.clearRect(0,0,width,height)
    const cell=Math.max(4,props.cellSize), diag=Math.hypot(width,height), a=Math.PI/4,c=Math.cos(a),si=Math.sin(a)
    p!.fillStyle=props.inkColor
    // Screen angle 45°, dot area proportional to the sampled luminance.
    p!.beginPath()
    for(let gy=-diag;gy<diag;gy+=cell){for(let gx=-diag;gx<diag;gx+=cell){
      const x=gx*c-gy*si+width/2,y=gx*si+gy*c+height/2
      if(x< -cell||y< -cell||x>=width+cell||y>=height+cell)continue
      const i=(Math.min(sample.height-1,Math.max(0,Math.round(y)))*sample.width+Math.min(sample.width-1,Math.max(0,Math.round(x))))*4
      const lum=(.2126*pixels[i]!+.7152*pixels[i+1]!+.0722*pixels[i+2]!)/255
      const coverage=Math.min(1,Math.max(0,(1-lum)*1.1))
      const radius=Math.sqrt(coverage/Math.PI)*cell*.96
      if(radius>.14){p!.moveTo(x+radius,y);p!.arc(x,y,radius,0,Math.PI*2)}
    }}
    p!.fill();p!.globalAlpha=1
    r!.clearRect(0,0,rc!.width,rc!.height)
    previous=null;trailUntil=0;introAt=performance.now();schedule()
  }
  function brush(x:number,y:number,radius:number,strength=1){
    const xx=x*maskScale,yy=y*maskScale,rr=Math.max(1,radius*maskScale)
    const g=m!.createRadialGradient(xx,yy,rr*.30,xx,yy,rr)
    g.addColorStop(0,`rgba(255,255,255,${strength})`);g.addColorStop(.58,`rgba(255,255,255,${strength*.85})`);g.addColorStop(1,'rgba(255,255,255,0)')
    m!.fillStyle=g;m!.fillRect(xx-rr,yy-rr,rr*2,rr*2)
  }
  function frame(now:number){
    raf=0;if(!alive||!visible||!loaded||document.hidden)return
    const dt=last?Math.min(.08,Math.max(0,(now-last)/1000)):1/60;last=now
    m!.globalCompositeOperation='destination-out';m!.fillStyle=`rgba(0,0,0,${reduced?1:1-Math.exp(-dt*5/Math.max(.15,props.linger))})`;m!.fillRect(0,0,mask.width,mask.height);m!.globalCompositeOperation='source-over'
    const radius=Math.min(props.revealRadius,Math.min(width,height)*.42)
    if(pointer){
      const from=previous||pointer,dx=pointer.x-from.x,dy=pointer.y-from.y
      const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)/Math.max(12,radius*.36)))
      for(let i=1;i<=steps;i++)brush(from.x+dx*i/steps,from.y+dy*i/steps,radius)
      previous={...pointer};trailUntil=now+props.linger*1500+180
    }
    // Short initial reveal makes the interaction discoverable without a permanent loop.
    const intro=(now-introAt)/1400
    if(!reduced&&!pointer&&intro<1&&intro>=0){brush(width*.77,height*.43,radius*(.7+.3*Math.sin(intro*Math.PI)),Math.sin(intro*Math.PI)*.35);trailUntil=now+props.linger*1400}
    for(let i=bursts.length-1;i>=0;i--){
      const b=bursts[i]!,t=(now-b.start)/1300
      if(t>=1){bursts.splice(i,1);continue}
      const max=Math.hypot(Math.max(b.x,width-b.x),Math.max(b.y,height-b.y)),ring=Math.max(1,Math.sin(t*Math.PI/2)*max*maskScale),band=Math.min(60,ring*.75)
      const cx=b.x*maskScale,cy=b.y*maskScale,outer=ring+band
      const g=m!.createRadialGradient(cx,cy,Math.max(0,ring-band),cx,cy,outer)
      g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,`rgba(255,255,255,${(1-t)*.9})`);g.addColorStop(1,'rgba(255,255,255,0)')
      m!.fillStyle=g;m!.fillRect(cx-outer,cy-outer,outer*2,outer*2);trailUntil=now+props.linger*1000
    }
    r!.globalCompositeOperation='source-over';r!.clearRect(0,0,rc!.width,rc!.height);r!.drawImage(photo,0,0);r!.globalCompositeOperation='destination-in';r!.drawImage(mask,0,0,rc!.width,rc!.height);r!.globalCompositeOperation='source-over'
    if(pointer&&!reduced){r!.save();r!.setTransform(dpr,0,0,dpr,0,0);r!.strokeStyle='#f9d28caa';r!.shadowColor='#e4b76b';r!.shadowBlur=12;r!.lineWidth=1.25;r!.beginPath();r!.arc(pointer.x,pointer.y,radius*.76,0,Math.PI*2);r!.stroke();r!.restore()}
    if(pointer||bursts.length||now<trailUntil||(!reduced&&intro<1))schedule();else{last=0;r!.clearRect(0,0,rc!.width,rc!.height);m!.clearRect(0,0,mask.width,mask.height)}
  }
  function move(e:PointerEvent){const rect=el!.getBoundingClientRect();pointer={x:e.clientX-rect.left,y:e.clientY-rect.top};schedule()}
  function leave(){pointer=previous=null;schedule()}
  function down(e:PointerEvent){if(e.button!==0&&e.pointerType==='mouse')return;move(e);if(!reduced&&pointer){bursts.push({...pointer,start:performance.now()});if(bursts.length>4)bursts.shift()}schedule()}
  function visibility(){last=0;if(document.hidden){cancelAnimationFrame(raf);raf=0;pointer=previous=null}else schedule()}
  const ro=new ResizeObserver(resize);ro.observe(el)
  const io=new IntersectionObserver(entries=>{visible=entries.some(x=>x.isIntersecting);if(!visible){cancelAnimationFrame(raf);raf=0;pointer=previous=null}else{last=0;schedule()}});io.observe(el)
  // Listen at the cover level so the whole screen is the interaction field.
  el.addEventListener('pointermove',move);el.addEventListener('pointerdown',down);el.addEventListener('pointerleave',leave);el.addEventListener('pointercancel',leave)
  const up=(e:PointerEvent)=>{if(e.pointerType!=='mouse')leave()}
  el.addEventListener('pointerup',up)
  document.addEventListener('visibilitychange',visibility)
  image.onload=()=>{if(!alive)return;try{loaded=true;resize();ready.value=true}catch{failed.value=true;loaded=false}}
  image.onerror=()=>{if(alive)failed.value=true};image.src=props.src
  cleanup=()=>{alive=false;cancelAnimationFrame(raf);ro.disconnect();io.disconnect();document.removeEventListener('visibilitychange',visibility);el.removeEventListener('pointermove',move);el.removeEventListener('pointerdown',down);el.removeEventListener('pointerleave',leave);el.removeEventListener('pointercancel',leave);el.removeEventListener('pointerup',up);image.onload=image.onerror=null}
})
onBeforeUnmount(()=>cleanup())
</script>
<template>
  <div ref="host" class="halftone-field" :class="{ready,failed}" aria-hidden="true">
    <div class="photo-fallback" :style="{backgroundImage:`url(${src})`}" />
    <canvas ref="print" class="print-layer" />
    <canvas ref="reveal" class="reveal-layer" />
  </div>
</template>
<style scoped>
.halftone-field{position:absolute;inset:0;overflow:hidden;background:radial-gradient(ellipse at 75% 38%,#f3d39d75,transparent 65%)}
.halftone-field canvas,.photo-fallback{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.photo-fallback{background-position:92% center;background-size:cover;opacity:.55;transition:opacity .5s}
.ready .photo-fallback{opacity:0}.print-layer{opacity:0;mix-blend-mode:multiply;transition:opacity 1.1s ease}.ready .print-layer{opacity:.93}.reveal-layer{opacity:0}.ready .reveal-layer{opacity:1}.failed .photo-fallback{opacity:.88}
@media(prefers-reduced-motion:reduce){.photo-fallback,.print-layer{transition:none}}
</style>
