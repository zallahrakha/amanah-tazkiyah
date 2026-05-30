import type { ReactNode } from "react";

// Minimal renderer for the markdown-ish prose the engine sometimes emits in
// reasoning / draft_message fields (`**bold**`, `*italic*`, `---`, `- bullets`,
// blank-line paragraphs). The prompts ask for plain text, but the model
// occasionally adds emphasis markers; rendering them defensively keeps the
// surface clean without rejecting an otherwise-good answer.

function renderInline(text: string): ReactNode[] {
  // Run `**bold**` and `*italic*` non-overlapping. Bold matched first because
  // it's the more specific pattern.
  const out: ReactNode[] = [];
  let cursor = 0;
  const re = /\*\*(.+?)\*\*|\*(.+?)\*/g;
  let m: RegExpExecArray | null;
  let key = 0;
  while ((m = re.exec(text)) !== null) {
    if (m.index > cursor) out.push(text.slice(cursor, m.index));
    if (m[1] !== undefined) {
      out.push(<strong key={key++}>{m[1]}</strong>);
    } else if (m[2] !== undefined) {
      out.push(<em key={key++}>{m[2]}</em>);
    }
    cursor = m.index + m[0].length;
  }
  if (cursor < text.length) out.push(text.slice(cursor));
  return out;
}

export function Prose({
  text,
  className = "",
}: {
  text: string;
  className?: string;
}) {
  if (!text) return null;
  // Split on blank lines into paragraphs; within each, handle bullets and HR.
  const paragraphs = text.split(/\n\s*\n/);
  return (
    <div className={className}>
      {paragraphs.map((para, pi) => {
        const trimmed = para.trim();
        if (/^-{3,}$/.test(trimmed)) {
          return <hr key={pi} className="my-3 border-t border-hairline" />;
        }
        const lines = trimmed.split("\n");
        const isBulletList =
          lines.length > 1 && lines.every((l) => /^\s*[-*]\s+/.test(l));
        if (isBulletList) {
          return (
            <ul key={pi} className="list-disc pl-5 my-2 space-y-1">
              {lines.map((l, li) => (
                <li key={li}>{renderInline(l.replace(/^\s*[-*]\s+/, ""))}</li>
              ))}
            </ul>
          );
        }
        return (
          <p key={pi} className="mb-3 last:mb-0 whitespace-pre-line">
            {renderInline(trimmed)}
          </p>
        );
      })}
    </div>
  );
}
