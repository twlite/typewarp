import type { Metadata } from "next"
import { SiteHeader } from "@/components/SiteHeader"
import { UseFontClient } from "@/components/UseFontClient"
import { LANGUAGE_PACKS, UNIFIED_CSS, fontFileName } from "@/packs"

export const metadata: Metadata = {
  title: "Use Typewarp fonts",
  description:
    "Load Typewarp with the unified stylesheet, import one language pack, or download TTF and WOFF files.",
}

export default function UseFontPage() {
  return (
    <div className="min-h-svh bg-background text-foreground">
      <SiteHeader />
      <main className="mx-auto flex w-full max-w-6xl flex-col gap-10 px-5 pb-16 sm:px-8">
        <section className="max-w-2xl">
          <h1 className="text-5xl leading-[0.95] font-semibold tracking-tight sm:text-6xl">
            Use font
          </h1>
          <p className="mt-5 max-w-xl text-lg leading-7 text-muted-foreground">
            Load Typewarp with <code className="font-mono text-foreground">typewarp.css</code>,
            which declares every registered language pack family. Import a
            language-specific stylesheet when you only need one pack. The page
            JavaScript does not convert the typed characters.
          </p>
        </section>

        <section className="flex flex-col gap-8">
          <UseFontClient />
        </section>

        <section className="flex flex-col gap-4">
          <h2 className="text-3xl font-semibold tracking-tight">Language packs</h2>
          <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
            Nepali, Japanese, and Korean packs use the same stylesheet and
            download layout.
          </p>
          <ul className="flex flex-col gap-3 text-sm leading-6">
            <li>
              Unified stylesheet:{" "}
              <a className="underline underline-offset-4" href={UNIFIED_CSS}>
                {UNIFIED_CSS}
              </a>
            </li>
            {LANGUAGE_PACKS.map((pack) => (
              <li key={pack.id}>
                {pack.name} ({pack.script}): family {pack.family}.{" "}
                <a className="underline underline-offset-4" href={pack.css}>
                  {pack.css}
                </a>
                {", "}
                <a className="underline underline-offset-4" href={pack.ttf} download={fontFileName(pack.ttf)}>
                  {fontFileName(pack.ttf)}
                </a>
                {", "}
                <a className="underline underline-offset-4" href={pack.woff} download={fontFileName(pack.woff)}>
                  {fontFileName(pack.woff)}
                </a>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </div>
  )
}
