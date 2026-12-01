import type { Point, Stroke } from '../../types'

function distanceSquared(p: Point, a: Point, b: Point): number {
    const dx = b.x-a.x, dy = b.y-a.y
    const len = dx*dx+dy*dy
    const t = len ? Math.max(0,Math.min(1,((p.x-a.x)*dx+(p.y-a.y)*dy)/len)) : 0
    return (p.x-a.x-t*dx)**2+(p.y-a.y-t*dy)**2
}

// Conservative centerline clipping: retain only brush centers whose disks do not intersect the eraser.
// Preserve the backend schema; never send an eraser as a GrabCut label.
export function eraseStrokes(strokes: Stroke[], path: Point[], radius: number): Stroke[] {
    if (!path.length || !strokes.length) return strokes
    const segments = path.map((b,i) => ({ a: path[Math.max(0,i-1)]!, b }))
    const output: Stroke[] = []
    let changed = false, work = 0
    for (const stroke of strokes) {
        const reach = radius+stroke.radius
        const minX = Math.min(...path.map(p=>p.x))-reach, maxX = Math.max(...path.map(p=>p.x))+reach
        const minY = Math.min(...path.map(p=>p.y))-reach, maxY = Math.max(...path.map(p=>p.y))+reach
        const pts = stroke.points
        if (!pts.length) continue
        let hit = false
        const fragments: Point[][] = []
        let run: Point[] = []
        function sample(p: Point) {
            if (++work > 250000) throw new Error('擦除范围过大，请缩小橡皮或分次擦除')
            let covered = false
            if (p.x>=minX && p.x<=maxX && p.y>=minY && p.y<=maxY) {
                for (const {a,b} of segments) {
                    if (++work > 2500000) throw new Error('擦除路径过长，请分次擦除')
                    if (p.x < Math.min(a.x,b.x)-reach || p.x > Math.max(a.x,b.x)+reach || p.y < Math.min(a.y,b.y)-reach || p.y > Math.max(a.y,b.y)+reach) continue
                    if (distanceSquared(p,a,b) <= reach*reach) { covered=true; break }
                }
            }
            if (covered) { hit=true; if(run.length) fragments.push(run); run=[]; return }
            const last = run[run.length-1]
            if (!last || last.x!==p.x || last.y!==p.y) run.push(p)
        }
        sample(pts[0]!)
        for(let i=1;i<pts.length;i++) {
            const a=pts[i-1]!, b=pts[i]!
            // Sample in original-pixel coordinates, independent of zoom.
            const steps=Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.y-a.y)))
            for(let j=1;j<=steps;j++) sample({x:Math.round(a.x+(b.x-a.x)*j/steps), y:Math.round(a.y+(b.y-a.y)*j/steps)})
        }
        if(run.length) fragments.push(run)
        if(!hit) output.push(stroke)
        else { changed=true; for(const points of fragments) output.push({...stroke,id:crypto.randomUUID(),points}) }
    }
    if(!changed) return strokes
    if(output.length>300 || output.reduce((n,s)=>n+s.points.length,0)>50000) throw new Error('擦除后的标注超过接口上限，请分次擦除或撤销部分标注')
    return output
}
