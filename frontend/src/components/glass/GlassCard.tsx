import type { HTMLAttributes, ReactNode } from 'react'
import { cn } from '@/lib/cn'

type Variant = 'default' | 'elevated' | 'inset' | 'interactive'
export function GlassCard({
  variant = 'default',
  header,
  footer,
  children,
  className,
  ...props
}: HTMLAttributes<HTMLDivElement> & { variant?: Variant; header?: ReactNode; footer?: ReactNode }) {
  return (
    <section
      className={cn(
        'glass rounded-card',
        variant === 'elevated' && 'glass-elevated',
        variant === 'inset' && 'glass-inset',
        variant === 'interactive' && 'glass-interactive',
        className,
      )}
      {...props}
    >
      {header && <div className="border-b border-line/10 px-4 py-3">{header}</div>}
      <div className={header || footer ? 'p-4' : undefined}>{children}</div>
      {footer && <div className="border-t border-line/10 px-4 py-3">{footer}</div>}
    </section>
  )
}
