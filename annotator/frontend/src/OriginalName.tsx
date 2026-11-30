import { useEffect, useState } from 'react'
import { api } from './types'

export function OriginalName({ slideId }: { slideId: string }) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!open) return
    const controller = new AbortController()
    api<{ name: string }>(`/api/slides/${slideId}/original-name`, { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setName(result.name) })
      .catch(() => { if (!controller.signal.aborted) setError('Could not read the original name.') })
    return () => controller.abort()
  }, [open, slideId])

  return <div className="original-name">
    <button type="button" aria-expanded={open} onClick={() => { setName(''); setError(''); setOpen(!open) }}>
      {open ? 'Hide original name' : 'Reveal original name'}
    </button>
    {open && <span role="status">{name || error || 'Loading…'}</span>}
  </div>
}
