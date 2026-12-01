
import client, { resolveAssetUrl } from './client'

import type {
    Rectangle,
    Stroke
} from '../types'

interface ApiResponse<T> {
    success: boolean
    data: T
}

export interface SessionInfo {
    session_id: string
    filename: string
    width: number
    height: number
    format: string
    file_size: number
    status: string
    initialized: boolean
    mask_version: number
    created_at: string
    updated_at: string
}

export interface IterationMetric {
    iteration: number
    mask_change_rate: number
    foreground_ratio: number
    processing_time_ms: number
    total_time_ms: number
    mask_url: string
}

export interface IterationOptions {
    adaptive?: boolean
    convergence_threshold?: number
    stable_iterations?: number
}

export interface SegmentationResult {
    session_id: string
    status: string
    mask_version: number
    iterations: number
    processing_time_ms: number
    foreground_ratio: number
    mask_url: string
    result_url: string
    iteration_history: IterationMetric[]
    stop_reason: string
    adaptive: boolean
}

export async function uploadImage(
    file: File
): Promise<SessionInfo> {

    const formData = new FormData()

    formData.append('file', file)

    const response = await client.post<
        ApiResponse<SessionInfo>
    >('/sessions', formData)

    return response.data.data
}

export async function getSession(
    sessionId: string
): Promise<SessionInfo> {

    const response = await client.get<
        ApiResponse<SessionInfo>
    >(`/sessions/${sessionId}`)

    return response.data.data
}

export async function deleteSession(
    sessionId: string
): Promise<void> {

    await client.delete(
        `/sessions/${sessionId}`
    )
}

export function getOriginalImageUrl(
    sessionId: string
): string {

    return resolveAssetUrl(
        `/api/v1/sessions/${sessionId}/image`
    )
}

export async function initializeSegmentation(
    sessionId: string,
    rectangle: Rectangle,
    iterations = 5,
    options: IterationOptions = {}
): Promise<SegmentationResult> {

    const response = await client.post<
        ApiResponse<SegmentationResult>
    >(
        `/sessions/${sessionId}/initialize`,
        {
            rectangle,
            iterations,
            adaptive: options.adaptive ?? false,
            convergence_threshold: options.convergence_threshold ?? 0.5,
            stable_iterations: options.stable_iterations ?? 2
        }
    )

    return response.data.data
}

export async function refineSegmentation(
    sessionId: string,
    rectangle: Rectangle,
    strokes: Stroke[],
    iterations = 5,
    options: IterationOptions = {}
): Promise<SegmentationResult> {

    const response = await client.put<
        ApiResponse<SegmentationResult>
    >(
        `/sessions/${sessionId}/refine`,
        {
            rectangle,
            strokes,
            iterations,
            adaptive: options.adaptive ?? false,
            convergence_threshold: options.convergence_threshold ?? 0.5,
            stable_iterations: options.stable_iterations ?? 2
        }
    )

    return response.data.data
}

export function getMaskUrl(
    result: SegmentationResult
): string {

    return resolveAssetUrl(result.mask_url)
}

export function getResultUrl(
    result: SegmentationResult
): string {

    return resolveAssetUrl(result.result_url)
}
