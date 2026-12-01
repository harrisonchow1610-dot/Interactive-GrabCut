import type { ProjectData } from './projectFile'

const DATABASE = 'interactive-grabcut-project-library'
const VERSION = 1
const STORE = 'projects'

interface StoredProject {
  id: string
  name: string
  filename: string
  file: File | null
  rectangle: ProjectData['rectangle']
  strokes: ProjectData['strokes']
  settings: ProjectData['settings']
  segmented: boolean
  optimization: ProjectData['optimization']
  createdAt: string
  updatedAt: string
}

export interface LocalProjectSummary {
  id: string
  name: string
  filename: string
  updatedAt: string
  createdAt: string
  segmented: boolean
  previewFile: File | null
}

let databasePromise: Promise<IDBDatabase> | null = null

function openDatabase(): Promise<IDBDatabase> {
  if (databasePromise) return databasePromise
  const pending: Promise<IDBDatabase> = new Promise<IDBDatabase>((resolve, reject) => {
    if (!('indexedDB' in window)) {
      reject(new Error('当前浏览器不支持本地项目列表，请使用现代浏览器。'))
      return
    }
    const request = window.indexedDB.open(DATABASE, VERSION)
    request.onupgradeneeded = () => {
      const db = request.result
      if (!db.objectStoreNames.contains(STORE)) {
        const store = db.createObjectStore(STORE, { keyPath: 'id' })
        store.createIndex('updatedAt', 'updatedAt', { unique: false })
      }
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error || new Error('无法打开本地项目数据库。'))
    request.onblocked = () => reject(new Error('本地项目数据库正在被其他页面占用，请关闭重复打开的工作台后重试。'))
  }).catch(error => {
    databasePromise = null
    throw error
  })
  databasePromise = pending
  return pending
}

function requestResult<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error || new Error('本地项目读取失败。'))
  })
}

function transactionDone(transaction: IDBTransaction): Promise<void> {
  return new Promise((resolve, reject) => {
    transaction.oncomplete = () => resolve()
    transaction.onerror = () => reject(transaction.error || new Error('本地项目保存失败。'))
    transaction.onabort = () => reject(transaction.error || new Error('本地项目操作已取消。'))
  })
}

function createId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `project-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

function cleanName(value: string, fallback: string): string {
  const name = value.trim().replace(/[\\/:*?"<>|\u0000-\u001f]/g, '_').replace(/[. ]+$/g, '').slice(0, 60)
  return name || fallback.slice(0, 60) || '未命名项目'
}

export async function saveLocalProject(data: ProjectData): Promise<string> {
  const db = await openDatabase()
  const id = data.libraryId || createId()
  const transaction = db.transaction(STORE, 'readwrite')
  const done = transactionDone(transaction)
  const store = transaction.objectStore(STORE)
  const existingRequest = store.get(id)
  existingRequest.onsuccess = () => {
    const existing = existingRequest.result as StoredProject | undefined
    const now = new Date().toISOString()
    const fallback = data.file?.name.replace(/\.[^.]+$/, '') || '未命名项目'
    const record: StoredProject = {
      id,
      name: cleanName(data.name || '', fallback),
      filename: data.file?.name || '',
      file: data.file,
      rectangle: data.rectangle,
      strokes: data.strokes,
      settings: { ...data.settings },
      segmented: data.segmented,
      optimization: data.optimization ? { ...data.optimization } : null,
      createdAt: existing?.createdAt || now,
      updatedAt: now
    }
    store.put(record)
  }
  existingRequest.onerror = () => transaction.abort()
  await done
  return id
}

export async function listLocalProjects(): Promise<LocalProjectSummary[]> {
  const db = await openDatabase()
  const transaction = db.transaction(STORE, 'readonly')
  const done = transactionDone(transaction)
  const rows = await requestResult(transaction.objectStore(STORE).getAll() as IDBRequest<StoredProject[]>)
  await done
  return rows
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
    .map(row => ({
      id: row.id,
      name: row.name,
      filename: row.filename,
      updatedAt: row.updatedAt,
      createdAt: row.createdAt,
      segmented: row.segmented,
      previewFile: row.file
    }))
}

export async function loadLocalProject(id: string): Promise<ProjectData> {
  const db = await openDatabase()
  const transaction = db.transaction(STORE, 'readonly')
  const done = transactionDone(transaction)
  const row = await requestResult(transaction.objectStore(STORE).get(id) as IDBRequest<StoredProject | undefined>)
  await done
  if (!row) throw new Error('找不到这个本地项目，可能已经被删除。')
  const file = !row.file
    ? null
    : row.file instanceof File
      ? row.file
      : new File([row.file as Blob], row.filename, { type: (row.file as Blob).type })
  return {
    libraryId: row.id,
    name: row.name,
    file,
    rectangle: row.rectangle,
    strokes: row.strokes,
    settings: { ...row.settings },
    segmented: row.segmented,
    optimization: row.optimization ? { ...row.optimization } : null
  }
}

export async function renameLocalProject(id: string, name: string): Promise<void> {
  const db = await openDatabase()
  const transaction = db.transaction(STORE, 'readwrite')
  const done = transactionDone(transaction)
  const store = transaction.objectStore(STORE)
  const request = store.get(id)
  request.onsuccess = () => {
    const row = request.result as StoredProject | undefined
    if (!row) {
      transaction.abort()
      return
    }
    row.name = cleanName(name, row.name)
    row.updatedAt = new Date().toISOString()
    store.put(row)
  }
  request.onerror = () => transaction.abort()
  await done
}

export async function deleteLocalProject(id: string): Promise<void> {
  const db = await openDatabase()
  const transaction = db.transaction(STORE, 'readwrite')
  const done = transactionDone(transaction)
  transaction.objectStore(STORE).delete(id)
  await done
}


export function createBlankProjectData(name: string): ProjectData {
  return {
    name,
    file: null,
    rectangle: null,
    strokes: [],
    settings: { iterations: 5, adaptive: false, threshold: 0.5, stable: 2, brushRadius: 15 },
    segmented: false,
    optimization: null
  }
}

export async function createEmptyLocalProject(name: string): Promise<ProjectData> {
  const data = createBlankProjectData(name)
  data.libraryId = await saveLocalProject(data)
  return data
}
