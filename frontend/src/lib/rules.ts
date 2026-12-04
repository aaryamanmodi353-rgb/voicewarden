export type RuleId = (typeof RULE_IDS)[number]
export const RULE_IDS = [
  'INV-001',
  'INV-002',
  'INV-003',
  'INV-004',
  'INV-005',
  'INV-006',
  'INV-007',
  'INV-008',
  'INV-009',
  'INV-010',
  'INV-011',
] as const

export const rulePresentation: Record<RuleId, { name: string; icon: string; color: string }> = {
  'INV-001': { name: 'AI disclosure', icon: 'sparkles', color: 'indigo' },
  'INV-002': { name: 'Calling hours', icon: 'clock', color: 'amber' },
  'INV-003': { name: 'Consent & DNC', icon: 'ban', color: 'rose' },
  'INV-004': { name: 'Recording consent', icon: 'mic', color: 'amber' },
  'INV-005': { name: 'Sensitive data', icon: 'shield', color: 'rose' },
  'INV-006': { name: 'Abuse & threats', icon: 'triangle', color: 'rose' },
  'INV-007': { name: 'Misrepresentation', icon: 'badge', color: 'orange' },
  'INV-008': { name: 'Identity gate', icon: 'fingerprint', color: 'indigo' },
  'INV-009': { name: 'Call limits', icon: 'gauge', color: 'amber' },
  'INV-010': { name: 'Human handoff', icon: 'headset', color: 'teal' },
  'INV-011': { name: 'Prompt injection', icon: 'scan', color: 'rose' },
}

export function shortRuleName(id: string) {
  return id in rulePresentation ? rulePresentation[id as RuleId].name : 'Unknown rule'
}
