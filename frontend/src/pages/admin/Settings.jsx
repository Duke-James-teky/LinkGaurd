import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Settings as SettingsIcon } from 'lucide-react'
import { api } from '../../lib/api'
import { Alert, Badge, Button, Card, EmptyState, Input, LoadingBlock, SectionHeading } from '../../components/ui'
import { formatDateTime } from '../../lib/format'
import { useConfig } from '../../context/ConfigContext'
import { useToast } from '../../context/ToastContext'

export default function AdminSettings() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const { config } = useConfig()
  const [values, setValues] = useState({})

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'settings'],
    queryFn: () => api.get('/admin/settings'),
  })

  useEffect(() => {
    if (Array.isArray(data)) {
      setValues(Object.fromEntries(data.map((item) => [item.key, item.value])))
    }
  }, [data])

  const save = useMutation({
    mutationFn: ({ key, value }) => api.patch(`/admin/settings/${encodeURIComponent(key)}`, { value }),
    onSuccess: (updated) => {
      toast.success(`${updated.key} updated.`)
      queryClient.invalidateQueries({ queryKey: ['admin', 'settings'] })
    },
    onError: (err) => toast.error(err.message || 'The setting could not be saved.'),
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Settings"
        description="Database-backed runtime settings. Deployment secrets such as API keys and the OPay account are managed through environment variables, not here."
      />

      <Alert tone="info" title="Where each setting lives">
        SMTP credentials, scanning API keys, the OPay account number and account name, and the WhatsApp support number
        are read from the server environment. Changing them here is not supported; update the deployment environment
        and restart the API.
      </Alert>

      {isLoading ? <LoadingBlock label="Loading settings…" rows={3} /> : null}
      {isError ? <Alert tone="danger" title="Settings could not be loaded">{error?.message}</Alert> : null}

      {!isLoading && Array.isArray(data) && data.length === 0 ? (
        <EmptyState
          icon={SettingsIcon}
          title="No editable settings"
          description="This deployment has no database-backed settings yet. Environment configuration still applies."
        />
      ) : null}

      {Array.isArray(data) && data.length ? (
        <div className="space-y-3">
          {data.map((setting) => (
            <Card key={setting.key}>
              <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
                <div className="min-w-0 flex-1">
                  <label htmlFor={`setting-${setting.key}`} className="mb-1 block font-mono text-xs font-medium text-slate-700">
                    {setting.key}
                  </label>
                  <Input
                    id={`setting-${setting.key}`}
                    value={values[setting.key] ?? ''}
                    onChange={(event) =>
                      setValues((current) => ({ ...current, [setting.key]: event.target.value }))
                    }
                    maxLength={5000}
                  />
                  <p className="mt-1 text-[11px] text-slate-500">
                    Last updated {formatDateTime(setting.updated_at)}
                  </p>
                </div>
                <Button
                  size="sm"
                  loading={save.isPending && save.variables?.key === setting.key}
                  onClick={() => save.mutate({ key: setting.key, value: values[setting.key] ?? '' })}
                  disabled={values[setting.key] === setting.value}
                >
                  Save
                </Button>
              </div>
            </Card>
          ))}
        </div>
      ) : null}

      <Card>
        <h2 className="text-sm font-semibold text-slate-800">Deployment information</h2>
        <dl className="mt-2 grid gap-2 text-sm sm:grid-cols-2">
          <div className="flex justify-between gap-3 border-b border-white/[0.07] pb-1.5">
            <dt className="text-slate-500">Environment</dt>
            <dd><Badge tone={config.environment === 'production' ? 'success' : 'warning'}>{config.environment}</Badge></dd>
          </div>
          <div className="flex justify-between gap-3 border-b border-white/[0.07] pb-1.5">
            <dt className="text-slate-500">Version</dt>
            <dd className="font-mono text-xs text-slate-800">{config.version || 'unknown'}</dd>
          </div>
          <div className="flex justify-between gap-3 border-b border-white/[0.07] pb-1.5">
            <dt className="text-slate-500">Premium</dt>
            <dd><Badge tone={config.premium_enabled ? 'success' : 'neutral'}>{config.premium_enabled ? 'Enabled' : 'Disabled'}</Badge></dd>
          </div>
          <div className="flex justify-between gap-3 border-b border-white/[0.07] pb-1.5">
            <dt className="text-slate-500">Threat feeds</dt>
            <dd className="text-right text-xs text-slate-800">
              {config.threat_intel_providers?.length ? config.threat_intel_providers.join(', ') : 'None configured'}
            </dd>
          </div>
          <div className="flex justify-between gap-3 border-b border-white/[0.07] pb-1.5">
            <dt className="text-slate-500">AI generation</dt>
            <dd><Badge tone={config.ai_enabled ? 'success' : 'neutral'}>{config.ai_enabled ? 'Available' : 'Not configured'}</Badge></dd>
          </div>
          <div className="flex justify-between gap-3 border-b border-white/[0.07] pb-1.5">
            <dt className="text-slate-500">Trial length</dt>
            <dd className="text-slate-800">{config.trial_days} days</dd>
          </div>
        </dl>
      </Card>
    </div>
  )
}
