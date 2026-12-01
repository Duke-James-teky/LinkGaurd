import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, BookOpen, Clock, Search } from 'lucide-react'
import Markdown from '../../components/Markdown'
import { Alert, Badge, Button, Card, EmptyState, Input, LoadingBlock, Pagination, Select } from '../../components/ui'
import { api } from '../../lib/api'
import { useAuth } from '../../context/AuthContext'

function ArticleDetail({ slug }) {
  const { data: article, isLoading, isError, error } = useQuery({
    queryKey: ['public', 'article', slug],
    queryFn: () => api.get(`/public/education/articles/${encodeURIComponent(slug)}`),
  })

  if (isLoading) return <div className="container-page py-12"><LoadingBlock label="Loading lesson…" /></div>
  if (isError || !article) {
    return (
      <div className="container-page py-12">
        <EmptyState
          icon={BookOpen}
          title="Lesson not found"
          description={error?.message || 'This lesson may have been moved or unpublished.'}
          action={<Button as={Link} to="/education">Back to all lessons</Button>}
        />
      </div>
    )
  }

  return (
    <div className="container-page max-w-4xl py-10 sm:py-14">
      <Link to="/education" className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-800">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        All lessons
      </Link>

      <header className="mt-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="accent">{article.category_name}</Badge>
          <Badge tone="neutral">{article.difficulty}</Badge>
          <span className="inline-flex items-center gap-1 text-xs text-slate-500">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            {article.reading_minutes} min read
          </span>
        </div>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-slate-800 sm:text-3xl">{article.title}</h1>
        <p className="mt-3 text-base leading-7 text-slate-600">{article.summary}</p>
      </header>

      <article className="surface mt-6 p-5 sm:p-8">
        <Markdown content={article.content} />
      </article>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {article.warning_signs?.length ? (
          <Card>
            <h2 className="text-sm font-semibold text-red-700">Warning signs</h2>
            <ul className="mt-2 space-y-2 text-sm leading-6 text-slate-700">
              {article.warning_signs.map((item, index) => (
                <li key={index} className="flex gap-2">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-red-400" aria-hidden="true" />
                  {item}
                </li>
              ))}
            </ul>
          </Card>
        ) : null}
        {article.prevention_tips?.length ? (
          <Card>
            <h2 className="text-sm font-semibold text-emerald-700">Prevention tips</h2>
            <ul className="mt-2 space-y-2 text-sm leading-6 text-slate-700">
              {article.prevention_tips.map((item, index) => (
                <li key={index} className="flex gap-2">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" aria-hidden="true" />
                  {item}
                </li>
              ))}
            </ul>
          </Card>
        ) : null}
      </div>

      {article.key_takeaways?.length ? (
        <Card className="mt-4 border-accent-200 bg-accent-50/60">
          <h2 className="text-sm font-semibold text-slate-800">Key takeaways</h2>
          <ul className="mt-2 space-y-1.5 text-sm leading-6 text-slate-700">
            {article.key_takeaways.map((item, index) => (
              <li key={index} className="flex gap-2">
                <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-500" aria-hidden="true" />
                {item}
              </li>
            ))}
          </ul>
        </Card>
      ) : null}

      <div className="mt-6 rounded-2xl bg-navy-800 p-5 text-white sm:p-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-semibold">Track your learning progress</h2>
            <p className="mt-1 text-sm text-slate-300">
              Create a free account to mark lessons complete, build a streak and unlock quizzes.
            </p>
          </div>
          <Button as={Link} to="/register" variant="accent" size="sm" className="shrink-0">
            Create free account
          </Button>
        </div>
      </div>

      {article.related?.length ? (
        <section className="mt-8">
          <h2 className="text-base font-semibold text-slate-800">Related lessons</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {article.related.map((item) => (
              <Link
                key={item.id}
                to={`/education/${item.slug}`}
                className="rounded-xl border border-edge bg-white/[0.045] p-4 hover:border-accent-300"
              >
                <p className="text-xs text-slate-500">{item.category_name}</p>
                <p className="mt-1 text-sm font-medium text-slate-800">{item.title}</p>
              </Link>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  )
}

export default function Education() {
  const { slug } = useParams()
  if (slug) return <ArticleDetail slug={slug} />
  return <EducationList />
}

function EducationList() {
  const { session } = useAuth()
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [page, setPage] = useState(1)

  const { data: categories } = useQuery({
    queryKey: ['public', 'education', 'categories'],
    queryFn: () => api.get('/public/education/categories'),
  })

  const queryParams = new URLSearchParams({ page: String(page), page_size: '9' })
  if (category) queryParams.set('category', category)
  if (difficulty) queryParams.set('difficulty', difficulty)
  if (term) queryParams.set('search', term)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['public', 'education', 'articles', page, category, difficulty, term],
    queryFn: () => api.get(`/public/education/articles?${queryParams.toString()}`),
  })

  const resetFilters = () => {
    setCategory('')
    setDifficulty('')
    setSearch('')
    setTerm('')
    setPage(1)
  }

  const submitSearch = (event) => {
    event.preventDefault()
    setPage(1)
    setTerm(search.trim())
  }

  return (
    <div>
      <section className="border-b border-line bg-white/[0.045]">
        <div className="container-page py-12 sm:py-16">
          <p className="text-xs font-semibold uppercase tracking-widest text-accent-700">Learn Center</p>
          <h1 className="mt-2 max-w-3xl text-3xl font-semibold tracking-tight text-slate-800 sm:text-4xl">
            Short lessons for safer decisions online
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-600 sm:text-base">
            Practical explanations of phishing, social engineering, passwords and safe browsing. Lessons are free to
            read; sign in to track progress and take quizzes.
          </p>
          {!session ? (
            <div className="mt-5 flex flex-wrap gap-2">
              <Button as={Link} to="/register" size="sm">
                Create free account
              </Button>
              <Button as={Link} to="/signin" variant="secondary" size="sm">
                Sign in
              </Button>
            </div>
          ) : null}
        </div>
      </section>

      <div className="container-page py-10">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by category">
          <button
            type="button"
            onClick={() => { setCategory(''); setPage(1) }}
            className={`rounded-full border px-3 py-1.5 text-sm font-medium ${
              !category ? 'border-signal-400 bg-signal-500/15 text-signal-100' : 'border-line bg-white/[0.04] text-slate-300 hover:border-accent-300 hover:bg-white/[0.08]'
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
                  : 'border-line bg-white/[0.04] text-slate-300 hover:border-accent-300 hover:bg-white/[0.08]'
              }`}
            >
              {item.name}
              <span className="ml-1.5 text-xs opacity-70">{item.article_count}</span>
            </button>
          ))}
        </div>

        <form onSubmit={submitSearch} className="mt-4 flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search lessons (for example: phishing, OTP, passwords)"
              aria-label="Search lessons"
              className="pl-9"
            />
          </div>
          <Select
            value={difficulty}
            onChange={(event) => { setDifficulty(event.target.value); setPage(1) }}
            aria-label="Filter by difficulty"
            className="sm:w-44"
          >
            <option value="">All levels</option>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </Select>
          <Button type="submit" variant="secondary">Search</Button>
          {category || difficulty || term ? (
            <Button type="button" variant="ghost" onClick={resetFilters}>Reset</Button>
          ) : null}
        </form>

        <div className="mt-6">
          {isLoading ? <LoadingBlock label="Loading lessons…" rows={4} /> : null}
          {isError ? <Alert tone="danger" title="Lessons could not be loaded">{error?.message}</Alert> : null}
          {data && data.items.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title="No lessons match those filters"
              description="Try a different topic or clear the search."
              action={<Button variant="secondary" onClick={resetFilters}>Clear filters</Button>}
            />
          ) : null}

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {(data?.items || []).map((article) => (
              <Link
                key={article.id}
                to={`/education/${article.slug}`}
                className="group flex flex-col rounded-2xl border border-edge bg-white/[0.045] p-5 shadow-card hover:border-accent-300 hover:shadow-panel"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="accent">{article.category_name}</Badge>
                  <Badge tone="neutral">{article.difficulty}</Badge>
                </div>
                <h2 className="mt-3 text-base font-semibold leading-6 text-slate-800 group-hover:text-accent-700">
                  {article.title}
                </h2>
                <p className="mt-2 line-clamp-3 flex-1 text-sm leading-6 text-slate-600">{article.summary}</p>
                <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                    {article.reading_minutes} min
                  </span>
                  <span className="inline-flex items-center gap-1 font-medium text-accent-700">
                    Read lesson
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
            className="mt-6"
          />
        </div>
      </div>
    </div>
  )
}
