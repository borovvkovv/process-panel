// Mirrors the Project dataclass in src/process_panel/projects.py.
export interface Project {

  id: number
  name: string
  path: string
}

interface FolderDialogResult {
  path: string | null
}

interface ErrorBody {
  detail?: unknown
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    let detail = `Ошибка ${response.status}`
    try {
      const body = (await response.json()) as ErrorBody
      if (typeof body.detail === 'string') {
        detail = body.detail
      }
    } catch {
      // Keep the status-based message when the body is not JSON.
    }
    throw new Error(detail)
  }
  return (await response.json()) as T
}

export function fetchProjects(): Promise<Project[]> {
  return request<Project[]>('/api/projects')
}

export function openFolderDialog(): Promise<FolderDialogResult> {
  return request<FolderDialogResult>('/api/folder-dialog', { method: 'POST' })
}

export function addProject(path: string): Promise<Project> {
  return request<Project>('/api/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  })
}
