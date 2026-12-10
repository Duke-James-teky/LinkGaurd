import { Fragment, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Check, Copy } from 'lucide-react'

const LANGUAGE_ALIASES = {
  js: 'javascript',
  jsx: 'javascript',
  ts: 'javascript',
  tsx: 'javascript',
  mjs: 'javascript',
  py: 'python',
  sh: 'bash',
  shell: 'bash',
  zsh: 'bash',
  yml: 'yaml',
  md: 'markdown',
}

const KEYWORDS = {
  javascript: new Set([
    'const', 'let', 'var', 'function', 'return', 'if', 'else', 'for', 'while', 'switch', 'case',
    'break', 'continue', 'new', 'class', 'extends', 'super', 'this', 'import', 'export', 'from',
    'default', 'async', 'await', 'try', 'catch', 'finally', 'throw', 'typeof', 'instanceof',
    'true', 'false', 'null', 'undefined', 'in', 'of', 'delete', 'yield', 'static', 'get', 'set',
  ]),
  python: new Set([
    'def', 'return', 'if', 'elif', 'else', 'for', 'while', 'in', 'not', 'and', 'or', 'import',
    'from', 'as', 'class', 'try', 'except', 'finally', 'with', 'lambda', 'None', 'True', 'False',
    'raise', 'pass', 'break', 'continue', 'yield', 'global', 'nonlocal', 'assert', 'async', 'await',
  ]),
  bash: new Set([
    'if', 'then', 'else', 'elif', 'fi', 'for', 'in', 'do', 'done', 'while', 'case', 'esac',
    'function', 'return', 'export', 'local', 'echo', 'cd', 'sudo', 'curl', 'git', 'npm', 'pip',
  ]),
  sql: new Set([
    'SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'ON', 'INSERT', 'INTO', 'VALUES',
    'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'INDEX', 'ALTER', 'DROP', 'GROUP', 'ORDER', 'BY',
    'LIMIT', 'AND', 'OR', 'NOT', 'NULL', 'AS', 'DISTINCT', 'HAVING',
  ]),
  json: new Set(['true', 'false', 'null']),
}

const HASH_COMMENT_LANGUAGES = new Set(['python', 'bash', 'yaml', 'markdown', 'ruby', 'toml'])

function normaliseLanguage(language) {
  const value = String(language || '').trim().toLowerCase()
  return LANGUAGE_ALIASES[value] || value
}

/** Very small, dependency-free highlighter for the common languages. */
function highlight(code, language) {
  const lang = normaliseLanguage(language)
  const keywords = KEYWORDS[lang] || KEYWORDS.javascript
  const comment = HASH_COMMENT_LANGUAGES.has(lang) ? '#[^\\n]*' : '//[^\\n]*|/\\*[\\s\\S]*?\\*/'
  const pattern = new RegExp(
    `(${comment})|("(?:[^"\\\\]|\\\\.)*"|'(?:[^'\\\\]|\\\\.)*'|\`(?:[^\`\\\\]|\\\\.)*\`)|\\b(\\d+(?:\\.\\d+)?)\\b|\\b([A-Za-z_$][\\w$]*)\\b`,
    'g',
  )
  const nodes = []
  let last = 0
  let match
  while ((match = pattern.exec(code)) !== null) {
    if (match.index > last) nodes.push(code.slice(last, match.index))
    const [text, commentText, stringText, numberText, word] = match
    if (commentText) {
      nodes.push(<span key={match.index} className="text-slate-500 italic">{text}</span>)
    } else if (stringText) {
      nodes.push(<span key={match.index} className="text-emerald-200">{text}</span>)
    } else if (numberText) {
      nodes.push(<span key={match.index} className="text-amber-200">{text}</span>)
    } else if (word) {
      const following = code.slice(pattern.lastIndex).match(/^\s*\(/)
      if (keywords.has(word)) {
        nodes.push(<span key={match.index} className="text-accent-200">{text}</span>)
      } else if (following) {
        nodes.push(<span key={match.index} className="text-sky-200">{text}</span>)
      } else if (/^[A-Z]/.test(word)) {
        nodes.push(<span key={match.index} className="text-violet-200">{text}</span>)
      } else {
        nodes.push(text)
      }
    }
    last = pattern.lastIndex
  }
  if (last < code.length) nodes.push(code.slice(last))
  return nodes
}

async function copyText(value) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(value)
      return true
    }
  } catch {
    // Fall through to the legacy path.
  }
  try {
    const area = document.createElement('textarea')
    area.value = value
    area.setAttribute('readonly', 'true')
    area.style.position = 'fixed'
    area.style.opacity = '0'
    document.body.appendChild(area)
    area.select()
    const ok = document.execCommand('copy')
    document.body.removeChild(area)
    return ok
  } catch {
    return false
  }
}

function CodeBlock({ code, language }) {
  const [copied, setCopied] = useState(false)
  const lang = normaliseLanguage(language)
  const highlighted = useMemo(() => highlight(code, language), [code, language])

  const copy = async () => {
    const ok = await copyText(code)
    if (!ok) return
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1600)
  }

  return (
    <div className="my-3 overflow-hidden rounded-xl border border-line bg-ink-950/80">
      <div className="flex items-center justify-between gap-3 border-b border-line bg-tint-weak px-3 py-1.5">
        <span className="font-mono text-2xs uppercase text-slate-500">{lang || 'code'}</span>
        <button
          type="button"
          onClick={copy}
          className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-2xs font-medium text-slate-400 transition-colors hover:bg-tint-strong hover:text-strong"
          aria-label={copied ? 'Code copied' : 'Copy code'}
        >
          {copied ? <Check className="h-3 w-3" aria-hidden="true" /> : <Copy className="h-3 w-3" aria-hidden="true" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre className="overflow-x-auto px-4 py-3 font-mono text-[0.8125rem] leading-6 text-slate-200">
        <code>{highlighted}</code>
      </pre>
    </div>
  )
}

function renderInline(text, keyPrefix) {
  const parts = []
  let cursor = 0
  let index = 0
  // Order matters: links first, then code, bold, italic and bare URLs.
  const pattern =
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+|mailto:[^\s)]+|\/[^\s)]*)\)|`([^`]+)`|\*\*([^*]+)\*\*|__([^_]+)__|\*([^*\n]+)\*|(https?:\/\/[^\s<>()]+)/g
  let match
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > cursor) parts.push(text.slice(cursor, match.index))
    const key = `${keyPrefix}-${index++}`
    if (match[1] && match[2]) {
      const href = match[2]
      const linkClass =
        'text-accent-300 underline decoration-accent-400/40 underline-offset-4 hover:text-accent-200'
      if (href.startsWith('/')) {
        // In-app routes stay inside the single-page app.
        parts.push(
          <Link key={key} to={href} className={linkClass}>
            {match[1]}
          </Link>,
        )
      } else {
        parts.push(
          <a
            key={key}
            href={href}
            {...(href.startsWith('http')
              ? { target: '_blank', rel: 'noopener noreferrer nofollow' }
              : {})}
            className={linkClass}
          >
            {match[1]}
          </a>,
        )
      }
    } else if (match[3] !== undefined) {
      parts.push(<code key={key}>{match[3]}</code>)
    } else if (match[4] !== undefined) {
      parts.push(<strong key={key}>{match[4]}</strong>)
    } else if (match[5] !== undefined) {
      parts.push(<strong key={key}>{match[5]}</strong>)
    } else if (match[6] !== undefined) {
      parts.push(<em key={key}>{match[6]}</em>)
    } else if (match[7] !== undefined) {
      parts.push(
        <a
          key={key}
          href={match[7]}
          target="_blank"
          rel="noopener noreferrer nofollow"
          className="text-accent-300 underline decoration-accent-400/40 underline-offset-4 hover:text-accent-200"
        >
          {match[7]}
        </a>,
      )
    }
    cursor = pattern.lastIndex
  }
  if (cursor < text.length) parts.push(text.slice(cursor))
  return parts.filter((part) => part !== '').map((part, position) =>
    typeof part === 'string' ? <Fragment key={`${keyPrefix}-t${position}`}>{part}</Fragment> : part,
  )
}

/**
 * Safe Markdown renderer for lessons and assistant replies.
 *
 * Supports headings, paragraphs, bullet and numbered lists, block quotes,
 * dividers, fenced code blocks with a copy button, inline code, bold, italic,
 * Markdown links and bare URLs. It never injects raw HTML.
 */
export default function Markdown({ content = '', className = 'prose-lesson' }) {
  const blocks = useMemo(() => {
    const lines = String(content || '').split('\n')
    const result = []
    let paragraph = []
    let list = null
    let quote = []
    let code = null

    const flushParagraph = () => {
      if (!paragraph.length) return
      const text = paragraph.join(' ').trim()
      if (text) result.push({ type: 'p', text })
      paragraph = []
    }
    const flushList = () => {
      if (!list) return
      result.push(list)
      list = null
    }
    const flushQuote = () => {
      if (!quote.length) return
      result.push({ type: 'quote', text: quote.join(' ').trim() })
      quote = []
    }
    const flushAll = () => {
      flushParagraph()
      flushList()
      flushQuote()
    }

    for (const rawLine of lines) {
      const line = rawLine.replace(/\s+$/, '')
      if (code) {
        if (line.trim().startsWith('```')) {
          result.push({ type: 'code', language: code.language, text: code.lines.join('\n') })
          code = null
        } else {
          code.lines.push(rawLine)
        }
        continue
      }
      if (rawLine.trim().startsWith('```')) {
        flushAll()
        code = { language: rawLine.trim().slice(3).trim(), lines: [] }
        continue
      }
      if (!line.trim()) {
        flushAll()
        continue
      }
      if (/^(---+|\*\*\*+|___+)$/.test(line.trim())) {
        flushAll()
        result.push({ type: 'hr' })
        continue
      }
      const heading = line.match(/^(#{1,4})\s+(.*)$/)
      if (heading) {
        flushAll()
        result.push({ type: `h${Math.min(heading[1].length + 1, 4)}`, text: heading[2] })
        continue
      }
      const quoted = line.match(/^>\s?(.*)$/)
      if (quoted) {
        flushParagraph()
        flushList()
        quote.push(quoted[1])
        continue
      }
      if (quote.length) flushQuote()
      const bullet = line.match(/^[-*+]\s+(.*)$/)
      if (bullet) {
        flushParagraph()
        if (!list || list.type !== 'ul') {
          flushList()
          list = { type: 'ul', items: [] }
        }
        list.items.push(bullet[1])
        continue
      }
      const numbered = line.match(/^\d+[.)]\s+(.*)$/)
      if (numbered) {
        flushParagraph()
        if (!list || list.type !== 'ol') {
          flushList()
          list = { type: 'ol', items: [] }
        }
        list.items.push(numbered[1])
        continue
      }
      if (list) flushList()
      paragraph.push(line.trim())
    }
    if (code) result.push({ type: 'code', language: code.language, text: code.lines.join('\n') })
    flushAll()
    return result
  }, [content])

  return (
    <div className={className}>
      {blocks.map((block, index) => {
        if (block.type === 'code') {
          return <CodeBlock key={index} code={block.text} language={block.language} />
        }
        if (block.type === 'h2') {
          return <h2 key={index}>{renderInline(block.text, `h2-${index}`)}</h2>
        }
        if (block.type === 'h3') {
          return <h3 key={index}>{renderInline(block.text, `h3-${index}`)}</h3>
        }
        if (block.type === 'h4') {
          return <h4 key={index}>{renderInline(block.text, `h4-${index}`)}</h4>
        }
        if (block.type === 'hr') {
          return <hr key={index} />
        }
        if (block.type === 'quote') {
          return <blockquote key={index}>{renderInline(block.text, `q-${index}`)}</blockquote>
        }
        if (block.type === 'ul') {
          return (
            <ul key={index}>
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{renderInline(item, `ul-${index}-${itemIndex}`)}</li>
              ))}
            </ul>
          )
        }
        if (block.type === 'ol') {
          return (
            <ol key={index}>
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{renderInline(item, `ol-${index}-${itemIndex}`)}</li>
              ))}
            </ol>
          )
        }
        return <p key={index}>{renderInline(block.text, `p-${index}`)}</p>
      })}
    </div>
  )
}

export { copyText }
