import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, CheckCircle2, XCircle } from 'lucide-react'
import { api } from '../../lib/api'
import {
  Alert,
  Badge,
  Button,
  Card,
  LoadingBlock,
  ProgressBar,
  SectionHeading,
} from '../../components/ui'
import { useToast } from '../../context/ToastContext'

export default function QuizPlay() {
  const { quizId } = useParams()
  const toast = useToast()
  const queryClient = useQueryClient()
  const [index, setIndex] = useState(0)
  const [initialized, setInitialized] = useState(false)
  const [selected, setSelected] = useState([])
  const [answerResult, setAnswerResult] = useState(null)
  const [result, setResult] = useState(null)
  const startedAt = useRef(Date.now())

  const { data: quiz, isLoading, isError, error } = useQuery({
    queryKey: ['quiz', quizId],
    queryFn: () => api.get(`/quizzes/${quizId}`),
  })

  useEffect(() => {
    if (quiz && !initialized) {
      const next = Math.min(quiz.answered_count || 0, Math.max((quiz.questions?.length || 1) - 1, 0))
      setIndex(next)
      setInitialized(true)
    }
  }, [quiz, initialized])

  useEffect(() => {
    startedAt.current = Date.now()
    setSelected([])
    setAnswerResult(null)
  }, [index])

  const answer = useMutation({
    mutationFn: (payload) => api.post(`/quizzes/${quizId}/answers`, payload),
    onSuccess: (data) => {
      setAnswerResult(data)
      queryClient.invalidateQueries({ queryKey: ['quiz', quizId] })
    },
    onError: (err) => toast.error(err.message || 'The answer could not be submitted.'),
  })

  const complete = useMutation({
    mutationFn: () => api.post(`/quizzes/${quizId}/complete`),
    onSuccess: (data) => {
      setResult(data)
      queryClient.invalidateQueries({ queryKey: ['quizzes'] })
      queryClient.invalidateQueries({ queryKey: ['users', 'me', 'stats'] })
      window.scrollTo(0, 0)
    },
    onError: (err) => toast.error(err.message || 'The quiz could not be completed.'),
  })

  if (isLoading) return <LoadingBlock label="Loading quiz…" rows={5} />

  if (isError || !quiz) {
    return (
      <div className="space-y-3">
        <Alert tone="danger" title="Quiz unavailable">{error?.message || 'This quiz could not be loaded.'}</Alert>
        <Button as={Link} to="/app/quizzes" variant="secondary">Back to quizzes</Button>
      </div>
    )
  }

  if (result) {
    return (
      <div className="space-y-5">
        <SectionHeading eyebrow="Quiz complete" title="Your result" />
        <Card>
          <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-center">
            <div className="flex h-28 w-28 shrink-0 flex-col items-center justify-center rounded-full border-8 border-accent-400/25 bg-accent-400/[0.08]">
              <span className="text-3xl font-semibold text-slate-100">{Math.round(result.score)}%</span>
              <span className="text-[11px] uppercase tracking-wide text-slate-500">score</span>
            </div>
            <div>
              <p className="text-lg font-semibold text-slate-100">
                {result.correct_count} of {result.question_count} correct
              </p>
              <p className="mt-1 text-sm text-slate-300">{result.recommendation}</p>
              <p className="mt-1 text-xs text-slate-500">Completed in {result.duration_seconds}s</p>
            </div>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <Button as={Link} to="/app/quizzes" size="sm">Back to quizzes</Button>
            <Button as={Link} to="/app/dashboard" variant="secondary" size="sm">Dashboard</Button>
          </div>
        </Card>

        <div className="space-y-3">
          <h2 className="text-sm font-semibold text-slate-100">Review</h2>
          {result.questions.map((question, questionIndex) => (
            <Card key={question.question_id}>
              <div className="flex items-start gap-3">
                {question.is_correct ? (
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" aria-hidden="true" />
                ) : (
                  <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" aria-hidden="true" />
                )}
                <div className="min-w-0">
                  <p className="text-sm font-medium text-slate-100">
                    {questionIndex + 1}. {question.text}
                  </p>
                  <ul className="mt-2 space-y-1.5">
                    {question.options.map((option) => {
                      const wasSelected = question.selected_option_ids.includes(option.id)
                      return (
                        <li
                          key={option.id}
                          className={`rounded-lg border px-3 py-2 text-xs leading-5 ${
                            option.is_correct
                              ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                              : wasSelected
                                ? 'border-danger bg-red-50 text-red-900'
                                : 'border-edge text-slate-300'
                          }`}
                        >
                          {option.text}
                          {option.is_correct ? ' — correct answer' : wasSelected ? ' — your answer' : ''}
                        </li>
                      )
                    })}
                  </ul>
                  {question.explanation ? (
                    <p className="mt-2 text-xs leading-5 text-slate-300">{question.explanation}</p>
                  ) : null}
                </div>
              </div>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  if (quiz.status === 'COMPLETED') {
    return (
      <div className="space-y-3">
        <Alert tone="info" title="This quiz is already complete">
          Results for earlier attempts are listed on the quizzes page. Start a new quiz to try again.
        </Alert>
        <Button as={Link} to="/app/quizzes">Back to quizzes</Button>
      </div>
    )
  }

  const questions = quiz.questions || []
  const question = questions[index]
  if (!question) {
    return <Alert tone="warning">This quiz has no available questions.</Alert>
  }

  const isLast = index >= questions.length - 1
  const isMulti = question.question_type === 'multi'
  const canSubmit = selected.length > 0 && !answerResult

  const toggleOption = (optionId) => {
    if (answerResult) return
    setSelected((current) => {
      if (isMulti) {
        return current.includes(optionId)
          ? current.filter((id) => id !== optionId)
          : [...current, optionId]
      }
      return [optionId]
    })
  }

  const submitAnswer = () => {
    if (!canSubmit) return
    answer.mutate({
      question_id: question.id,
      option_ids: selected,
      time_spent_ms: Math.min(Date.now() - startedAt.current, 3_600_000),
    })
  }

  const next = () => {
    if (isLast) {
      complete.mutate()
    } else {
      setIndex((value) => value + 1)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center justify-between">
        <Link to="/app/quizzes" className="inline-flex items-center gap-1.5 text-sm text-slate-300 hover:text-slate-100">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Quizzes
        </Link>
        <span className="text-xs text-slate-500">
          Question {index + 1} of {questions.length}
        </span>
      </div>

      <ProgressBar value={index + 1} max={questions.length} label="Quiz progress" />

      <Card>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="accent">{question.category.replaceAll('_', ' ')}</Badge>
          <Badge tone="neutral">{question.difficulty}</Badge>
          <Badge tone="neutral">{isMulti ? 'Select all that apply' : 'Select one'}</Badge>
        </div>
        <h1 className="mt-3 text-lg font-semibold leading-7 text-slate-100">{question.text}</h1>
        {question.hint && !answerResult ? (
          <p className="mt-1.5 text-xs text-slate-500">Hint: {question.hint}</p>
        ) : null}

        <div className="mt-4 space-y-2">
          {question.options.map((option) => {
            const isSelected = selected.includes(option.id)
            const isCorrect = answerResult?.correct_option_ids?.includes(option.id)
            const isWrongSelection = answerResult && isSelected && !isCorrect
            return (
              <label
                key={option.id}
                className={`flex cursor-pointer items-start gap-3 rounded-xl border px-4 py-3 text-sm transition-colors ${
                  isCorrect
                    ? 'border-emerald-300 bg-emerald-50'
                    : isWrongSelection
                      ? 'border-danger bg-red-50'
                      : isSelected
                        ? 'border-accent-400 bg-accent-400/[0.08]'
                        : 'border-edge hover:bg-tint'
                } ${answerResult ? 'cursor-default' : ''}`}
              >
                <input
                  type={isMulti ? 'checkbox' : 'radio'}
                  name={`question-${question.id}`}
                  value={option.id}
                  checked={isSelected}
                  onChange={() => toggleOption(option.id)}
                  disabled={Boolean(answerResult)}
                  className="mt-0.5 h-4 w-4 border-edge text-slate-100 focus:ring-accent-400"
                />
                <span className="leading-6 text-slate-100">{option.text}</span>
              </label>
            )
          })}
        </div>

        {answerResult ? (
          <div
            className={`mt-4 rounded-xl border p-4 text-sm ${
              answerResult.is_correct
                ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                : 'border-danger bg-red-50 text-red-900'
            }`}
            role="status"
          >
            <p className="font-semibold">
              {answerResult.is_correct ? 'Correct' : 'Not quite'}
            </p>
            <p className="mt-1 leading-6">{answerResult.explanation}</p>
          </div>
        ) : null}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs text-slate-500">
            {isMulti ? 'Choose every correct option.' : 'Choose the best answer.'}
          </span>
          {answerResult ? (
            <Button onClick={next} loading={complete.isPending}>
              {isLast ? 'See results' : 'Next question'}
              {!isLast ? <ArrowRight className="h-4 w-4" aria-hidden="true" /> : null}
            </Button>
          ) : (
            <Button onClick={submitAnswer} disabled={!canSubmit} loading={answer.isPending}>
              Submit answer
            </Button>
          )}
        </div>
      </Card>
    </div>
  )
}
