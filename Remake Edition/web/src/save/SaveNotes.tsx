import type { Note } from "./SaveProvider";

/** The lines at the bottom: saving, saved with Undo, or not saved with Try again. */
export function SaveNotes({ notes, close }: { notes: Note[]; close: (id: number) => void }) {
  return (
    <div className="notes" role="status" aria-live="polite">
      {notes.map((note) => (
        <div key={note.id} className={`note ${note.state}`}>
          <span>{note.text}</span>
          {note.undo && <button type="button" className="link" onClick={note.undo}>Undo</button>}
          {note.retry && <button type="button" className="link" onClick={note.retry}>Try again</button>}
          {note.state !== "saving" && (
            <button type="button" className="close" aria-label="Close this message" onClick={() => close(note.id)}>×</button>
          )}
        </div>
      ))}
    </div>
  );
}
