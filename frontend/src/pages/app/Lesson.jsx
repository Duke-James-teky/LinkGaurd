import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, CheckCircle2, Clock, Play } from 'lucide-react'
import { api } from '../../lib/api'
import Markdown from '../../components/Markdown'
import YouTubeEmbed from '../../components/YouTubeEmbed'
import { Alert, Badge, Button, Card, EmptyState, LoadingBlock } from '../../components/ui'
import { useToast } from '../../context/ToastContext'

export default function Lesson() {
  const { slug } = useParams()
  const toast = useToast()
  const queryClient = useQueryClient()

  const { data: article, isLoading, isError, error } = useQuery({
    queryKey: ['education', 'article', slug],
    queryFn: () => api.get(`/education/articles/${encodeURIComponent(slug)}`),
  })

  const markRead = useMutation({
    mutationFn: () => api.post(`/education/articles/${encodeURIComponent(slug)}/read`),
    onSuccess: (data) => {
      toast.success(data.message || 'Lesson marked complete.')
      queryClient.invalidateQueries({ queryKey: ['education'] })
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'stats'] })
    },
    onError: (err) => toast.error(err.message || 'Progress could not be saved.'),
  })

  if (isLoading) return <LoadingBlock label="Loading lesson…" rows={6} />

  if (isError || !article) {
    return (
      <EmptyState
        icon={BookOpenIcon}
        title="Lesson not found"
        description={error?.message || 'This lesson may have been unpublished.'}
        action={<Button as={Link} to="/app/learn">Back to Learn Center</Button>}
      />
    )
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Link to="/app/learn" className="inline-flex items-center gap-1.5 text-sm text-slate-300 hover:text-slate-100">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Learn Center
      </Link>

      <header>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="accent">{article.category_name}</Badge>
          <Badge tone="neutral">{article.difficulty}</Badge>
          <span className="inline-flex items-center gap-1 text-xs text-slate-500">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            {article.reading_minutes} min read
          </span>
          {article.is_read ? <Badge tone="success" icon={CheckCircle2}>Completed</Badge> : null}
        </div>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-slate-100 sm:text-3xl">{article.title}</h1>
        <p className="mt-2 text-sm leading-7 text-slate-300">{article.summary}</p>
      </header>

      <article className="surface p-5 sm:p-7">
        <Markdown content={article.content} />
      </article>

      {article.videos?.length ? (
        <section aria-labelledby="lesson-videos">
          <h2
            id="lesson-videos"
            className="flex items-center gap-2 text-base font-semibold text-slate-100"
          >
            <Play className="h-4 w-4 text-accent-300" aria-hidden="true" />
            Watch this lesson
          </h2>
          <div className="mt-2 space-y-4">
            {article.videos.map((video) => (
              <YouTubeEmbed key={video.id} video={video} />
            ))}
          </div>
        </section>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2">
        {article.warning_signs?.length ? (
          <Card>
            <h2 className="text-sm font-semibold text-red-700">Warning signs</h2>
            <ul className="mt-2 space-y-2 text-sm leading-6 text-slate-200">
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
            <ul className="mt-2 space-y-2 text-sm leading-6 text-slate-200">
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
        <Card className="border-accent-400/25 bg-accent-400/[0.08]">
          <h2 className="text-sm font-semibold text-slate-100">Key takeaways</h2>
          <ul className="mt-2 space-y-1.5 text-sm leading-6 text-slate-200">
            {article.key_takeaways.map((item, index) => (
              <li key={index} className="flex gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-accent-400" aria-hidden="true" />
                {item}
              </li>
            ))}
          </ul>
        </Card>
      ) : null}

      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">Finished this lesson?</h2>
            <p className="mt-1 text-xs text-slate-500">
              Marking it complete updates your progress and streak, then try the related quiz.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              onClick={() => markRead.mutate()}
              loading={markRead.isPending}
              variant={article.is_read ? 'secondary' : 'primary'}
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              {article.is_read ? 'Completed' : 'Mark as complete'}
            </Button>
            <Button as={Link} to="/app/quizzes" size="sm" variant="secondary">
              Take a quiz
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>
        </div>
      </Card>

      {article.related?.length ? (
        <section>
          <h2 className="text-base font-semibold text-slate-100">Related lessons</h2>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {article.related.map((item) => (
              <Link
                key={item.id}
                to={`/app/learn/${item.slug}`}
                className="rounded-xl border border-edge bg-tint p-4 hover:border-accent-300"
              >
                <p className="text-xs text-slate-500">{item.category_name}</p>
                <p className="mt-1 text-sm font-medium text-slate-100">{item.title}</p>
              </Link>
            ))}
          </div>
        </section>
      ) : null}

      <Alert tone="info">
        Lesson content is educational. If you already interacted with a suspicious link and entered credentials, change
        that password immediately and enable two-factor authentication where available.
      </Alert>
    </div>
  )
}

function BookOpenIcon(props) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true" {...props}>
      <path d="M12 6.5C10.5 5 8.5 4.5 6 4.5H4v14h3c2 0 3.5.5 5 2 1.5-1.5 3-2 5-2h3v-14h-2c-2.5 0-4.5.5-6 2z" />
      <path d="M12 6.5v13" />
    </svg>
  )
}
