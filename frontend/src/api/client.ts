
import axios from 'axios'

export const SERVER_URL =
    import.meta.env.VITE_API_BASE_URL ||
    'http://127.0.0.1:8000'

export const API_BASE_URL =
    `${SERVER_URL}/api/v1`

const client = axios.create({
    baseURL: API_BASE_URL,
    timeout: 120000
})

export function resolveAssetUrl(path: string): string {
    return new URL(path, SERVER_URL).href
}

export function getErrorMessage(error: unknown): string {
    if (axios.isAxiosError(error)) {
        const detail = error.response?.data?.detail

        if (typeof detail === 'string') {
            return detail
        }

        if (Array.isArray(detail)) {
            return detail
                .map(item => item.msg || '参数错误')
                .join('；')
        }

        if (!error.response) {
            return '无法连接后端服务，请检查 FastAPI 是否启动'
        }

        return error.message
    }

    if (error instanceof Error) {
        return error.message
    }

    return '发生未知错误'
}

export default client
