export type InlineToken =
  | { kind: 'text'; text: string }
  | { kind: 'strong'; text: string }
  | { kind: 'code'; text: string }
  | { kind: 'link'; text: string; href: string }

export type ReleaseNoteBlock =
  | { kind: 'heading'; level: number; tokens: InlineToken[] }
  | { kind: 'list'; items: InlineToken[][] }
  | { kind: 'paragraph'; tokens: InlineToken[] }
  | { kind: 'code'; text: string }

function safeHref(raw: string): string | null {
  try {
    const url = new URL(raw)
    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : null
  } catch {
    return null
  }
}

export function parseInline(raw: string): InlineToken[] {
  const tokens: InlineToken[] = []
  let text = ''
  const flush = () => {
    if (text) {
      tokens.push({ kind: 'text', text })
      text = ''
    }
  }

  for (let i = 0; i < raw.length;) {
    const rest = raw.slice(i)
    if (rest.startsWith('**')) {
      const end = raw.indexOf('**', i + 2)
      if (end > i + 2) {
        flush()
        tokens.push({ kind: 'strong', text: raw.slice(i + 2, end) })
        i = end + 2
        continue
      }
    }
    if (raw[i] === '`') {
      const end = raw.indexOf('`', i + 1)
      if (end > i + 1) {
        flush()
        tokens.push({ kind: 'code', text: raw.slice(i + 1, end) })
        i = end + 1
        continue
      }
    }
    if (raw[i] === '[') {
      const match = /^\[([^\]]+)\]\(([^)\s]+)\)/.exec(rest)
      if (match) {
        const href = safeHref(match[2])
        if (href) {
          flush()
          tokens.push({ kind: 'link', text: match[1], href })
          i += match[0].length
          continue
        }
      }
    }
    if (rest.startsWith('https://') || rest.startsWith('http://')) {
      const match = /^https?:\/\/[^\s<>]+/.exec(rest)
      if (match) {
        const hrefText = match[0].replace(/[).,;:!?]+$/, '')
        const href = safeHref(hrefText)
        if (href) {
          flush()
          tokens.push({ kind: 'link', text: hrefText, href })
          i += hrefText.length
          continue
        }
      }
    }
    text += raw[i]
    i += 1
  }
  flush()
  return tokens
}

export function parseReleaseNotes(source: string): ReleaseNoteBlock[] {
  const lines = (source || '').replace(/\r\n?/g, '\n').split('\n')
  const blocks: ReleaseNoteBlock[] = []
  let i = 0
  while (i < lines.length) {
    const trimmed = lines[i].trim()
    if (!trimmed) {
      i += 1
      continue
    }
    if (trimmed.startsWith('```')) {
      const body: string[] = []
      i += 1
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        body.push(lines[i])
        i += 1
      }
      if (i < lines.length) i += 1
      blocks.push({ kind: 'code', text: body.join('\n') })
      continue
    }
    const heading = /^(#{1,6})\s+(.+)$/.exec(trimmed)
    if (heading) {
      blocks.push({ kind: 'heading', level: heading[1].length, tokens: parseInline(heading[2].trim()) })
      i += 1
      continue
    }
    if (/^[-*+]\s+/.test(trimmed)) {
      const items: InlineToken[][] = []
      while (i < lines.length) {
        const item = /^[-*+]\s+(.*)$/.exec(lines[i].trim())
        if (!item) break
        items.push(parseInline(item[1]))
        i += 1
      }
      blocks.push({ kind: 'list', items })
      continue
    }
    const paragraph: string[] = []
    while (i < lines.length) {
      const current = lines[i].trim()
      if (!current) break
      if (paragraph.length && (/^#{1,6}\s+/.test(current) || /^[-*+]\s+/.test(current) || current.startsWith('```'))) break
      paragraph.push(current)
      i += 1
    }
    blocks.push({ kind: 'paragraph', tokens: parseInline(paragraph.join(' ')) })
  }
  return blocks
}
