import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { BookOpen, Lightbulb, Pencil, Plus, Radar, Tags } from 'lucide-react'
import { api } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  Input,
  LoadingBlock,
  Modal,
  SectionHeading,
  Select,
  Tabs,
  Textarea,
} from '../../components/ui'
import { formatDate } from '../../lib/format'
import { useToast } from '../../context/ToastContext'

const EMPTY_ARTICLE = {
  title: '',
  slug: '',
  category_slug: '',
  summary: '',
  content: '',
  difficulty: 'beginner',
  reading_minutes: 5,
  warning_signs: '',
  prevention_tips: '',
  key_takeaways: '',
  examples: '',
  is_published: true,
}

const EMPTY_THREAT = {
  title: '',
  category: '',
  summary: '',
  content: '',
  severity: 'medium',
  source_name: '',
  source_url: '',
  precautions: '',
  is_published: true,
  is_verified: true,
}

function linesToArray(value) {
  return value
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
}

export default function AdminContent() {
  const [tab, setTab] = useState('articles')
  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Education and Threat Watch"
        description="Publish lessons, security tips and reviewed advisories. Nothing appears publicly until it is published."
      />
      <Tabs
        items={[
          { value: 'articles', label: 'Lessons' },
          { value: 'categories', label: 'Categories' },
          { value: 'tips', label: 'Daily tips' },
          { value: 'threats', label: 'Threat advisories' },
        ]}
        value={tab}
        onChange={setTab}
      />
      {tab === 'articles' ? <ArticlesTab /> : null}
      {tab === 'categories' ? <CategoriesTab /> : null}
      {tab === 'tips' ? <TipsTab /> : null}
      {tab === 'threats' ? <ThreatsTab /> : null}
    </div>
  )
}

function ArticlesTab() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [page, setPage] = useState(1)
  const [editor, setEditor] = useState(null)

  const { data, isLoading } = useQuery({
    queryKey: ['admin', 'articles', page, term],
    queryFn: () =>
      api.get(`/admin/education/articles?page=${page}&page_size=20${term ? `&search=${encodeURIComponent(term)}` : ''}`),
  })

  const { data: categories } = useQuery({
    queryKey: ['admin', 'education', 'categories'],
    queryFn: () => api.get('/admin/education/categories'),
  })

  const [form, setForm] = useState(EMPTY_ARTICLE)
  const [error, setError] = useState('')
  const editing = editor?.article

  const openEditor = (article = null) => {
    setEditor({ article })
    setError('')
    setForm(
      article
        ? {
            title: article.title,
            slug: article.slug,
            category_slug: article.category_slug,
            summary: article.summary,
            content: article.content,
            difficulty: article.difficulty,
            reading_minutes: article.reading_minutes,
            warning_signs: (article.warning_signs || []).join('\n'),
            prevention_tips: (article.prevention_tips || []).join('\n'),
            key_takeaways: (article.key_takeaways || []).join('\n'),
            examples: (article.examples || []).join('\n'),
            is_published: article.is_published,
          }
        : { ...EMPTY_ARTICLE, category_slug: categories?.[0]?.slug || '' },
    )
  }

  const save = useMutation({
    mutationFn: (payload) =>
      editing ? api.patch(`/admin/education/articles/${editing.id}`, payload) : api.post('/admin/education/articles', payload),
    onSuccess: () => {
      toast.success(editing ? 'Lesson updated.' : 'Lesson created.')
      setEditor(null)
      queryClient.invalidateQueries({ queryKey: ['admin', 'articles'] })
      queryClient.invalidateQueries({ queryKey: ['public'] })
      queryClient.invalidateQueries({ queryKey: ['education'] })
    },
    onError: (err) => setError(err.message || 'The lesson could not be saved.'),
  })

  const submit = (event) => {
    event.preventDefault()
    setError('')
    if (!form.category_slug) return setError('Choose a category.')
    if (form.title.trim().length < 4) return setError('The title is too short.')
    if (form.summary.trim().length < 10) return setError('Write a summary of at least 10 characters.')
    if (form.content.trim().length < 50) return setError('Lesson content must be at least 50 characters.')
    save.mutate({
      category_slug: form.category_slug,
      title: form.title.trim(),
      slug: form.slug.trim() || null,
      summary: form.summary.trim(),
      content: form.content,
      difficulty: form.difficulty,
      reading_minutes: Number(form.reading_minutes),
      warning_signs: linesToArray(form.warning_signs),
      prevention_tips: linesToArray(form.prevention_tips),
      key_takeaways: linesToArray(form.key_takeaways),
      examples: linesToArray(form.examples),
      is_published: form.is_published,
    })
  }

  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }))

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row">
        <form
          onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
          className="flex flex-1 gap-2"
        >
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search lessons by title"
            aria-label="Search lessons"
          />
          <Button type="submit" variant="secondary">Search</Button>
        </form>
        <Button onClick={() => openEditor(null)}>
          <Plus className="h-4 w-4" aria-hidden="true" />
          New lesson
        </Button>
      </div>

      {isLoading ? <LoadingBlock label="Loading lessons…" rows={4} /> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState icon={BookOpen} title="No lessons found" description="Create the first lesson or change the search." />
      ) : null}

      <div className="space-y-2">
        {(data?.items || []).map((article) => (
          <Card key={article.id} className="p-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={article.is_published ? 'success' : 'neutral'}>
                {article.is_published ? 'Published' : 'Draft'}
              </Badge>
              <Badge tone="accent">{article.category_name}</Badge>
              <Badge tone="neutral">{article.difficulty}</Badge>
              <span className="text-xs text-slate-500">{article.reading_minutes} min · {article.views} views</span>
              <span className="ml-auto text-xs text-slate-400">{formatDate(article.updated_at)}</span>
            </div>
            <p className="mt-1.5 text-sm font-semibold text-slate-800">{article.title}</p>
            <p className="mt-0.5 line-clamp-2 text-xs text-slate-600">{article.summary}</p>
            <Button size="sm" variant="secondary" className="mt-2" onClick={() => openEditor(article)}>
              <Pencil className="h-4 w-4" aria-hidden="true" />
              Edit lesson
            </Button>
          </Card>
        ))}
      </div>

      {data?.pagination?.pages > 1 ? (
        <div className="flex items-center justify-between">
          <Button variant="secondary" size="sm" onClick={() => setPage((p) => Math.max(p - 1, 1))} disabled={page <= 1}>
            Previous
          </Button>
          <span className="text-xs text-slate-500">Page {page} of {data.pagination.pages}</span>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setPage((p) => Math.min(p + 1, data.pagination.pages))}
            disabled={page >= data.pagination.pages}
          >
            Next
          </Button>
        </div>
      ) : null}

      <Modal
        open={Boolean(editor)}
        onClose={() => setEditor(null)}
        title={editing ? 'Edit lesson' : 'New lesson'}
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setEditor(null)} disabled={save.isPending}>Cancel</Button>
            <Button type="submit" form="article-form" loading={save.isPending}>Save lesson</Button>
          </>
        }
      >
        <form id="article-form" onSubmit={submit}>
          {error ? <Alert tone="danger" className="mb-3">{error}</Alert> : null}
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Title" htmlFor="article-title" required>
              <Input id="article-title" value={form.title} onChange={update('title')} maxLength={200} required />
            </Field>
            <Field label="Slug" htmlFor="article-slug" hint="Leave blank to generate from the title.">
              <Input id="article-slug" value={form.slug} onChange={update('slug')} maxLength={140} />
            </Field>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label="Category" htmlFor="article-category" required>
              <Select id="article-category" value={form.category_slug} onChange={update('category_slug')} required>
                <option value="">Choose…</option>
                {(categories || []).map((item) => (
                  <option key={item.slug} value={item.slug}>{item.name}</option>
                ))}
              </Select>
            </Field>
            <Field label="Difficulty" htmlFor="article-difficulty">
              <Select id="article-difficulty" value={form.difficulty} onChange={update('difficulty')}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </Select>
            </Field>
            <Field label="Reading minutes" htmlFor="article-minutes">
              <Input id="article-minutes" type="number" min={1} max={60} value={form.reading_minutes} onChange={update('reading_minutes')} />
            </Field>
          </div>
          <Field label="Summary" htmlFor="article-summary" required>
            <Textarea id="article-summary" value={form.summary} onChange={update('summary')} rows={2} maxLength={500} required />
          </Field>
          <Field label="Content" htmlFor="article-content" hint="Markdown-style headings and lists are supported." required>
            <Textarea id="article-content" value={form.content} onChange={update('content')} rows={10} required />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Warning signs" htmlFor="article-warnings" hint="One per line.">
              <Textarea id="article-warnings" value={form.warning_signs} onChange={update('warning_signs')} rows={3} />
            </Field>
            <Field label="Prevention tips" htmlFor="article-tips" hint="One per line.">
              <Textarea id="article-tips" value={form.prevention_tips} onChange={update('prevention_tips')} rows={3} />
            </Field>
            <Field label="Key takeaways" htmlFor="article-takeaways" hint="One per line.">
              <Textarea id="article-takeaways" value={form.key_takeaways} onChange={update('key_takeaways')} rows={3} />
            </Field>
            <Field label="Examples" htmlFor="article-examples" hint="One per line.">
              <Textarea id="article-examples" value={form.examples} onChange={update('examples')} rows={3} />
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={form.is_published}
              onChange={(event) => setForm((c) => ({ ...c, is_published: event.target.checked }))}
              className="h-4 w-4 rounded border-edge text-slate-800 focus:ring-accent-400"
            />
            Publish immediately
          </label>
        </form>
      </Modal>
    </div>
  )
}

function CategoriesTab() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['admin', 'education', 'categories'],
    queryFn: () => api.get('/admin/education/categories'),
  })
  const [form, setForm] = useState({ slug: '', name: '', description: '', icon: 'shield', order_index: 0 })

  const create = useMutation({
    mutationFn: (payload) => api.post('/admin/education/categories', payload),
    onSuccess: () => {
      toast.success('Category created.')
      setForm({ slug: '', name: '', description: '', icon: 'shield', order_index: 0 })
      queryClient.invalidateQueries({ queryKey: ['admin', 'education', 'categories'] })
    },
    onError: (err) => toast.error(err.message || 'The category could not be created.'),
  })

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card>
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <Tags className="h-4 w-4 text-accent-700" aria-hidden="true" />
          Existing categories
        </h2>
        {isLoading ? <LoadingBlock label="Loading categories…" rows={3} /> : null}
        <ul className="mt-2 divide-y divide-white/[0.07] text-sm">
          {(data || []).map((item) => (
            <li key={item.id} className="flex items-center justify-between gap-3 py-2">
              <div>
                <p className="font-medium text-slate-800">{item.name}</p>
                <p className="font-mono text-[11px] text-slate-500">{item.slug}</p>
              </div>
              <Badge tone="neutral">{item.article_count} lessons</Badge>
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <h2 className="text-sm font-semibold text-slate-800">New category</h2>
        <form
          className="mt-2"
          onSubmit={(event) => {
            event.preventDefault()
            create.mutate({ ...form, order_index: Number(form.order_index) })
          }}
        >
          <Field label="Name" htmlFor="category-name" required>
            <Input
              id="category-name"
              value={form.name}
              onChange={(event) => setForm((c) => ({ ...c, name: event.target.value }))}
              required
              minLength={2}
            />
          </Field>
          <Field label="Slug" htmlFor="category-slug" hint="Lowercase letters, numbers and hyphens." required>
            <Input
              id="category-slug"
              value={form.slug}
              onChange={(event) => setForm((c) => ({ ...c, slug: event.target.value.toLowerCase() }))}
              required
              pattern="[a-z0-9-]+"
            />
          </Field>
          <Field label="Description" htmlFor="category-description">
            <Textarea
              id="category-description"
              value={form.description}
              onChange={(event) => setForm((c) => ({ ...c, description: event.target.value }))}
              rows={2}
              maxLength={500}
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Icon key" htmlFor="category-icon" hint="For example: shield, lock, mail.">
              <Input id="category-icon" value={form.icon} onChange={(event) => setForm((c) => ({ ...c, icon: event.target.value }))} maxLength={40} />
            </Field>
            <Field label="Order" htmlFor="category-order">
              <Input
                id="category-order"
                type="number"
                value={form.order_index}
                onChange={(event) => setForm((c) => ({ ...c, order_index: event.target.value }))}
              />
            </Field>
          </div>
          <Button type="submit" loading={create.isPending}>Create category</Button>
        </form>
      </Card>
    </div>
  )
}

function TipsTab() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['admin', 'tips'],
    queryFn: () => api.get('/admin/tips?limit=50'),
  })
  const [form, setForm] = useState({ text: '', category: 'general', source: 'LinkGuard', publish_date: '' })

  const create = useMutation({
    mutationFn: (payload) => api.post('/admin/tips', { ...payload, publish_date: payload.publish_date || null }),
    onSuccess: () => {
      toast.success('Tip created.')
      setForm({ text: '', category: 'general', source: 'LinkGuard', publish_date: '' })
      queryClient.invalidateQueries({ queryKey: ['admin', 'tips'] })
      queryClient.invalidateQueries({ queryKey: ['education', 'tip'] })
    },
    onError: (err) => toast.error(err.message || 'The tip could not be created.'),
  })

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card>
        <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <Lightbulb className="h-4 w-4 text-amber-500" aria-hidden="true" />
          Recent tips
        </h2>
        {isLoading ? <LoadingBlock label="Loading tips…" rows={3} /> : null}
        <ul className="mt-2 space-y-2">
          {(data || []).map((tip) => (
            <li key={tip.id} className="rounded-lg border border-line p-3">
              <p className="text-sm leading-6 text-slate-700">{tip.text}</p>
              <p className="mt-1 text-xs text-slate-500">
                {tip.category} · {tip.source} · {formatDate(tip.publish_date)}
                {tip.is_active === false ? ' · inactive' : ''}
              </p>
            </li>
          ))}
        </ul>
      </Card>
      <Card>
        <h2 className="text-sm font-semibold text-slate-800">New daily tip</h2>
        <form
          className="mt-2"
          onSubmit={(event) => {
            event.preventDefault()
            create.mutate(form)
          }}
        >
          <Field label="Tip text" htmlFor="tip-text" required>
            <Textarea
              id="tip-text"
              value={form.text}
              onChange={(event) => setForm((c) => ({ ...c, text: event.target.value }))}
              rows={3}
              maxLength={500}
              required
              minLength={10}
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Category" htmlFor="tip-category">
              <Input id="tip-category" value={form.category} onChange={(event) => setForm((c) => ({ ...c, category: event.target.value }))} maxLength={60} />
            </Field>
            <Field label="Source" htmlFor="tip-source">
              <Input id="tip-source" value={form.source} onChange={(event) => setForm((c) => ({ ...c, source: event.target.value }))} maxLength={120} />
            </Field>
          </div>
          <Field label="Publish date" htmlFor="tip-date" hint="Leave blank to publish today.">
            <Input id="tip-date" type="date" value={form.publish_date} onChange={(event) => setForm((c) => ({ ...c, publish_date: event.target.value }))} />
          </Field>
          <Button type="submit" loading={create.isPending}>Create tip</Button>
        </form>
      </Card>
    </div>
  )
}

function ThreatsTab() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [editor, setEditor] = useState(null)
  const [form, setForm] = useState(EMPTY_THREAT)
  const [error, setError] = useState('')
  const editing = editor?.threat

  const { data, isLoading } = useQuery({
    queryKey: ['admin', 'threats', page],
    queryFn: () => api.get(`/admin/threats?page=${page}&page_size=20`),
  })

  const openEditor = (threat = null) => {
    setEditor({ threat })
    setError('')
    setForm(
      threat
        ? {
            title: threat.title,
            category: threat.category,
            summary: threat.summary,
            content: threat.content,
            severity: threat.severity,
            source_name: threat.source_name,
            source_url: threat.source_url || '',
            precautions: (threat.precautions || []).join('\n'),
            is_published: threat.is_published !== false,
            is_verified: threat.is_verified !== false,
          }
        : { ...EMPTY_THREAT },
    )
  }

  const save = useMutation({
    mutationFn: (payload) =>
      editing ? api.patch(`/admin/threats/${editing.id}`, payload) : api.post('/admin/threats', payload),
    onSuccess: () => {
      toast.success(editing ? 'Advisory updated.' : 'Advisory created.')
      setEditor(null)
      queryClient.invalidateQueries({ queryKey: ['admin', 'threats'] })
      queryClient.invalidateQueries({ queryKey: ['threats'] })
    },
    onError: (err) => setError(err.message || 'The advisory could not be saved.'),
  })

  const submit = (event) => {
    event.preventDefault()
    setError('')
    if (form.title.trim().length < 4) return setError('The title is too short.')
    if (form.summary.trim().length < 10) return setError('Write a summary of at least 10 characters.')
    if (form.source_name.trim().length < 2) return setError('Name the source of this advisory.')
    save.mutate({
      title: form.title.trim(),
      category: form.category.trim(),
      summary: form.summary.trim(),
      content: form.content,
      severity: form.severity,
      source_name: form.source_name.trim(),
      source_url: form.source_url.trim() || null,
      precautions: linesToArray(form.precautions),
      is_published: form.is_published,
      is_verified: form.is_verified,
    })
  }

  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }))

  return (
    <div className="space-y-3">
      <div className="flex justify-end">
        <Button onClick={() => openEditor(null)}>
          <Plus className="h-4 w-4" aria-hidden="true" />
          New advisory
        </Button>
      </div>

      {isLoading ? <LoadingBlock label="Loading advisories…" rows={4} /> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState icon={Radar} title="No advisories yet" description="Add a reviewed advisory with its source and precautions." />
      ) : null}

      <div className="space-y-2">
        {(data?.items || []).map((threat) => (
          <Card key={threat.id} className="p-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={threat.severity === 'critical' ? 'danger' : threat.severity === 'high' ? 'warning' : 'neutral'}>
                {threat.severity}
              </Badge>
              <Badge tone="neutral">{threat.category}</Badge>
              <Badge tone={threat.is_published ? 'success' : 'neutral'}>
                {threat.is_published ? 'Published' : 'Draft'}
              </Badge>
              {threat.is_verified ? <Badge tone="info">Verified</Badge> : <Badge tone="warning">Unverified</Badge>}
              <span className="ml-auto text-xs text-slate-400">{formatDate(threat.published_at)}</span>
            </div>
            <p className="mt-1.5 text-sm font-semibold text-slate-800">{threat.title}</p>
            <p className="mt-0.5 line-clamp-2 text-xs text-slate-600">{threat.summary}</p>
            <p className="mt-1 text-xs text-slate-500">Source: {threat.source_name}</p>
            <Button size="sm" variant="secondary" className="mt-2" onClick={() => openEditor(threat)}>
              <Pencil className="h-4 w-4" aria-hidden="true" />
              Edit advisory
            </Button>
          </Card>
        ))}
      </div>

      {data?.pagination?.pages > 1 ? (
        <div className="flex items-center justify-between">
          <Button variant="secondary" size="sm" onClick={() => setPage((p) => Math.max(p - 1, 1))} disabled={page <= 1}>
            Previous
          </Button>
          <span className="text-xs text-slate-500">Page {page} of {data.pagination.pages}</span>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setPage((p) => Math.min(p + 1, data.pagination.pages))}
            disabled={page >= data.pagination.pages}
          >
            Next
          </Button>
        </div>
      ) : null}

      <Modal
        open={Boolean(editor)}
        onClose={() => setEditor(null)}
        title={editing ? 'Edit advisory' : 'New advisory'}
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setEditor(null)} disabled={save.isPending}>Cancel</Button>
            <Button type="submit" form="threat-form" loading={save.isPending}>Save advisory</Button>
          </>
        }
      >
        <form id="threat-form" onSubmit={submit}>
          {error ? <Alert tone="danger" className="mb-3">{error}</Alert> : null}
          <Field label="Title" htmlFor="threat-title" required>
            <Input id="threat-title" value={form.title} onChange={update('title')} maxLength={220} required />
          </Field>
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label="Category" htmlFor="threat-category" required>
              <Input id="threat-category" value={form.category} onChange={update('category')} maxLength={60} required />
            </Field>
            <Field label="Severity" htmlFor="threat-severity">
              <Select id="threat-severity" value={form.severity} onChange={update('severity')}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </Select>
            </Field>
            <Field label="Source name" htmlFor="threat-source" required>
              <Input id="threat-source" value={form.source_name} onChange={update('source_name')} maxLength={160} required />
            </Field>
          </div>
          <Field label="Source URL" htmlFor="threat-url" hint="Optional. Must start with https:// or http://.">
            <Input id="threat-url" value={form.source_url} onChange={update('source_url')} maxLength={500} />
          </Field>
          <Field label="Summary" htmlFor="threat-summary" required>
            <Textarea id="threat-summary" value={form.summary} onChange={update('summary')} rows={2} maxLength={1000} required />
          </Field>
          <Field label="Content" htmlFor="threat-content">
            <Textarea id="threat-content" value={form.content} onChange={update('content')} rows={6} maxLength={8000} />
          </Field>
          <Field label="Precautions" htmlFor="threat-precautions" hint="One per line.">
            <Textarea id="threat-precautions" value={form.precautions} onChange={update('precautions')} rows={3} />
          </Field>
          <div className="flex flex-wrap gap-4">
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={form.is_published}
                onChange={(event) => setForm((c) => ({ ...c, is_published: event.target.checked }))}
                className="h-4 w-4 rounded border-edge text-slate-800 focus:ring-accent-400"
              />
              Publish
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={form.is_verified}
                onChange={(event) => setForm((c) => ({ ...c, is_verified: event.target.checked }))}
                className="h-4 w-4 rounded border-edge text-slate-800 focus:ring-accent-400"
              />
              Mark as verified
            </label>
          </div>
        </form>
      </Modal>
    </div>
  )
}
