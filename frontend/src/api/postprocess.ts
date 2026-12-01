import client from './client'

export interface PostprocessOptions {
    min_area: number
    max_hole: number
    smooth: number
    shift: number
    feather: number
}
export const defaultPostprocessOptions = (): PostprocessOptions => ({min_area:0,max_hole:0,smooth:0,shift:0,feather:0})
interface ResponseData {
    mask_png: string
    result_png: string
    foreground_ratio: number
    raw_foreground_ratio: number
    changed_ratio: number
    processing_time_ms: number
}
export interface OptimizedMask extends Omit<ResponseData,'mask_png'|'result_png'> {
    maskUrl: string
    resultUrl: string
}
async function readImage(url: string): Promise<Blob> {
    const response = await fetch(url, {cache:'no-store'})
    if (!response.ok) throw new Error('无法读取原始图像或蒙版，请重新分割')
    return await response.blob()
}
function pngUrl(data: string): string {
    const binary = atob(data)
    const bytes = new Uint8Array(binary.length)
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
    return URL.createObjectURL(new Blob([bytes], {type:'image/png'}))
}
export function releaseOptimized(value: OptimizedMask | null): void {
    if (value) {
        URL.revokeObjectURL(value.maskUrl)
        URL.revokeObjectURL(value.resultUrl)
    }
}
export async function optimizeMask(imageUrl: string, rawMaskUrl: string, options: PostprocessOptions): Promise<OptimizedMask> {
    const [image, mask] = await Promise.all([readImage(imageUrl),readImage(rawMaskUrl)])
    const form = new FormData()
    form.append('original', image, 'original.png')
    form.append('mask', mask, 'mask.png')
    for (const [key,value] of Object.entries(options)) form.append(key,String(value))
    const response = await client.post<{success:boolean; data:ResponseData}>('/mask-postprocess',form)
    const {mask_png,result_png,...stats} = response.data.data
    const maskUrl = pngUrl(mask_png)
    try {
        return {...stats,maskUrl,resultUrl:pngUrl(result_png)}
    } catch (error) {
        URL.revokeObjectURL(maskUrl)
        throw error
    }
}
