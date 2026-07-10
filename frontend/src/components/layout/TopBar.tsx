import React from 'react'
import { Bell, Moon, Sun } from 'lucide-react'
import { Button } from '@/components/ui/button'

interface TopBarProps {
  isDark: boolean
  onToggleDark: () => void
}

export function TopBar({ isDark, onToggleDark }: TopBarProps) {
  return (
    <header className="sticky top-0 z-10 flex h-16 items-center justify-between border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 px-6">
      <div className="flex-1">
        <h1 className="text-lg font-semibold text-foreground">Intelligent Customer Intelligence Platform</h1>
      </div>
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" onClick={onToggleDark} title={isDark ? 'Light mode' : 'Dark mode'}>
          {isDark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
        </Button>
        <Button variant="ghost" size="icon">
          <Bell className="h-5 w-5" />
        </Button>
      </div>
    </header>
  )
}
