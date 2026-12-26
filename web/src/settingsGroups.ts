import { ref, type Component } from 'vue'
import { AudioLines, Bot, FileText, Globe, MessageSquare, Music2, Palette, Plug, RefreshCw, Terminal } from 'lucide-vue-next'

export interface SettingsGroupDefinition {
  key: string
  label: string
  icon: Component
}

export const SETTINGS_GROUPS: SettingsGroupDefinition[] = [
  { key: 'web', label: 'Web 配置', icon: Globe },
  { key: 'style', label: '样式', icon: Palette },
  { key: 'backend', label: 'Voice 服务', icon: AudioLines },
  { key: 'authorization', label: '音乐会员登录', icon: Music2 },
  { key: 'teamspeak', label: 'MusicBot 设置', icon: Bot },
  { key: 'serverquery', label: 'ServerQuery 兼容', icon: Terminal },
  { key: 'access', label: '外部 api', icon: Plug },
  { key: 'messages', label: '消息模板', icon: MessageSquare },
  { key: 'logs', label: '日志', icon: FileText },
  { key: 'updates', label: '版本与更新', icon: RefreshCw },
]

const SETTINGS_GROUP_ALIASES: Record<string, string> = {
  description: 'teamspeak',
  voice: 'backend',
}

export function normalizeSettingsGroup(value: unknown): string {
  const raw = typeof value === 'string' ? value : ''
  const key = SETTINGS_GROUP_ALIASES[raw] || raw
  return SETTINGS_GROUPS.some((group) => group.key === key) ? key : 'web'
}

export const activeSettingsGroup = ref('web')
