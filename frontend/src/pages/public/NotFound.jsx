import { Link } from 'react-router-dom'
import { Compass } from 'lucide-react'
import { Button } from '../../components/ui'
import Logo from '../../components/Logo'

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-ink-950 px-4 py-16 text-center">
      <Logo />
      <span className="mt-8 inline-flex h-12 w-12 items-center justify-center rounded-full bg-white/[0.08] text-slate-600">
        <Compass className="h-6 w-6" aria-hidden="true" />
      </span>
      <p className="mt-4 font-mono text-sm text-slate-500">404</p>
      <h1 className="mt-1 text-2xl font-semibold text-slate-800">This page could not be found</h1>
      <p className="mt-2 max-w-md text-sm text-slate-600">
        The address may be mistyped, or the page may have moved. Nothing has gone wrong with your account.
      </p>
      <div className="mt-6 flex flex-wrap justify-center gap-2">
        <Button as={Link} to="/">Back to the homepage</Button>
        <Button as={Link} to="/app/dashboard" variant="secondary">Open dashboard</Button>
      </div>
    </div>
  )
}
