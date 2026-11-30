import { api } from './types'

type Source = {
  id: string; label: string; path: string | null; online: boolean
  files: { id: string; folder: string }[]
}

export async function loadDataFolders() {
  const sources = await api<Source[]>('/api/data-folders')
  const files = new Map<string, { folderKey: string; folderLabel: string }>()
  const groups = sources.map(source => {
    // A slash terminates each directory so "site/" cannot match "site-old/".
    const rootKey = encodeURIComponent(source.id) + '/'
    const directories = new Set([''])
    const root = source.path ?? source.label
    for (const file of source.files) {
      let directory = ''
      for (const part of file.folder ? file.folder.split('/') : []) {
        directory += part + '/'
        directories.add(directory)
      }
      files.set(file.id, { folderKey: rootKey + directory, folderLabel: file.folder || source.label })
    }
    const folders = [...directories].sort().map(directory => ({
      key: rootKey + directory, label: directory || root,
    }))
    return { id: source.id, label: source.label, online: source.online, folders }
  })
  return { files, groups }
}

export type DataFolders = Awaited<ReturnType<typeof loadDataFolders>>
