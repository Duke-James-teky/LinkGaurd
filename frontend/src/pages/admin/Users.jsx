import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Search, ShieldCheck, UserCog } from 'lucide-react'
import { api } from '../../lib/api'
import { formatDate, timeAgo } from '../../lib/format'
import {
  Alert,
  Badge,
  Button,
  EmptyState,
  Input,
  LoadingBlock,
  Modal,
  Pagination,
  SectionHeading,
  Select,
} from '../../components/ui'
import { useToast } from '../../context/ToastContext'

export default function AdminUsers() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [role, setRole] = useState('')
  const [pending, setPending] = useState(null)

  const params = new URLSearchParams({ page: String(page), page_size: '20' })
  if (term) params.set('search', term)
  if (role) params.set('role', role)

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['admin', 'users', page, term, role],
    queryFn: () => api.get(`/admin/users?${params.toString()}`),
    keepPreviousData: true,
  })

  const update = useMutation({
    mutationFn: ({ id, payload }) => api.patch(`/admin/users/${id}`, payload),
    onSuccess: () => {
      toast.success('User updated.')
      setPending(null)
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] })
      queryClient.invalidateQueries({ queryKey: ['admin', 'overview'] })
    },
    onError: (err) => toast.error(err.message || 'The user could not be updated.'),
  })

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Administration"
        title="Users"
        description="Review accounts, roles and verification status. Every change is written to the audit log."
      />

      <form
        onSubmit={(event) => { event.preventDefault(); setPage(1); setTerm(search.trim()) }}
        className="flex flex-col gap-2 sm:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by name or email"
            aria-label="Search users"
            className="pl-9"
          />
        </div>
        <Select
          value={role}
          onChange={(event) => { setRole(event.target.value); setPage(1) }}
          aria-label="Filter by role"
          className="sm:w-40"
        >
          <option value="">All roles</option>
          <option value="user">Users</option>
          <option value="admin">Administrators</option>
        </Select>
        <Button type="submit" variant="secondary">Search</Button>
      </form>

      {isLoading ? <LoadingBlock label="Loading users…" rows={5} /> : null}
      {isError ? <Alert tone="danger" title="Users could not be loaded">{error?.message}</Alert> : null}
      {!isLoading && data?.items?.length === 0 ? (
        <EmptyState icon={UserCog} title="No users match" description="Try a different search or role filter." />
      ) : null}

      {data?.items?.length ? (
        <>
          <div className="surface overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="table-head">
                <tr>
                  <th className="px-4 py-3 font-medium">User</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Scans</th>
                  <th className="px-4 py-3 font-medium">Joined</th>
                  <th className="px-4 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.07]">
                {data.items.map((user) => (
                  <tr key={user.id} className="hover:bg-white/[0.04]">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-800">{user.full_name}</p>
                      <p className="text-xs text-slate-500">{user.email}</p>
                      <p className="text-[11px] text-slate-400">
                        {user.last_login_at ? `Last login ${timeAgo(user.last_login_at)}` : 'Never signed in'}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={user.role === 'admin' ? 'warning' : 'neutral'}>{user.role}</Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-col gap-1">
                        <Badge tone={user.is_active ? 'success' : 'danger'}>
                          {user.is_active ? 'Active' : 'Disabled'}
                        </Badge>
                        {user.is_email_verified ? (
                          <Badge tone="info" icon={ShieldCheck}>Verified</Badge>
                        ) : (
                          <Badge tone="neutral">Unverified</Badge>
                        )}
                        <span className="text-[11px] text-slate-500">Plan: {user.plan}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{user.scan_count}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">{formatDate(user.created_at)}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap items-center justify-end gap-1">
                        {!user.is_email_verified ? (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() =>
                              setPending({
                                user,
                                payload: { is_email_verified: true },
                                label: 'Mark this email as verified?',
                                detail: `This bypasses the email confirmation flow for ${user.email}.`,
                                confirmText: 'Mark verified',
                              })
                            }
                          >
                            Verify
                          </Button>
                        ) : null}
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() =>
                            setPending({
                              user,
                              payload: { role: user.role === 'admin' ? 'user' : 'admin' },
                              label: user.role === 'admin' ? 'Remove administrator access?' : 'Grant administrator access?',
                              detail:
                                user.role === 'admin'
                                  ? `${user.full_name} will lose access to the admin console.`
                                  : `${user.full_name} will be able to manage users, content and payments.`,
                              confirmText: user.role === 'admin' ? 'Remove admin' : 'Make admin',
                              danger: user.role === 'admin',
                            })
                          }
                        >
                          {user.role === 'admin' ? 'Demote' : 'Promote'}
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          className={user.is_active ? 'text-red-700 hover:bg-red-50' : ''}
                          onClick={() =>
                            setPending({
                              user,
                              payload: { is_active: !user.is_active },
                              label: user.is_active ? 'Disable this account?' : 'Reactivate this account?',
                              detail: user.is_active
                                ? `${user.full_name} will be signed out and unable to sign in.`
                                : `${user.full_name} will be able to sign in again.`,
                              confirmText: user.is_active ? 'Disable account' : 'Reactivate',
                              danger: user.is_active,
                            })
                          }
                        >
                          {user.is_active ? 'Disable' : 'Activate'}
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={page} pages={data.pagination?.pages || 1} onChange={setPage} />
        </>
      ) : null}

      <Modal
        open={Boolean(pending)}
        onClose={() => setPending(null)}
        title={pending?.label || ''}
        description={pending?.user?.email}
        footer={
          <>
            <Button variant="secondary" onClick={() => setPending(null)} disabled={update.isPending}>
              Cancel
            </Button>
            <Button
              variant={pending?.danger ? 'danger' : 'primary'}
              loading={update.isPending}
              onClick={() => pending && update.mutate({ id: pending.user.id, payload: pending.payload })}
            >
              {pending?.confirmText || 'Confirm'}
            </Button>
          </>
        }
      >
        <p className="text-sm leading-6 text-slate-600">{pending?.detail}</p>
      </Modal>
    </div>
  )
}
