export type ToolType =
    | 'rectangle'
    | 'foreground'
    | 'background'
    | 'pan'
    | 'zoom'
    | 'eraser'
    | 'magnifier'

export interface Point {
    x: number
    y: number
}

export interface Rectangle {
    x: number
    y: number
    width: number
    height: number
}

export interface Stroke {
    id: string
    type: 'foreground' | 'background'
    radius: number
    points: Point[]
}