import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, BookOpen, CheckCircle2, Clock, Flame, Play, Route, Search } from 'lucide-react'
import { api } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingBlock,
  Pagination,
  ProgressBar,
  SectionHeading,
  Select,
} from '../../components/ui'
import { useAuth } from '../../context/AuthContext'

export default function Learn() {
  const { user } = useAuth()
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [page, setPage] = useState(1)

  const { data: progress } = useQuery({
    queryKey: ['education', 'progress'],
    queryFn: () => api.get('/education/progress'),
  })

  const { data: categories } = useQuery({
    queryKey: ['education', 'categories'],
    queryFn: () => api.get('/education/categories'),
  })

  const { data: paths } = useQuery({
    queryKey: ['education', 'paths'],
    queryFn: () => api.get('/education/paths'),
  })

  const { data: tip } = useQuery({
    queryKey: ['education', 'tip', 'daily'],
    queryFn: () => api.get('/education/tips/daily'),
  })

  const params = new URLSearchParams({ page: String(page), page_size: '50' })
  if (category) params.set('category', category)
  if (difficulty) params.set('difficulty', difficulty)
  if (term) params.set('search', term)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['education', 'articles', page, category, difficulty, term],
    queryFn: () => api.get(`/education/articles?${params.toString()}`),
    keepPreviousData: true,
  })

  const reset = () => {
    setCategory('')
    setDifficulty('')
    setSearch('')
    setTerm('')
    setPage(1)
  }

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Learn Center"
        title={`Keep learning, ${user?.full_name?.split(' ')[0] || 'there'}`}
        description="Short, practical lessons. Mark one complete to build your streak and unlock quiz practice."
      />

      <div className="grid gap-3 sm:grid-cols-3">
        <Card>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Lessons read</p>
          <p className="mt-1 text-2xl font-semibold text-slate-100">{progress?.articles_read ?? 0}</p>
          <ProgressBar value={Math.min((progress?.articles_read ?? 0) * 4, 100)} className="mt-2" />
        </Card>
        <Card>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Current streak</p>
          <p className="mt-1 flex items-center gap-2 text-2xl font-semibold text-slate-100">
            {progress?.streak_days ?? 0}
            <Flame className="h-5 w-5 text-amber-500" aria-hidden="true" />
          </p>
          <p className="mt-1 text-xs text-slate-500">Longest: {progress?.longest_streak ?? 0} days</p>
        </Card>
        <Card>
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Quiz accuracy</p>
          <p className="mt-1 text-2xl font-semibold text-slate-100">{Math.round(progress?.accuracy ?? 0)}%</p>
          <p className="mt-1 text-xs text-slate-500">
            {progress?.questions_answered ?? 0} questions answered
          </p>
        </Card>
      </div>

      {paths?.length ? (
        <section aria-labelledby="learning-paths">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2
              id="learning-paths"
              className="flex items-center gap-2 text-base font-semibold text-slate-100"
            >
              <Route className="h-4 w-4 text-accent-300" aria-hidden="true" />
              Learning paths
            </h2>
            <p className="text-xs text-slate-500">Start at beginner and work upward.</p>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {paths.map((path) => (
              <div
                key={path.slug}
                className="flex flex-col rounded-2xl border border-edge bg-tint p-4"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="neutral">{path.level}</Badge>
                  <span className="text-[11px] text-slate-500">
                    {path.completed_count}/{path.lesson_count} lessons
                  </span>
                </div>
                <h3 className="mt-2 text-sm font-semibold text-slate-100">{path.title}</h3>
                <p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-400">
                  {path.description}
                </p>
                {path.objectives?.length ? (
                  <ul className="mt-2 flex-1 space-y-1 text-[11px] leading-4 text-slate-500">
                    {path.objectives.slice(0, 2).map((objective) => (
                      <li key={objective} className="flex gap-1.5">
                        <span aria-hidden="true">·</span>
                        {objective}
                      </li>
                    ))}
                  </ul>
                ) : null}
                <ProgressBar value={path.percent} className="mt-3" label={`${path.title} progress`} />
                {path.next_lesson ? (
                  <Link
                    to={`/app/learn/${path.next_lesson.slug}`}
                    className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-accent-300 hover:text-accent-200"
                  >
                    {path.completed_count === 0 ? 'Start' : 'Continue'}: {path.next_lesson.title}
                    <ArrowRight className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  </Link>
                ) : (
                  <p className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-emerald-300">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Path complete
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {tip ? (
        <Card className="border-accent-400/25 bg-accent-400/[0.08]">
          <p className="text-xs font-semibold uppercase tracking-wide text-accent-200">Today's tip</p>
          <p className="mt-1.5 text-sm leading-6 text-slate-200">{tip.text}</p>
        </Card>
      ) : null}

      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter lessons by category">
        <button
          type="button"
          onClick={() => { setCategory(''); setPage(1) }}
          className={`rounded-full border px-3 py-1.5 text-sm font-medium ${
            !category ? 'border-signal-400 bg-signal-500/15 text-signal-100' : 'border-line bg-tint text-slate-300 hover:border-accent-300 hover:bg-tint-strong'
          }`}
        >
          All topics
        </button>
        {(categories || []).map((item) => (
          <button
            key={item.slug}
            type="button"
            onClick={() => { setCategory(item.slug); setPage(1) }}
            className={`rounded-full border px-3 py-1.5 text-sm font-medium ${
              category === item.slug
                ? 'border-signal-400 bg-signal-500/15 text-signal-100'
                : 'border-line bg-tint text-slate-300 hover:border-accent-300 hover:bg-tint-strong'
            }`}
          >
            {item.name}
          </button>
        ))}
      </div>

      <form
        onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
        className="flex flex-col gap-2 sm:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search lessons"
            aria-label="Search lessons"
            className="pl-9"
          />
        </div>
        <Select
          value={difficulty}
          onChange={(event) => { setDifficulty(event.target.value); setPage(1) }}
          aria-label="Filter by difficulty"
          className="sm:w-40"
        >
          <option value="">All levels</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </Select>
        <Button type="submit" variant="secondary">Search</Button>
        {category || difficulty || term ? (
          <Button type="button" variant="ghost" onClick={reset}>Reset</Button>
        ) : null}
      </form>

      {isLoading ? <LoadingBlock label="Loading lessons…" rows={4} /> : null}
      {isError ? <Alert tone="danger" title="Lessons could not be loaded">{error?.message}</Alert> : null}

      {!isLoading && data && data.items.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No lessons match those filters"
          description="Try another topic or clear your search."
          action={<Button variant="secondary" onClick={reset}>Clear filters</Button>}
        />
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {(data?.items || []).map((article) => (
          <Link
            key={article.id}
            to={`/app/learn/${article.slug}`}
            className="group flex flex-col rounded-2xl border border-edge bg-tint p-5 shadow-card hover:border-accent-300 hover:shadow-panel"
          >
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="accent">{article.category_name}</Badge>
              <Badge tone="neutral">{article.difficulty}</Badge>
              {article.has_video ? <Badge tone="info" icon={Play}>Video</Badge> : null}
              {article.is_read ? (
                <Badge tone="success" icon={CheckCircle2}>Read</Badge>
              ) : null}
            </div>
            <h2 className="mt-3 text-base font-semibold leading-6 text-slate-100 group-hover:text-accent-300">
              {article.title}
            </h2>
            <p className="mt-2 line-clamp-3 flex-1 text-sm leading-6 text-slate-300">{article.summary}</p>
            <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                {article.reading_minutes} min
              </span>
              <span className="inline-flex items-center gap-1 font-medium text-accent-300">
                {article.is_read ? 'Review' : 'Start lesson'}
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </span>
            </div>
          </Link>
        ))}
      </div>

      <Pagination
        page={page}
        pages={data?.pagination?.pages || 1}
        onChange={(next) => { setPage(next); window.scrollTo(0, 0) }}
      />
    </div>
  )
}
