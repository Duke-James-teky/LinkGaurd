import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { CalendarDays, ListChecks, Play, Sparkles, Trophy } from 'lucide-react'
import { api } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Field,
  LoadingBlock,
  Modal,
  SectionHeading,
  Select,
} from '../../components/ui'
import { DIFFICULTIES } from '../../lib/constants'
import { formatDateTime } from '../../lib/format'
import { useToast } from '../../context/ToastContext'

export default function Quizzes() {
  const navigate = useNavigate()
  const toast = useToast()
  const [open, setOpen] = useState(false)
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('mixed')
  const [count, setCount] = useState(10)
  const [mode, setMode] = useState('standard')

  const { data: categories, isLoading: categoriesLoading } = useQuery({
    queryKey: ['quizzes', 'categories'],
    queryFn: () => api.get('/quizzes/categories'),
  })

  const { data: history } = useQuery({
    queryKey: ['quizzes', 'history', 1],
    queryFn: () => api.get('/quizzes/history?page_size=8'),
  })

  const start = useMutation({
    mutationFn: (payload) => api.post('/quizzes', payload),
    onSuccess: (quiz) => {
      setOpen(false)
      navigate(`/app/quizzes/${quiz.id}`)
    },
    onError: (error) => toast.error(error.message || 'The quiz could not be started.'),
  })

  const begin = (event) => {
    event.preventDefault()
    start.mutate({
      category: category || null,
      difficulty,
      count: Number(count),
      mode,
    })
  }

  const openFor = (slug = '', presetMode = 'standard') => {
    setCategory(slug)
    setMode(presetMode)
    setDifficulty('mixed')
    setCount(10)
    setOpen(true)
  }

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Quizzes"
        title="Test what you have learned"
        description="Questions come from a reviewed bank. Choose a topic or take the daily challenge — answers include an explanation."
        action={
          <Button size="sm" onClick={() => openFor('')}>
            <Play className="h-4 w-4" aria-hidden="true" />
            Start a quiz
          </Button>
        }
      />

      <div className="grid gap-3 sm:grid-cols-3">
        <Card className="border-accent-200 bg-accent-50/50">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-accent-800">
            <CalendarDays className="h-3.5 w-3.5" aria-hidden="true" />
            Daily quiz
          </p>
          <p className="mt-1.5 text-sm text-slate-600">A short set to keep the habit going.</p>
          <Button size="sm" className="mt-3" onClick={() => openFor('', 'daily')}>
            Take the daily quiz
          </Button>
        </Card>
        <Card>
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
            <Trophy className="h-3.5 w-3.5" aria-hidden="true" />
            Weekly challenge
          </p>
          <p className="mt-1.5 text-sm text-slate-600">Ten questions across all topics.</p>
          <Button size="sm" variant="secondary" className="mt-3" onClick={() => openFor('', 'weekly')}>
            Start the challenge
          </Button>
        </Card>
        <Card>
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Practice
          </p>
          <p className="mt-1.5 text-sm text-slate-600">Pick a topic and a difficulty that suits you.</p>
          <Button size="sm" variant="secondary" className="mt-3" onClick={() => openFor('')}>
            Custom practice
          </Button>
        </Card>
      </div>

      <section>
        <h2 className="text-sm font-semibold text-slate-800">Topics</h2>
        {categoriesLoading ? <LoadingBlock label="Loading quiz topics…" rows={2} className="mt-2" /> : null}
        <div className="mt-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {(categories || []).map((item) => (
            <Card key={item.slug} className="flex flex-col">
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-800">{item.name}</h3>
                <Badge tone="neutral">{item.question_count} Qs</Badge>
              </div>
              <p className="mt-1 line-clamp-2 flex-1 text-xs leading-5 text-slate-600">{item.description}</p>
              <div className="mt-3 flex items-center justify-between gap-2">
                <span className="text-xs text-slate-500">
                  {item.attempted ? `${Math.round(item.accuracy)}% accuracy` : 'Not attempted'}
                </span>
                <Button size="sm" variant="secondary" onClick={() => openFor(item.slug)} disabled={!item.question_count}>
                  Start
                </Button>
              </div>
            </Card>
          ))}
        </div>
      </section>

      <section>
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-800">Recent attempts</h2>
        </div>
        {history?.items?.length ? (
          <ul className="mt-2 divide-y divide-white/[0.07] rounded-2xl border border-edge bg-white/[0.045]">
            {history.items.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/[0.06] text-xs font-semibold text-slate-800">
                  {Math.round(item.score)}%
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-slate-800">
                    {item.category?.replaceAll('_', ' ') || 'Mixed topics'}
                  </p>
                  <p className="text-xs text-slate-500">
                    {item.difficulty} · {item.correct_count}/{item.question_count} correct ·{' '}
                    {item.completed_at ? formatDateTime(item.completed_at) : 'In progress'}
                  </p>
                </div>
                <Badge tone={item.status === 'COMPLETED' ? 'success' : 'neutral'}>
                  {item.status === 'COMPLETED' ? 'Completed' : item.status.replaceAll('_', ' ')}
                </Badge>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState
            icon={ListChecks}
            title="No quiz attempts yet"
            description="Start with a short practice quiz to see how you do."
            action={<Button size="sm" onClick={() => openFor('')}>Start your first quiz</Button>}
            className="mt-2"
          />
        )}
      </section>

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Set up your quiz"
        description="You can change these options before starting."
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)} disabled={start.isPending}>
              Cancel
            </Button>
            <Button type="submit" form="quiz-setup-form" loading={start.isPending}>
              Start quiz
            </Button>
          </>
        }
      >
        <form id="quiz-setup-form" onSubmit={begin}>
          <Field label="Topic" htmlFor="quiz-category">
            <Select id="quiz-category" value={category} onChange={(event) => setCategory(event.target.value)}>
              <option value="">Mixed — all topics</option>
              {(categories || []).map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name} ({item.question_count} questions)
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Difficulty" htmlFor="quiz-difficulty">
            <Select id="quiz-difficulty" value={difficulty} onChange={(event) => setDifficulty(event.target.value)}>
              {DIFFICULTIES.map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </Select>
          </Field>
          <Field label="Number of questions" htmlFor="quiz-count">
            <Select id="quiz-count" value={count} onChange={(event) => setCount(event.target.value)}>
              <option value={5}>5 questions</option>
              <option value={10}>10 questions</option>
              <option value={15}>15 questions</option>
              <option value={20}>20 questions</option>
            </Select>
          </Field>
          <Field label="Mode" htmlFor="quiz-mode" hint="Daily and weekly modes are labelled in your history.">
            <Select id="quiz-mode" value={mode} onChange={(event) => setMode(event.target.value)}>
              <option value="standard">Practice</option>
              <option value="daily">Daily quiz</option>
              <option value="weekly">Weekly challenge</option>
            </Select>
          </Field>
          {start.isError ? <Alert tone="danger">{start.error?.message}</Alert> : null}
        </form>
      </Modal>
    </div>
  )
}
