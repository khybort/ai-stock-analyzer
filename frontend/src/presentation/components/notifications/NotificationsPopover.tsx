/**
 * NotificationsPopover — header bell.
 *
 * Pure client-side event log: opens its own WebSocket connection,
 * accumulates the last 50 events (signal_generated, news_signal,
 * stock_update, analysis_complete, notification) received while the
 * session is open, and surfaces them in a popover. No backend table —
 * unread state is per-tab.
 */
import { Fragment, useEffect, useMemo, useRef, useState } from 'react';
import { useRouter } from 'next/router';

import { AuthService } from '@/infrastructure/services/AuthService';
import { Badge, Button, IconButton, MaterialIcon } from '@/design-system';

interface NotificationEntry {
  id: number;
  event: string;
  symbol?: string;
  title: string;
  body?: string;
  receivedAt: number;
}

const MAX_ENTRIES = 50;
const VISIBLE_COUNT = 20;

const authService = new AuthService();

const ICON_FOR_EVENT: Record<string, string> = {
  signal_generated: 'auto_awesome',
  news_signal: 'newspaper',
  price_update: 'trending_up',
  analysis_complete: 'psychology',
  notification: 'campaign',
};

const TONE_FOR_EVENT: Record<string, 'ai' | 'primary' | 'success' | 'danger' | 'neutral'> = {
  signal_generated: 'ai',
  news_signal: 'primary',
  price_update: 'neutral',
  analysis_complete: 'success',
  notification: 'warning' as 'primary',
};

function relativeTime(ts: number): string {
  const diff = (Date.now() - ts) / 1000;
  if (diff < 60) return `${Math.floor(diff)}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

function summarize(raw: any): { title: string; body?: string; symbol?: string } {
  const event = raw?.event || raw?.type || 'event';
  const data = raw?.data ?? raw;
  const symbol = data?.symbol;
  if (event === 'signal_generated') {
    const t = (data?.signal_type ?? 'signal').toString().toUpperCase().replace(/_/g, ' ');
    return {
      title: `${t} · ${symbol ?? '?'}`,
      body: data?.reasoning,
      symbol,
    };
  }
  if (event === 'news_signal') {
    return {
      title: `News · ${symbol ?? '?'}`,
      body: data?.summary,
      symbol,
    };
  }
  if (event === 'price_update') {
    return {
      title: `Price · ${symbol ?? '?'}`,
      body: data?.price != null ? `$${Number(data.price).toFixed(2)}` : undefined,
      symbol,
    };
  }
  if (event === 'analysis_complete') {
    return {
      title: `Analysis ready · ${symbol ?? '?'}`,
      symbol,
    };
  }
  if (event === 'notification') {
    return { title: data?.message ?? 'Notification', body: data?.type };
  }
  return { title: event.replace(/_/g, ' '), body: typeof data === 'string' ? data : undefined };
}

export default function NotificationsPopover() {
  const router = useRouter();
  const [entries, setEntries] = useState<NotificationEntry[]>([]);
  const [open, setOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const counterRef = useRef(0);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  // Open a single WS connection for the lifetime of the popover.
  useEffect(() => {
    let cancelled = false;
    let ws: WebSocket | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = async () => {
      const token = await authService.getAccessToken();
      if (!token || cancelled) return;
      const base =
        process.env.NEXT_PUBLIC_WS_URL ||
        (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/^http/, 'ws');
      try {
        ws = new WebSocket(`${base}/ws?token=${encodeURIComponent(token)}`);
      } catch {
        return;
      }
      ws.onmessage = (ev) => {
        try {
          const raw = JSON.parse(ev.data);
          const evt = raw?.event || raw?.type;
          if (!evt || evt === 'connected' || evt === 'echo') return;
          const { title, body, symbol } = summarize(raw);
          counterRef.current += 1;
          const entry: NotificationEntry = {
            id: counterRef.current,
            event: evt,
            symbol,
            title,
            body,
            receivedAt: Date.now(),
          };
          setEntries((prev) => [entry, ...prev].slice(0, MAX_ENTRIES));
          setUnread((n) => Math.min(n + 1, 99));
        } catch {
          // ignore malformed messages
        }
      };
      ws.onclose = () => {
        if (cancelled) return;
        retryTimer = setTimeout(connect, 5000);
      };
      ws.onerror = () => {
        // surface nothing — onclose handles reconnect
      };
    };
    connect();

    return () => {
      cancelled = true;
      if (retryTimer) clearTimeout(retryTimer);
      ws?.close();
    };
  }, []);

  // Close on outside click.
  useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', onClick);
    return () => document.removeEventListener('mousedown', onClick);
  }, [open]);

  // Hide unread badge whenever the popover is opened.
  useEffect(() => {
    if (open && unread > 0) setUnread(0);
  }, [open, unread]);

  const visible = useMemo(() => entries.slice(0, VISIBLE_COUNT), [entries]);

  return (
    <div className="relative" ref={popoverRef}>
      <button
        type="button"
        aria-label="Notifications"
        onClick={() => setOpen((v) => !v)}
        className="relative inline-flex items-center justify-center rounded-full w-9 h-9 hover:bg-surface-container-high text-on-surface"
      >
        <MaterialIcon name="notifications" size={20} />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-error text-on-error text-[10px] font-bold flex items-center justify-center">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-[360px] z-50 bg-surface-container-high border border-outline-variant rounded-xl shadow-modal overflow-hidden">
          <header className="flex items-center justify-between px-md py-sm border-b border-outline-variant">
            <div>
              <p className="text-headline-sm text-on-surface">Notifications</p>
              <p className="text-label-md text-on-surface-variant">
                Live session feed — {entries.length} event{entries.length === 1 ? '' : 's'}
              </p>
            </div>
            {entries.length > 0 && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setEntries([]);
                  setUnread(0);
                }}
              >
                Clear
              </Button>
            )}
          </header>

          {visible.length === 0 ? (
            <div className="p-md text-body-sm text-on-surface-variant text-center">
              No events yet — signals and news will appear here as they happen.
            </div>
          ) : (
            <ul className="max-h-[420px] overflow-y-auto divide-y divide-outline-variant/40">
              {visible.map((entry) => {
                const icon = ICON_FOR_EVENT[entry.event] || 'campaign';
                const tone = TONE_FOR_EVENT[entry.event] || 'neutral';
                const clickable = Boolean(entry.symbol);
                const Row: any = clickable ? 'button' : 'div';
                const rowProps: any = clickable
                  ? {
                      type: 'button',
                      onClick: () => {
                        router.push(`/stocks/${entry.symbol}`);
                        setOpen(false);
                      },
                      className:
                        'flex items-start gap-3 px-md py-sm hover:bg-surface-container-highest w-full text-left',
                    }
                  : {
                      className: 'flex items-start gap-3 px-md py-sm w-full text-left',
                    };
                return (
                  <li key={entry.id}>
                    <Row {...rowProps}>
                      <span className="mt-0.5">
                        <Badge tone={tone} filled icon={icon}>
                          {entry.event.replace(/_/g, ' ').toUpperCase()}
                        </Badge>
                      </span>
                      <div className="flex-1 min-w-0">
                        <p className="text-body-sm text-on-surface font-medium line-clamp-1">
                          {entry.title}
                        </p>
                        {entry.body && (
                          <p className="text-label-md text-on-surface-variant line-clamp-2 mt-0.5">
                            {entry.body}
                          </p>
                        )}
                        <p className="text-label-md text-on-surface-variant mt-1">
                          {relativeTime(entry.receivedAt)}
                        </p>
                      </div>
                    </Row>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

// Re-export the underlying IconButton so MainLayout / NavShell can fall
// back to the visual-only version when the popover isn't wired in yet.
// (Currently unused; export kept for future opt-in scenarios.)
export const NotificationsBellOnly = () => (
  <IconButton icon="notifications" label="Notifications" size="sm" />
);

export { Fragment as _NotificationsFragment };
