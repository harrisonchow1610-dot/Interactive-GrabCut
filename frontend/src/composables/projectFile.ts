import type { Rectangle, Stroke } from '../types'
import type { PostprocessOptions } from '../api/postprocess'

export interface ProjectSettings {
  iterations:number; adaptive:boolean; threshold:number; stable:number; brushRadius:number
}
export interface ProjectData {
  name?:string; libraryId?:string; file:File|null; rectangle:Rectangle|null; strokes:Stroke[]; settings:ProjectSettings
  segmented:boolean; optimization:PostprocessOptions|null
}
const MAX_IMAGE=20*1024*1024
const MAX_PROJECT=35*1024*1024
const MAGIC='InteractiveGrabCutProject'
const types=['image/jpeg','image/png','image/webp']
function fail():never{throw new Error('项目文件格式不正确或参数超出范围')}
function integer(v:unknown,min:number,max:number):v is number{return typeof v==='number'&&Number.isInteger(v)&&v>=min&&v<=max}
function number(v:unknown,min:number,max:number):v is number{return typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max}
function obj(v:unknown):Record<string,unknown>{if(!v||typeof v!=='object'||Array.isArray(v))fail();return v as Record<string,unknown>}
function readAsDataURL(file:File):Promise<string>{return new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=()=>reject(new Error('无法读取照片'));reader.readAsDataURL(file)})}
export async function saveProject(data:ProjectData):Promise<void>{
  if (!data.file) throw new Error('空白项目尚未添加图片，上传图片后才能导出项目文件。')
  const image=await readAsDataURL(data.file)
  const {file,...state}=data
  delete state.libraryId
  const payload=JSON.stringify({format:MAGIC,version:1,filename:file.name,mime:file.type||(/^.*\.png$/i.test(file.name)?'image/png':/\.webp$/i.test(file.name)?'image/webp':'image/jpeg'),image,...state})
  const blob=new Blob([payload],{type:'application/json'})
  const url=URL.createObjectURL(blob),a=document.createElement('a')
  a.href=url;a.download=`${(data.name||file.name.replace(/\.[^.]+$/,'')||'project').replace(/[\\/:*?"<>|\u0000-\u001f]/g,'_').replace(/[. ]+$/,'')||'project'}.grabcut`;document.body.append(a);a.click();a.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000)
}
export async function readProject(file:File):Promise<ProjectData>{
  if(!file.size||file.size>MAX_PROJECT)throw new Error('项目文件为空或超过 35 MB')
  let raw:unknown;try{raw=JSON.parse(await file.text())}catch{throw new Error('无法读取项目，请选择有效的 .grabcut 文件')}
  const p=obj(raw)
  if(p.format!==MAGIC||p.version!==1||typeof p.filename!=='string'||!p.filename||p.filename.length>255||typeof p.mime!=='string'||!types.includes(p.mime)||typeof p.image!=='string')fail()
  const match=p.image.match(/^data:[^,]*;base64,([A-Za-z0-9+/=]+)$/)
  if(!match||match[1]!.length>Math.ceil(MAX_IMAGE/3)*4)fail()
  let bytes:string;try{bytes=atob(match[1]!)}catch{fail()}
  if(!bytes.length||bytes.length>MAX_IMAGE)fail()
  const image=new Uint8Array(bytes.length);for(let i=0;i<bytes.length;i++)image[i]=bytes.charCodeAt(i)
  const filename=p.filename.replace(/[\\/\u0000-\u001f]/g,'_')
  const original=new File([image],filename,{type:p.mime})
  const url=URL.createObjectURL(original)
  let dimensions:{width:number;height:number}
  try{dimensions=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve({width:im.naturalWidth,height:im.naturalHeight});im.onerror=()=>reject(new Error('项目中的原始照片无法解码'));im.src=url})}finally{URL.revokeObjectURL(url)}
  const {width,height}=dimensions
  if(!width||!height||width*height>20_000_000)fail()
  let rectangle:Rectangle|null=null
  if(p.rectangle!==null){const r=obj(p.rectangle);if(!integer(r.x,0,width-1)||!integer(r.y,0,height-1)||!integer(r.width,1,width)||!integer(r.height,1,height)||r.x+r.width>width||r.y+r.height>height||r.width*r.height<5||width*height-r.width*r.height<5)fail();rectangle={x:r.x,y:r.y,width:r.width,height:r.height}}
  if(!Array.isArray(p.strokes)||p.strokes.length>300||(!rectangle&&p.strokes.length))fail()
  let total=0
  const strokes:Stroke[]=p.strokes.map((v:unknown)=>{const s=obj(v);if(typeof s.id!=='string'||(s.type!=='foreground'&&s.type!=='background')||!integer(s.radius,1,200)||!Array.isArray(s.points)||!s.points.length||s.points.length>10000)fail();total+=s.points.length;if(total>50000)fail();return {id:s.id,type:s.type,radius:s.radius,points:s.points.map((v:unknown)=>{const a=obj(v);if(!integer(a.x,0,width-1)||!integer(a.y,0,height-1))fail();return {x:a.x,y:a.y}})}})
  const s=obj(p.settings)
  if(!integer(s.iterations,1,20)||typeof s.adaptive!=='boolean'||!number(s.threshold,.1,5)||!integer(s.stable,1,5)||!integer(s.brushRadius,1,200)||typeof p.segmented!=='boolean'||(p.segmented&&!rectangle))fail()
  let optimization:PostprocessOptions|null=null
  if(p.optimization!==null){const o=obj(p.optimization);if(!p.segmented||!integer(o.min_area,0,10000)||!integer(o.max_hole,0,10000)||!integer(o.smooth,0,12)||!integer(o.shift,-20,20)||!integer(o.feather,0,20))fail();optimization={min_area:o.min_area,max_hole:o.max_hole,smooth:o.smooth,shift:o.shift,feather:o.feather}}
  const name=typeof p.name==='string'&&p.name.trim()&&p.name.length<=60?p.name.trim():file.name.replace(/\.grabcut$/i,'').slice(0,60)
  return {name,file:original,rectangle,strokes,settings:{iterations:s.iterations,adaptive:s.adaptive,threshold:s.threshold,stable:s.stable,brushRadius:s.brushRadius},segmented:p.segmented,optimization}
}
