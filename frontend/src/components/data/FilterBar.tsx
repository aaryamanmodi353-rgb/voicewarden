import { Filter, RotateCcw } from 'lucide-react'
import type { Rule } from '@/api/schemas'
import { useUrlFilters } from '@/hooks/useUrlFilters'
import {
  Button,
  Input,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/primitives'

export function FilterBar({ rules }: { rules: Rule[] }) {
  const { values, setFilter, clear } = useUrlFilters()
  return (
    <div className="glass flex flex-wrap items-center gap-2 rounded-card p-3">
      <span className="mr-1 inline-flex items-center gap-1.5 text-xs font-medium text-muted">
        <Filter size={14} />
        Filters
      </span>
      <Select
        value={values.rule ?? 'all'}
        onValueChange={(value) => setFilter('rule', value === 'all' ? '' : value)}
      >
        <SelectTrigger aria-label="Filter by rule">
          <SelectValue placeholder="All rules" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All rules</SelectItem>
          {rules.map((rule) => (
            <SelectItem key={rule.id} value={rule.id}>
              {rule.id} · {rule.severity}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <Select
        value={values.severity ?? 'all'}
        onValueChange={(value) => setFilter('severity', value === 'all' ? '' : value)}
      >
        <SelectTrigger aria-label="Filter by severity">
          <SelectValue placeholder="All severities" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All severities</SelectItem>
          {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((severity) => (
            <SelectItem key={severity} value={severity}>
              {severity}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <Input
        aria-label="Filter by agent"
        className="w-36"
        placeholder="Agent ID"
        value={values.agent ?? ''}
        onChange={(event) => setFilter('agent', event.target.value)}
      />
      <Input
        aria-label="Filter by campaign"
        className="w-36"
        placeholder="Campaign"
        value={values.campaign ?? ''}
        onChange={(event) => setFilter('campaign', event.target.value)}
      />
      <Input
        aria-label="From date and time"
        type="datetime-local"
        className="w-48"
        value={values.since?.slice(0, 16) ?? ''}
        onChange={(event) =>
          setFilter('since', event.target.value ? new Date(event.target.value).toISOString() : '')
        }
      />
      <Input
        aria-label="Until date and time"
        type="datetime-local"
        className="w-48"
        value={values.until?.slice(0, 16) ?? ''}
        onChange={(event) =>
          setFilter('until', event.target.value ? new Date(event.target.value).toISOString() : '')
        }
      />
      <Button variant="ghost" size="sm" onClick={clear}>
        <RotateCcw size={13} />
        Clear
      </Button>
    </div>
  )
}
