import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../lib/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

import { api } from '../lib/api'
import Assistant from '../pages/app/Assistant'

const STATUS = {
  enabled: true,
  available: true,
  provider: 'gemini',
  model: 'gemini-3.5-flash-lite',
  max_input_chars: 2000,
  daily_limit: 10,
  access_level: 'trial',
  suggestions: [],
  provider_allowed: true,
  research_enabled: false,
  research_note: 'Answers come from the model built-in knowledge; no live web search is used.',
  notice: '',
}

function reply(overrides = {}) {
  return {
    reply: 'Plants use **light** to make chemical energy.',
    ai_generated: true,
    mode: 'ai',
    provider: 'gemini',
    model: 'gemini-3.5-flash-lite',
    actions: [],
    related_lessons: [],
    sources: [],
    research_used: false,
    knowledge_topics: [],
    ...overrides,
  }
}

function renderAssistant() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <Assistant />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  api.get.mockReset()
  api.post.mockReset()
  api.get.mockImplementation(async (path) => {
    if (path === '/assistant/status') return STATUS
    throw Object.assign(new Error('not found'), { status: 404 })
  })
  api.post.mockResolvedValue(reply())
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('Assistant conversation', () => {
  it('accepts a general question and shows the answer with message actions', async () => {
    const { container } = renderAssistant()

    expect(await screen.findByText('How can I help?')).toBeTruthy()
    const box = screen.getByLabelText('Message LinkGuard Assistant')
    fireEvent.change(box, { target: { value: 'Explain photosynthesis in simple terms.' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    await waitFor(() => expect(container.textContent).toContain('Plants use light to make chemical energy.'))
    expect(screen.getByText('light').tagName).toBe('STRONG')
    expect(api.post).toHaveBeenCalledWith(
      '/assistant/chat',
      expect.objectContaining({ message: 'Explain photosynthesis in simple terms.', history: [] }),
      expect.anything(),
    )
    expect(screen.getByRole('button', { name: 'Copy answer' })).toBeTruthy()
    expect(screen.queryByText('Related lessons')).toBeNull()
    expect(screen.queryByText(/LinkGuard reference used/)).toBeNull()
  })

  it('renders in-app markdown links without a full page reload', async () => {
    api.post.mockResolvedValue(
      reply({ reply: 'You can practise this in the [Learn Center](/app/learn).' }),
    )
    renderAssistant()
    const box = screen.getByLabelText('Message LinkGuard Assistant')
    fireEvent.change(box, { target: { value: 'Where can I practise?' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    const link = await screen.findByRole('link', { name: 'Learn Center' })
    expect(link.getAttribute('href')).toBe('/app/learn')
    expect(link.getAttribute('target')).toBeNull()
  })

  it('renders citations as clickable external links', async () => {
    api.post.mockResolvedValue(
      reply({
        reply: 'Figures vary by source.',
        sources: [
          {
            index: 1,
            title: 'CISA advisory',
            url: 'https://www.cisa.gov/advisory',
            domain: 'www.cisa.gov',
          },
        ],
        research_used: true,
      }),
    )
    renderAssistant()
    const box = screen.getByLabelText('Message LinkGuard Assistant')
    fireEvent.change(box, { target: { value: 'Latest phishing reports?' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    const link = await screen.findByRole('link', { name: /CISA advisory/ })
    expect(link.getAttribute('href')).toBe('https://www.cisa.gov/advisory')
    expect(link.getAttribute('target')).toBe('_blank')
    expect(link.getAttribute('rel')).toContain('noopener')
    expect(screen.getByText('Sources')).toBeTruthy()
  })

  it('shows a friendly error and retries the question', async () => {
    api.post.mockRejectedValueOnce(
      Object.assign(new Error('The AI provider is temporarily unavailable.'), { status: 503 }),
    )
    renderAssistant()
    const box = screen.getByLabelText('Message LinkGuard Assistant')
    fireEvent.change(box, { target: { value: 'What is a firewall?' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    expect(await screen.findByText('The AI provider is temporarily unavailable.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Copy answer' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(2))
    expect(await screen.findByRole('button', { name: 'Copy answer' })).toBeTruthy()
  })

  it('stops a request and returns the question to the composer', async () => {
    api.post.mockImplementation(
      (path, body, options) =>
        new Promise((resolve, reject) => {
          options.signal.addEventListener('abort', () => {
            reject(Object.assign(new Error('aborted'), { name: 'AbortError' }))
          })
        }),
    )
    renderAssistant()
    const box = screen.getByLabelText('Message LinkGuard Assistant')
    fireEvent.change(box, { target: { value: 'Write a long essay about the internet.' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    expect(await screen.findByRole('button', { name: 'Stop' })).toBeTruthy()
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Stop' }))
    })

    expect(await screen.findByText(/Answer stopped/)).toBeTruthy()
    expect(box.value).toBe('Write a long essay about the internet.')
  })

  it('keeps the composer usable and states the knowledge limit', async () => {
    renderAssistant()
    expect(await screen.findByText(/No live web search is used/)).toBeTruthy()
    expect(screen.queryByText('Live sources')).toBeNull()
  })

  it('explains a paused provider instead of pretending to answer', async () => {
    api.get.mockImplementation(async (path) => {
      if (path === '/assistant/status') {
        return {
          ...STATUS,
          available: false,
          provider: 'none',
          model: null,
          provider_allowed: false,
          notice: 'The AI provider is paused while its terms are reviewed for LinkGuard audience.',
        }
      }
      throw new Error('not found')
    })
    renderAssistant()
    expect(await screen.findByText(/paused while its terms are reviewed/)).toBeTruthy()
    expect(screen.getByLabelText('Message LinkGuard Assistant').disabled).toBe(true)
  })
})

describe('Markdown code blocks', () => {
  it('renders fenced code with a language label and a copy control', async () => {
    api.post.mockResolvedValue(
      reply({ reply: 'Example:\n\n```js\nconst answer = 42\n```\n\nThat is all.' }),
    )
    const { container } = renderAssistant()
    const box = screen.getByLabelText('Message LinkGuard Assistant')
    fireEvent.change(box, { target: { value: 'Show me JavaScript.' } })
    fireEvent.keyDown(box, { key: 'Enter' })

    await waitFor(() => expect(container.querySelector('pre')).toBeTruthy())
    expect(container.querySelector('pre').textContent).toContain('const answer = 42')
    expect(screen.getByText('javascript')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Copy code' })).toBeTruthy()
  })
})
