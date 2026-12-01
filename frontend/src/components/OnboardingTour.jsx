import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import {
  GraduationCap,
  LayoutDashboard,
  ListChecks,
  QrCode,
  Radar,
  ScanSearch,
  ShieldCheck,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { Button, Modal, ProgressBar } from './ui'

const STEPS = [
  {
    icon: ShieldCheck,
    title: 'Welcome to LinkGuard',
    body: 'This short tour shows where everything lives. You can skip it now and restart it any time from your profile.',
  },
  {
    icon: LayoutDashboard,
    title: 'Your dashboard',
    body: 'See your scan totals, learning streak and quiz accuracy at a glance, plus the daily security tip and Threat Watch highlights.',
  },
  {
    icon: ScanSearch,
    title: 'Scan a link',
    body: 'Paste any URL to see a risk score, the indicators behind it, redirects, domain age and threat-intelligence results. Every signed-in scan is saved to your history.',
  },
  {
    icon: QrCode,
    title: 'QR scanner',
    body: 'Upload a QR code image or use your camera where supported. LinkGuard shows the destination before scanning it and never opens the link for you.',
  },
  {
    icon: GraduationCap,
    title: 'Learn Center and quizzes',
    body: 'Work through 23 practical lessons, then test yourself with quizzes. Progress, streaks and accuracy are tracked on your dashboard.',
  },
  {
    icon: Radar,
    title: 'Threat Watch and support',
    body: 'Threat Watch carries reviewed advisories with precautions. If something is wrong with a result, send feedback from the scan or the Support page.',
  },
]

export default function OnboardingTour() {
  const { onboarding, updateOnboarding } = useAuth()
  const [open, setOpen] = useState(false)
  const [step, setStep] = useState(0)

  const total = onboarding?.total_steps || STEPS.length
  const isCompleted = onboarding?.completed
  const isSkipped = onboarding?.skipped
  const savedStep = onboarding?.current_step

  useEffect(() => {
    if (onboarding && !isCompleted && !isSkipped) {
      setStep(Math.min(savedStep || 0, STEPS.length - 1))
      setOpen(true)
    } else {
      setOpen(false)
    }
  }, [onboarding, isCompleted, isSkipped, savedStep])

  const save = useMutation({
    mutationFn: (payload) => api.patch('/users/me/onboarding', payload),
    onSuccess: (data) => {
      updateOnboarding(data)
    },
  })

  const advance = (next) => {
    save.mutate({ current_step: next })
    setStep(next)
  }

  const finish = () => {
    save.mutate({ current_step: total, completed: true })
    setOpen(false)
  }

  const skip = () => {
    save.mutate({ current_step: step, skipped: true, completed: true })
    setOpen(false)
  }

  const current = STEPS[step] || STEPS[0]
  const Icon = current.icon
  const isLast = step >= STEPS.length - 1

  return (
    <Modal
      open={open}
      onClose={skip}
      title={current.title}
      description={`Step ${step + 1} of ${STEPS.length}`}
      size="md"
      footer={
        <div className="flex w-full flex-wrap items-center justify-between gap-2">
          <Button variant="ghost" size="sm" onClick={skip} disabled={save.isPending}>
            Skip tour
          </Button>
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => advance(Math.max(step - 1, 0))}
              disabled={step === 0 || save.isPending}
            >
              Back
            </Button>
            {isLast ? (
              <Button size="sm" onClick={finish} loading={save.isPending}>
                Finish
              </Button>
            ) : (
              <Button size="sm" onClick={() => advance(step + 1)} loading={save.isPending}>
                Next
              </Button>
            )}
          </div>
        </div>
      }
    >
      <div className="flex flex-col items-start gap-4 sm:flex-row">
        <span className="inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-accent-400/25 bg-accent-400/10 text-accent-300 shadow-glow-sm">
          <Icon className="h-6 w-6" aria-hidden="true" />
        </span>
        <p className="text-sm leading-6 text-slate-700">{current.body}</p>
      </div>
      <div className="mt-5">
        <ProgressBar value={step + 1} max={STEPS.length} label="Tour progress" />
        <div className="mt-3 flex gap-1.5">
          {STEPS.map((item, index) => (
            <button
              key={item.title}
              type="button"
              aria-label={`Go to step ${index + 1}`}
              aria-current={index === step}
              onClick={() => advance(index)}
              className={`h-1.5 flex-1 rounded-full transition-colors ${
                index <= step ? 'bg-gradient-to-r from-accent-400 to-signal-mint shadow-glow-sm' : 'bg-white/10'
              }`}
            />
          ))}
        </div>
      </div>
    </Modal>
  )
}
