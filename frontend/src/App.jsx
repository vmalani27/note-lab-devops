import { useEffect, useState } from 'react'

const MAX_NOTE_LENGTH = 500

export default function App() {
  const [notes, setNotes] = useState([])
  const [content, setContent] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function loadNotes() {
    setError('')
    try {
      const res = await fetch('/api/notes')
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.error || 'Failed to load notes')
      }
      setNotes(data.notes)
    } catch (err) {
      setError(err.message || 'Failed to load notes')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadNotes()
  }, [])

  async function handleAdd(event) {
    event.preventDefault()
    const trimmed = content.trim()
    if (!trimmed) return

    setSaving(true)
    setError('')
    try {
      const res = await fetch('/api/notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: trimmed }),
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.error || 'Failed to add note')
      }
      setNotes((prev) => [data.note, ...prev])
      setContent('')
    } catch (err) {
      setError(err.message || 'Failed to add note')
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(id) {
    setError('')
    try {
      const res = await fetch(`/api/notes/${id}`, { method: 'DELETE' })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.error || 'Failed to delete note')
      }
      setNotes((prev) => prev.filter((note) => note.id !== id))
    } catch (err) {
      setError(err.message || 'Failed to delete note')
    }
  }

  return (
    <main className="container">
      <h1>notes-lab</h1>
      <p className="subtitle">Minimal 3-tier app: React (Vite) + FastAPI + PostgreSQL</p>

      <form onSubmit={handleAdd} className="note-form">
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Write a short note..."
          maxLength={MAX_NOTE_LENGTH}
          rows={3}
          disabled={saving}
        />
        <div className="form-footer">
          <span className="char-count">
            {content.length}/{MAX_NOTE_LENGTH}
          </span>
          <button type="submit" disabled={saving || !content.trim()}>
            {saving ? 'Adding...' : 'Add note'}
          </button>
        </div>
      </form>

      {error && <p className="error" role="alert">{error}</p>}

      {loading ? (
        <p className="muted">Loading notes...</p>
      ) : notes.length === 0 ? (
        <p className="muted">No notes yet.</p>
      ) : (
        <ul className="notes-list">
          {notes.map((note) => (
            <li key={note.id} className="note-item">
              <div className="note-body">
                <p>{note.content}</p>
                <time>{new Date(note.created_at).toLocaleString()}</time>
              </div>
              <button
                type="button"
                className="delete-btn"
                onClick={() => handleDelete(note.id)}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
