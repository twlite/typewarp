import { BASE_PATH } from "@/packs"
import { Button } from "@/components/ui/button"
import { TypewarpIcon } from "@/components/TypewarpIcon"

export function SiteHeader() {
  return (
    <header className="mx-auto flex w-full max-w-6xl items-center justify-between gap-4 px-5 py-5 sm:px-8">
      <a
        href={`${BASE_PATH}/`}
        className="flex items-center gap-2 text-lg font-semibold tracking-tight"
      >
        <TypewarpIcon className="size-7 shrink-0" />
        Typewarp
      </a>
      <nav className="flex items-center gap-1 sm:gap-2">
        <Button variant="ghost" size="sm" asChild>
          <a href="https://github.com/twlite/typewarp" target="_blank" rel="noreferrer">
            GitHub
          </a>
        </Button>
        <Button size="sm" className="rounded-full px-3" asChild>
          <a href={`${BASE_PATH}/use/`}>Use font</a>
        </Button>
      </nav>
    </header>
  )
}
