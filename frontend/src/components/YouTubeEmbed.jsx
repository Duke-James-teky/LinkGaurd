import { useState } from 'react'
import { ExternalLink, Play } from 'lucide-react'

/**
 * Responsive YouTube player for curated lesson videos.
 *
 * The video stays on YouTube. LinkGuard loads the official privacy-enhanced
 * embed only after the learner presses play, so no YouTube cookies are set just
 * by opening a lesson. If the video is private or removed, YouTube shows its own
 * message and the original link stays available below the player.
 */
export default function YouTubeEmbed({ video }) {
  const [playing, setPlaying] = useState(false)
  const [thumbnailUnavailable, setThumbnailUnavailable] = useState(false)
  if (!video) return null

  const src = `${video.embed_url}?autoplay=1&rel=0&modestbranding=1`
  const thumbnailUrl = `https://i.ytimg.com/vi/${video.youtube_id}/hqdefault.jpg`

  return (
    <figure className="overflow-hidden rounded-2xl border border-line bg-ink-950">
      <div className="relative aspect-video w-full bg-ink-900">
        {playing ? (
          <iframe
            src={src}
            title={`${video.title} — ${video.channel}`}
            className="absolute inset-0 h-full w-full"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
            allowFullScreen
            referrerPolicy="strict-origin-when-cross-origin"
          />
        ) : (
          <button
            type="button"
            onClick={() => setPlaying(true)}
            className="group absolute inset-0 flex flex-col items-center justify-center gap-3 overflow-hidden bg-[radial-gradient(ellipse_at_center,rgba(34,211,238,0.16),transparent_65%)] text-center"
            aria-label={`Play video: ${video.title}`}
          >
            {!thumbnailUnavailable ? (
              <img
                src={thumbnailUrl}
                alt=""
                loading="lazy"
                decoding="async"
                referrerPolicy="strict-origin-when-cross-origin"
                onError={() => setThumbnailUnavailable(true)}
                className="absolute inset-0 h-full w-full object-cover opacity-50 transition-transform duration-200 group-hover:scale-105"
              />
            ) : null}
            <span className="absolute inset-0 bg-ink-950/55" aria-hidden="true" />
            <span className="relative z-10 inline-flex h-16 w-16 items-center justify-center rounded-full border border-accent-400/40 bg-accent-400/20 text-accent-100 shadow-glow-sm transition-transform duration-200 group-hover:scale-105">
              <Play className="ml-1 h-6 w-6" aria-hidden="true" />
            </span>
            <span className="max-w-md px-4 text-sm font-medium text-slate-100">{video.title}</span>
            <span className="inline-flex items-center gap-1 text-xs text-slate-400">Watch this lesson</span>
          </button>
        )}
      </div>
      <figcaption className="flex flex-col gap-2 border-t border-line p-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <p className="text-sm font-medium text-slate-100">{video.title}</p>
          <p className="mt-0.5 text-xs text-slate-500">
            {video.channel}
            {video.topic ? ` · ${video.topic}` : ''}
            {video.duration_label ? ` · ${video.duration_label}` : ''}
          </p>
          {video.description ? (
            <p className="mt-2 max-w-2xl text-xs leading-5 text-slate-400">{video.description}</p>
          ) : null}
        </div>
        <a
          href={video.watch_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-accent-300 underline decoration-accent-400/40 underline-offset-4 hover:text-accent-200"
        >
          Watch on YouTube
          <ExternalLink className="h-3 w-3" aria-hidden="true" />
        </a>
      </figcaption>
    </figure>
  )
}
