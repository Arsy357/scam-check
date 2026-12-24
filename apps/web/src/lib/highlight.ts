export type Segment = { text: string; marked: boolean };

/** Split a message into plain and marked parts, merging quotes that overlap. */
export function highlight(message: string, quotes: string[]): Segment[] {
  const ranges = quotes
    .filter(Boolean)
    .map((quote) => [message.indexOf(quote), quote.length] as const)
    .filter(([start]) => start >= 0)
    .map(([start, length]) => ({ start, end: start + length }))
    .sort((a, b) => a.start - b.start);

  const segments: Segment[] = [];
  let cursor = 0;
  for (const { start, end } of ranges) {
    if (end <= cursor) continue;
    const last = segments.at(-1);
    if (start < cursor && last) {
      last.text += message.slice(cursor, end);
    } else {
      if (start > cursor) segments.push({ text: message.slice(cursor, start), marked: false });
      segments.push({ text: message.slice(start, end), marked: true });
    }
    cursor = end;
  }
  if (cursor < message.length) segments.push({ text: message.slice(cursor), marked: false });
  return segments;
}
