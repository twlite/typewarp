"use client"

import { useState } from "react"
import { Download } from "lucide-react"
import { UseFontSnippets } from "@/components/UseFontSnippets"
import { Button } from "@/components/ui/button"
import {
  DEFAULT_PACK,
  LANGUAGE_PACKS,
  fontFileName,
  packById,
} from "@/packs"

export function UseFontClient() {
  const [packId, setPackId] = useState(DEFAULT_PACK.id)
  const pack = packById(packId)

  return (
    <>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-3xl font-semibold tracking-tight">{pack.name}</h2>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">
            Family <code className="font-mono text-foreground">{pack.family}</code>.
            Apply <code className="font-mono text-foreground">.font-typewarp</code>{" "}
            to the text you want rendered in {pack.script}.
          </p>
        </div>
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          Language
          <select
            className="rounded-md bg-transparent font-medium text-foreground outline-none"
            value={pack.id}
            aria-label="Language"
            onChange={(event) => setPackId(event.target.value)}
          >
            {LANGUAGE_PACKS.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="flex flex-wrap gap-3">
        <Button className="rounded-full px-4" asChild>
          <a href={pack.ttf} download={fontFileName(pack.ttf)}>
            <Download />
            Download TTF
          </a>
        </Button>
        <Button variant="outline" className="rounded-full px-4" asChild>
          <a href={pack.woff} download={fontFileName(pack.woff)}>
            <Download />
            Download WOFF
          </a>
        </Button>
      </div>

      <UseFontSnippets pack={pack} />
    </>
  )
}
