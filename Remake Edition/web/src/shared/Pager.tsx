type Props = { page: number; size: number; total: number; onPage: (page: number) => void; back?: string; next?: string };

/** Steps through a long list. Not shown when everything fits on one page. */
export function Pager({ page, size, total, onPage, back = "Back", next = "Next" }: Props) {
  const pages = Math.ceil(total / size);
  if (pages <= 1) return null;
  return (
    <div className="pages">
      <button type="button" className="btn" disabled={page <= 1} onClick={() => onPage(page - 1)}>{back}</button>
      <span className="soft">Page {page} of {pages}</span>
      <button type="button" className="btn" disabled={page >= pages} onClick={() => onPage(page + 1)}>{next}</button>
    </div>
  );
}
