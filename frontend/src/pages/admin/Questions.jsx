import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ClipboardList,
  Download,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react'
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
  Pagination,
  SectionHeading,
  Select,
  Textarea,
} from '../../components/ui'
import { QUESTION_STATUSES } from '../../lib/constants'
import { formatDate } from '../../lib/format'
import { useConfig } from '../../context/ConfigContext'
import { useToast } from '../../context/ToastContext'

const STATUS_TONES = {
  DRAFT: 'neutral',
  PENDING_REVIEW: 'warning',
  PUBLISHED: 'success',
  ARCHIVED: 'danger',
}

const EMPTY_QUESTION = {
  category: '',
  text: '',
  question_type: 'single',
  difficulty: 'beginner',
  explanation: '',
  hint: '',
  tags: '',
  status: 'DRAFT',
  options: [
    { text: '', is_correct: true },
    { text: '', is_correct: false },
    { text: '', is_correct: false },
    { text: '', is_correct: false },
  ],
}

function blankQuestion() {
  return { ...EMPTY_QUESTION, options: EMPTY_QUESTION.options.map((option) => ({ ...option })) }
}

export default function AdminQuestions() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const { config } = useConfig()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [editor, setEditor] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [importOpen, setImportOpen] = useState(false)
  const [generateOpen, setGenerateOpen] = useState(false)
  const [preview, setPreview] = useState(null)
  const [importStatus, setImportStatus] = useState('PENDING_REVIEW')

  const params = new URLSearchParams({ page: String(page), page_size: '20' })
  if (status) params.set('status', status)
  if (category) params.set('category', category)
  if (difficulty) params.set('difficulty', difficulty)
  if (term) params.set('search', term)

  const { data: categories } = useQuery({
    queryKey: ['admin', 'education', 'categories'],
    queryFn: () => api.get('/admin/education/categories'),
  })

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'questions', page, status, category, difficulty, term],
    queryFn: () => api.get(`/admin/questions?${params.toString()}`),
    keepPreviousData: true,
  })

  const { data: analytics } = useQuery({
    queryKey: ['admin', 'questions', 'analytics'],
    queryFn: () => api.get('/admin/questions/analytics'),
  })

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['admin', 'questions'] })
    queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
  }

  const review = useMutation({
    mutationFn: ({ id, action }) => api.post(`/admin/questions/${id}/review?action=${action}`, { note: null }),
    onSuccess: (updated) => {
      toast.success(`Question ${updated.status.toLowerCase().replaceAll('_', ' ')}.`)
      refresh()
    },
    onError: (err) => toast.error(err.message || 'The review action failed.'),
  })

  const remove = useMutation({
    mutationFn: (id) => api.delete(`/admin/questions/${id}`),
    onSuccess: () => {
      toast.success('Question deleted.')
      setDeleteTarget(null)
      refresh()
    },
    onError: (err) => toast.error(err.message || 'The question could not be deleted.'),
  })

  const previewImport = useMutation({
    mutationFn: (file) => {
      const form = new FormData()
      form.append('file', file)
      return api.upload('/admin/questions/import/preview', form)
    },
    onSuccess: (result) => setPreview(result),
    onError: (err) => toast.error(err.message || 'The file could not be read.'),
  })

  const commitImport = useMutation({
    mutationFn: () => api.post('/admin/questions/import', { status: importStatus, rows: preview.valid_rows }),
    onSuccess: (result) => {
      toast.success(`${result.imported} questions imported, ${result.skipped} skipped.`)
      setPreview(null)
      setImportOpen(false)
      refresh()
    },
    onError: (err) => toast.error(err.message || 'The import could not be completed.'),
  })

  const downloadTemplate = async () => {
    try {
      const response = await api.raw('/admin/questions/import/template')
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = 'linkguard-question-import-template.csv'
      document.body.appendChild(anchor)
      anchor.click()
      anchor.remove()
      setTimeout(() => URL.revokeObjectURL(url), 3000)
    } catch (err) {
      toast.error(err.message || 'The template could not be downloaded.')
    }
  }

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Question bank"
        description="Create, review and publish quiz questions. Generated and imported questions stay in review until approved."
        action={
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" onClick={() => setImportOpen(true)}>
              <Upload className="h-4 w-4" aria-hidden="true" />
              Import
            </Button>
            <Button size="sm" variant="secondary" onClick={() => setGenerateOpen(true)}>
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Generate
            </Button>
            <Button size="sm" onClick={() => setEditor({ question: null })}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              New question
            </Button>
          </div>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <p className="text-xs uppercase tracking-wide text-slate-500">Total questions</p>
          <p className="mt-1 text-2xl font-semibold text-slate-800">{analytics?.total_questions ?? '—'}</p>
          <p className="text-xs text-slate-500">{analytics?.published_questions ?? 0} published</p>
        </Card>
        <Card>
          <p className="text-xs uppercase tracking-wide text-slate-500">Pending review</p>
          <p className="mt-1 text-2xl font-semibold text-amber-700">{analytics?.pending_review ?? '—'}</p>
          <p className="text-xs text-slate-500">Generated/imported drafts</p>
        </Card>
        <Card>
          <p className="text-xs uppercase tracking-wide text-slate-500">Overall accuracy</p>
          <p className="mt-1 text-2xl font-semibold text-slate-800">
            {analytics ? `${Math.round(analytics.overall_accuracy)}%` : '—'}
          </p>
          <p className="text-xs text-slate-500">{analytics?.total_attempts ?? 0} answers recorded</p>
        </Card>
        <Card>
          <p className="text-xs uppercase tracking-wide text-slate-500">Avg response time</p>
          <p className="mt-1 text-2xl font-semibold text-slate-800">
            {analytics ? `${(analytics.average_response_ms / 1000).toFixed(1)}s` : '—'}
          </p>
          <p className="text-xs text-slate-500">Across answered questions</p>
        </Card>
      </div>

      <form
        onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
        className="flex flex-col gap-2 lg:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search question text"
            aria-label="Search questions"
            className="pl-9"
          />
        </div>
        <Select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1) }} aria-label="Status" className="lg:w-44">
          <option value="">All statuses</option>
          {QUESTION_STATUSES.map((value) => (
            <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>
          ))}
        </Select>
        <Select value={category} onChange={(event) => { setCategory(event.target.value); setPage(1) }} aria-label="Category" className="lg:w-48">
          <option value="">All categories</option>
          {(categories || []).map((item) => (
            <option key={item.slug} value={item.slug}>{item.name}</option>
          ))}
        </Select>
        <Select value={difficulty} onChange={(event) => { setDifficulty(event.target.value); setPage(1) }} aria-label="Difficulty" className="lg:w-36">
          <option value="">All levels</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </Select>
        <Button type="submit" variant="secondary">Search</Button>
      </form>

      {isLoading ? <LoadingBlock label="Loading questions…" rows={5} /> : null}
      {isError ? <Alert tone="danger" title="Questions could not be loaded">{error?.message}</Alert> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState icon={ClipboardList} title="No questions match" description="Change the filters, or add a new question." />
      ) : null}

      {data?.items?.length ? (
        <>
          <div className="space-y-2">
            {data.items.map((question) => (
              <Card key={question.id} className="p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={STATUS_TONES[question.status] || 'neutral'}>
                    {question.status.replaceAll('_', ' ')}
                  </Badge>
                  <Badge tone="neutral">{question.category_name || question.category}</Badge>
                  <Badge tone="neutral">{question.question_type}</Badge>
                  <Badge tone="neutral">{question.difficulty}</Badge>
                  <Badge tone="info">{question.origin}</Badge>
                  {question.times_answered ? (
                    <span className="text-xs text-slate-500">
                      {Math.round(question.accuracy)}% accuracy · {question.times_answered} answers
                    </span>
                  ) : null}
                  <span className="ml-auto text-xs text-slate-400">{formatDate(question.created_at)}</span>
                </div>
                <p className="mt-2 text-sm font-medium leading-6 text-slate-800">{question.text}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Button size="sm" variant="secondary" onClick={() => setEditor({ question })}>
                    <Pencil className="h-4 w-4" aria-hidden="true" />
                    Edit
                  </Button>
                  {question.status === 'DRAFT' || question.status === 'PENDING_REVIEW' ? (
                    <Button
                      size="sm"
                      onClick={() => review.mutate({ id: question.id, action: 'approve' })}
                      loading={review.isPending && review.variables?.id === question.id}
                    >
                      Approve & publish
                    </Button>
                  ) : null}
                  {question.status === 'DRAFT' ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => review.mutate({ id: question.id, action: 'submit' })}
                    >
                      Submit for review
                    </Button>
                  ) : null}
                  {question.status === 'PUBLISHED' ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => review.mutate({ id: question.id, action: 'archive' })}
                    >
                      Archive
                    </Button>
                  ) : null}
                  {question.status === 'ARCHIVED' ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => review.mutate({ id: question.id, action: 'publish' })}
                    >
                      Republish
                    </Button>
                  ) : null}
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-red-700 hover:bg-red-50"
                    onClick={() => setDeleteTarget(question)}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </Button>
                </div>
              </Card>
            ))}
          </div>
          <Pagination page={page} pages={data.pagination?.pages || 1} onChange={setPage} />
        </>
      ) : null}

      {analytics?.most_missed?.length ? (
        <Card>
          <h2 className="text-sm font-semibold text-slate-800">Most missed questions</h2>
          <ul className="mt-2 divide-y divide-white/[0.07] text-sm">
            {analytics.most_missed.map((item) => (
              <li key={item.question_id} className="flex items-center justify-between gap-4 py-2">
                <span className="line-clamp-2 text-slate-700">{item.text}</span>
                <span className="shrink-0 text-xs text-slate-500">
                  {Math.round(item.accuracy)}% · {item.attempts} attempts
                </span>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}

      <QuestionEditor
        editor={editor}
        categories={categories || []}
        onClose={() => setEditor(null)}
        onSaved={() => { setEditor(null); refresh() }}
      />

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete this question?"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={remove.isPending}>
              Cancel
            </Button>
            <Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate(deleteTarget.id)}>
              Delete question
            </Button>
          </>
        }
      >
        <p className="text-sm leading-6 text-slate-600">
          Questions that have already been served may be better archived than deleted. This cannot be undone.
        </p>
      </Modal>

      <Modal
        open={importOpen}
        onClose={() => { setImportOpen(false); setPreview(null) }}
        title="Import questions"
        description="CSV or Excel, up to 2 MB. Nothing is saved until you confirm the preview."
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={downloadTemplate} size="sm">
              <Download className="h-4 w-4" aria-hidden="true" />
              Template
            </Button>
            <Button variant="ghost" onClick={() => { setImportOpen(false); setPreview(null) }} disabled={commitImport.isPending}>
              Cancel
            </Button>
            <Button
              loading={commitImport.isPending}
              disabled={!preview?.valid_rows?.length}
              onClick={() => commitImport.mutate()}
            >
              Import {preview?.valid_rows?.length || 0} rows
            </Button>
          </>
        }
      >
        <Field label="Spreadsheet file" htmlFor="import-file">
          <Input
            id="import-file"
            type="file"
            accept=".csv,.xlsx,.xls,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            onChange={(event) => {
              const file = event.target.files?.[0]
              if (file) previewImport.mutate(file)
            }}
          />
        </Field>
        {previewImport.isPending ? <p className="text-sm text-slate-500">Reading the file…</p> : null}
        {preview ? (
          <div className="space-y-3">
            <div className="flex flex-wrap gap-2 text-xs">
              <Badge tone="neutral">{preview.total_rows} rows</Badge>
              <Badge tone="success">{preview.valid_rows.length} valid</Badge>
              <Badge tone={preview.errors.length ? 'danger' : 'neutral'}>{preview.errors.length} errors</Badge>
              <Badge tone={preview.duplicates.length ? 'warning' : 'neutral'}>
                {preview.duplicates.length} duplicates
              </Badge>
            </div>
            {preview.detected_columns?.length ? (
              <p className="text-xs text-slate-500">
                Detected columns: <span className="font-mono">{preview.detected_columns.join(', ')}</span>
              </p>
            ) : null}
            {preview.errors.length ? (
              <div className="max-h-40 overflow-y-auto rounded-lg border border-danger bg-red-50 p-3 text-xs text-red-800">
                {preview.errors.slice(0, 20).map((row, index) => (
                  <p key={index}>Row {row.row ?? index + 1}: {row.error || JSON.stringify(row)}</p>
                ))}
              </div>
            ) : null}
            <Field label="Import as" htmlFor="import-status">
              <Select id="import-status" value={importStatus} onChange={(event) => setImportStatus(event.target.value)}>
                <option value="PENDING_REVIEW">Pending review (recommended)</option>
                <option value="DRAFT">Draft</option>
                <option value="PUBLISHED">Published (publishes immediately)</option>
              </Select>
            </Field>
          </div>
        ) : null}
      </Modal>

      <GeneratorModal
        open={generateOpen}
        onClose={() => setGenerateOpen(false)}
        categories={categories || []}
        aiEnabled={config.ai_enabled}
        onGenerated={refresh}
      />
    </div>
  )
}

function QuestionEditor({ editor, categories, onClose, onSaved }) {
  const toast = useToast()
  const [form, setForm] = useState(blankQuestion())
  const [error, setError] = useState('')
  const question = editor?.question

  useEffect(() => {
    if (!editor) return
    if (question) {
      setForm({
        category: question.category,
        text: question.text,
        question_type: question.question_type,
        difficulty: question.difficulty,
        explanation: question.explanation || '',
        hint: question.hint || '',
        tags: (question.tags || []).join(', '),
        status: question.status,
        options: (question.options || []).map((option) => ({ text: option.text, is_correct: option.is_correct })),
      })
    } else {
      setForm(blankQuestion())
    }
    setError('')
  }, [editor, question])

  const save = useMutation({
    mutationFn: (payload) =>
      question ? api.patch(`/admin/questions/${question.id}`, payload) : api.post('/admin/questions', payload),
    onSuccess: () => {
      toast.success(question ? 'Question updated.' : 'Question created.')
      onSaved()
    },
    onError: (err) => setError(err.message || 'The question could not be saved.'),
  })

  if (!editor) return null

  const updateOption = (index, patch) => {
    setForm((current) => ({
      ...current,
      options: current.options.map((option, optionIndex) =>
        optionIndex === index ? { ...option, ...patch } : option,
      ),
    }))
  }

  const selectCorrect = (index) => {
    const isMulti = form.question_type === 'multi'
    setForm((current) => ({
      ...current,
      options: current.options.map((option, optionIndex) => ({
        ...option,
        is_correct: isMulti
          ? optionIndex === index
            ? !option.is_correct
            : option.is_correct
          : optionIndex === index,
      })),
    }))
  }

  const changeType = (value) => {
    setForm((current) => {
      if (value === 'true_false') {
        return {
          ...current,
          question_type: value,
          options: [
            { text: 'True', is_correct: true },
            { text: 'False', is_correct: false },
          ],
        }
      }
      if (current.question_type === 'true_false') {
        return { ...current, question_type: value, options: blankQuestion().options }
      }
      return { ...current, question_type: value }
    })
  }

  const submit = (event) => {
    event.preventDefault()
    setError('')
    if (!form.category) return setError('Choose a category.')
    if (form.text.trim().length < 10) return setError('The question must be at least 10 characters.')
    const options = form.options.map((option) => ({ ...option, text: option.text.trim() }))
    if (options.some((option) => !option.text)) return setError('Every option needs text.')
    if (!options.some((option) => option.is_correct)) return setError('Mark at least one correct option.')
    if (form.question_type !== 'multi' && options.filter((option) => option.is_correct).length !== 1) {
      return setError('Single-answer questions need exactly one correct option.')
    }
    save.mutate({
      category: form.category,
      text: form.text.trim(),
      options,
      question_type: form.question_type,
      difficulty: form.difficulty,
      explanation: form.explanation.trim(),
      hint: form.hint.trim() || null,
      tags: form.tags.split(',').map((tag) => tag.trim()).filter(Boolean).slice(0, 10),
      status: form.status,
    })
  }

  return (
    <Modal
      open={Boolean(editor)}
      onClose={onClose}
      title={question ? 'Edit question' : 'New question'}
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={save.isPending}>Cancel</Button>
          <Button type="submit" form="question-editor-form" loading={save.isPending}>Save question</Button>
        </>
      }
    >
      <form id="question-editor-form" onSubmit={submit}>
        {error ? <Alert tone="danger" className="mb-3">{error}</Alert> : null}
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Category" htmlFor="question-category" required>
            <Select
              id="question-category"
              value={form.category}
              onChange={(event) => setForm((c) => ({ ...c, category: event.target.value }))}
            >
              <option value="">Choose…</option>
              {categories.map((item) => (
                <option key={item.slug} value={item.slug}>{item.name}</option>
              ))}
            </Select>
          </Field>
          <Field label="Type" htmlFor="question-type">
            <Select id="question-type" value={form.question_type} onChange={(event) => changeType(event.target.value)}>
              <option value="single">Single answer</option>
              <option value="multi">Multiple answers</option>
              <option value="true_false">True / false</option>
            </Select>
          </Field>
          <Field label="Difficulty" htmlFor="question-difficulty">
            <Select
              id="question-difficulty"
              value={form.difficulty}
              onChange={(event) => setForm((c) => ({ ...c, difficulty: event.target.value }))}
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </Select>
          </Field>
        </div>

        <Field label="Question" htmlFor="question-text" required>
          <Textarea
            id="question-text"
            value={form.text}
            onChange={(event) => setForm((c) => ({ ...c, text: event.target.value }))}
            rows={3}
            maxLength={1000}
            required
          />
        </Field>

        <fieldset className="mb-4">
          <legend className="field-label">Options and correct answer</legend>
          <div className="space-y-2">
            {form.options.map((option, index) => (
              <div key={index} className="flex items-center gap-2">
                <input
                  type={form.question_type === 'multi' ? 'checkbox' : 'radio'}
                  name="correct-option"
                  checked={option.is_correct}
                  onChange={() => selectCorrect(index)}
                  aria-label={`Mark option ${index + 1} correct`}
                  className="h-4 w-4 border-edge text-slate-800 focus:ring-accent-400"
                />
                <Input
                  value={option.text}
                  onChange={(event) => updateOption(index, { text: event.target.value })}
                  placeholder={`Option ${index + 1}`}
                  maxLength={300}
                  disabled={form.question_type === 'true_false'}
                />
                {form.options.length > 2 && form.question_type !== 'true_false' ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      setForm((current) => ({
                        ...current,
                        options: current.options.filter((_, optionIndex) => optionIndex !== index),
                      }))
                    }
                    aria-label={`Remove option ${index + 1}`}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </Button>
                ) : null}
              </div>
            ))}
          </div>
          {form.options.length < 8 && form.question_type !== 'true_false' ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="mt-2"
              onClick={() =>
                setForm((current) => ({
                  ...current,
                  options: [...current.options, { text: '', is_correct: false }],
                }))
              }
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add option
            </Button>
          ) : null}
        </fieldset>

        <Field label="Explanation" htmlFor="question-explanation" hint="Shown after the user answers.">
          <Textarea
            id="question-explanation"
            value={form.explanation}
            onChange={(event) => setForm((c) => ({ ...c, explanation: event.target.value }))}
            rows={2}
            maxLength={2000}
          />
        </Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Hint" htmlFor="question-hint">
            <Input id="question-hint" value={form.hint} onChange={(event) => setForm((c) => ({ ...c, hint: event.target.value }))} maxLength={500} />
          </Field>
          <Field label="Tags" htmlFor="question-tags" hint="Comma-separated, up to 10.">
            <Input id="question-tags" value={form.tags} onChange={(event) => setForm((c) => ({ ...c, tags: event.target.value }))} />
          </Field>
        </div>
        <Field label="Status" htmlFor="question-status">
          <Select id="question-status" value={form.status} onChange={(event) => setForm((c) => ({ ...c, status: event.target.value }))}>
            <option value="DRAFT">Draft</option>
            <option value="PENDING_REVIEW">Pending review</option>
            <option value="PUBLISHED">Published</option>
            {question?.status === 'ARCHIVED' ? <option value="ARCHIVED">Archived</option> : null}
          </Select>
        </Field>
      </form>
    </Modal>
  )
}

function GeneratorModal({ open, onClose, categories, aiEnabled, onGenerated }) {
  const toast = useToast()
  const [form, setForm] = useState({
    category: '',
    difficulty: 'beginner',
    question_type: 'single',
    count: 5,
    topic: '',
    subcategory: '',
    require_explanation: true,
    require_hint: true,
  })
  const [result, setResult] = useState(null)

  const generate = useMutation({
    mutationFn: (payload) => api.post('/admin/questions/generate', payload),
    onSuccess: (data) => {
      setResult(data)
      toast.success(data.message)
      onGenerated()
    },
    onError: (err) => toast.error(err.message || 'Generation failed.'),
  })

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Generate questions"
      description="Generated questions are saved as pending review. Nothing is published automatically."
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={generate.isPending}>Close</Button>
          <Button type="submit" form="generator-form" loading={generate.isPending} disabled={!aiEnabled}>
            Generate
          </Button>
        </>
      }
    >
      {!aiEnabled ? (
        <Alert tone="warning" className="mb-3" title="AI generation is not configured">
          Set the OpenAI-compatible API key and enable AI generation in the server environment to use this feature.
          Manual creation and CSV import still work.
        </Alert>
      ) : null}
      <form
        id="generator-form"
        onSubmit={(event) => {
          event.preventDefault()
          generate.mutate({ ...form, count: Number(form.count) })
        }}
      >
        <Field label="Category" htmlFor="gen-category" required>
          <Select id="gen-category" value={form.category} onChange={(event) => setForm((c) => ({ ...c, category: event.target.value }))} required>
            <option value="">Choose…</option>
            {categories.map((item) => (
              <option key={item.slug} value={item.slug}>{item.name}</option>
            ))}
          </Select>
        </Field>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Difficulty" htmlFor="gen-difficulty">
            <Select id="gen-difficulty" value={form.difficulty} onChange={(event) => setForm((c) => ({ ...c, difficulty: event.target.value }))}>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </Select>
          </Field>
          <Field label="Type" htmlFor="gen-type">
            <Select id="gen-type" value={form.question_type} onChange={(event) => setForm((c) => ({ ...c, question_type: event.target.value }))}>
              <option value="single">Single answer</option>
              <option value="multi">Multiple answers</option>
              <option value="true_false">True / false</option>
            </Select>
          </Field>
          <Field label="How many?" htmlFor="gen-count">
            <Select id="gen-count" value={form.count} onChange={(event) => setForm((c) => ({ ...c, count: event.target.value }))}>
              {[1, 3, 5, 10, 15].map((value) => (
                <option key={value} value={value}>{value}</option>
              ))}
            </Select>
          </Field>
        </div>
        <Field label="Topic focus" htmlFor="gen-topic">
          <Input id="gen-topic" value={form.topic} onChange={(event) => setForm((c) => ({ ...c, topic: event.target.value }))} maxLength={120} />
        </Field>
        {result ? (
          <Alert tone="success" title={`${result.generated} generated, ${result.saved} saved`}>
            {result.skipped_duplicates} duplicates were skipped. {result.message}
          </Alert>
        ) : null}
      </form>
    </Modal>
  )
}
