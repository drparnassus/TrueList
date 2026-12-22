import { useEffect, useMemo, useState } from 'react'
import { downloadTrustedCsv } from './api'
import {
  IconExport,
  IconHistory,
  IconHome,
  IconMark,
  IconReport,
  IconReview,
} from './icons'
import { HistoryScreen } from './screens/HistoryScreen'
import { ImportScreen } from './screens/ImportScreen'
import { PropertiesScreen } from './screens/PropertiesScreen'
import { ReviewScreen } from './screens/ReviewScreen'
import { Banner, Button } from './ui'

type Route =
  | { name: 'import' }
  | { name: 'review'; itemId?: string }
  | { name: 'properties'; propertyId?: string }
  | { name: 'history'; importId?: string }

function parseHash(hash: string): Route {
  const path = hash.replace(/^#/, '') || '/'
  const parts = path.split('/').filter(Boolean)
  if (parts[0] === 'review') {
    return { name: 'review', itemId: parts[1] }
  }
  if (parts[0] === 'properties') {
    return { name: 'properties', propertyId: parts[1] }
  }
  if (parts[0] === 'history') {
    return { name: 'history', importId: parts[1] }
  }
  return { name: 'import' }
}

function toHash(route: Route): string {
  if (route.name === 'review') {
    return route.itemId ? `#/review/${route.itemId}` : '#/review'
  }
  if (route.name === 'properties') {
    return route.propertyId ? `#/properties/${route.propertyId}` : '#/properties'
  }
  if (route.name === 'history') {
    return route.importId ? `#/history/${route.importId}` : '#/history'
  }
  return '#/'
}

const NAV = [
  { name: 'import' as const, label: 'Import', icon: IconReport },
  { name: 'review' as const, label: 'Review', icon: IconReview },
  { name: 'properties' as const, label: 'Properties', icon: IconHome },
  { name: 'history' as const, label: 'History', icon: IconHistory },
]

function App() {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash))
  const [exportError, setExportError] = useState<string | null>(null)
  const [exporting, setExporting] = useState(false)

  useEffect(() => {
    const onHash = () => setRoute(parseHash(window.location.hash))
    window.addEventListener('hashchange', onHash)
    if (!window.location.hash) {
      window.location.hash = '#/'
    }
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  function go(next: Route) {
    window.location.hash = toHash(next)
    setRoute(next)
  }

  async function onExport() {
    setExporting(true)
    setExportError(null)
    try {
      await downloadTrustedCsv()
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'Export failed.')
    } finally {
      setExporting(false)
    }
  }

  const screen = useMemo(() => {
    if (route.name === 'review') {
      return (
        <ReviewScreen
          selectedId={route.itemId}
          onSelect={(id) => go({ name: 'review', itemId: id })}
        />
      )
    }
    if (route.name === 'properties') {
      return (
        <PropertiesScreen
          propertyId={route.propertyId}
          onOpen={(id) => go({ name: 'properties', propertyId: id })}
          onBack={() => go({ name: 'properties' })}
        />
      )
    }
    if (route.name === 'history') {
      return (
        <HistoryScreen
          importId={route.importId}
          onOpen={(id) => go({ name: 'history', importId: id })}
          onBack={() => go({ name: 'history' })}
        />
      )
    }
    return (
      <ImportScreen
        onOpenReview={() => go({ name: 'review' })}
        onOpenHistory={(id) => go({ name: 'history', importId: id })}
      />
    )
  }, [route])

  return (
    <div className="min-h-svh bg-stone-100 text-stone-900">
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-800 text-white">
              <IconMark className="h-5 w-5" />
            </span>
            <div>
              <p className="text-lg font-semibold tracking-tight">TrueList</p>
              <p className="text-sm text-stone-600">Property-data desk</p>
            </div>
          </div>
          <Button type="button" tone="secondary" onClick={() => void onExport()} disabled={exporting}>
            <IconExport className="h-4 w-4" />
            {exporting ? 'Exporting…' : 'Export trusted CSV'}
          </Button>
        </div>
        <nav className="mx-auto grid max-w-6xl grid-cols-2 gap-2 px-4 pb-4 sm:grid-cols-4">
          {NAV.map((item) => {
            const active = route.name === item.name
            const Icon = item.icon
            return (
              <button
                key={item.name}
                type="button"
                onClick={() => go({ name: item.name })}
                className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-3 py-2 text-sm font-medium ${
                  active ? 'bg-teal-800 text-white' : 'bg-stone-100 text-stone-800'
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            )
          })}
        </nav>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-5 pb-10">
        {exportError ? (
          <div className="mb-4">
            <Banner tone="error">{exportError}</Banner>
          </div>
        ) : null}
        {screen}
      </main>
    </div>
  )
}

export default App
