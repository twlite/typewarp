"use client"

import { useSyncExternalStore } from "react"
import { CodeBlock } from "@/components/CodeBlock"
import {
  packImportCss,
  packLinkTag,
  packStyleTag,
  unifiedImportCss,
  unifiedLinkTag,
  type LanguagePack,
} from "@/packs"

function subscribe() {
  return () => {}
}

function usePageOrigin() {
  return useSyncExternalStore(
    subscribe,
    () => window.location.origin,
    () => "",
  )
}

export function UseFontSnippets({ pack }: { pack: LanguagePack }) {
  const origin = usePageOrigin()

  return (
    <>
      <div className="flex flex-col gap-4">
        <div>
          <h3 className="text-2xl font-semibold tracking-tight">CSS @import</h3>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Import the unified Typewarp stylesheet, then set{" "}
            <code className="font-mono text-foreground">--font-typewarp</code> to
            the selected language family. The URL uses the current page origin.
          </p>
        </div>
        <CodeBlock
          filename="typewarp.css"
          language="css"
          code={unifiedImportCss(pack, origin)}
        />
      </div>

      <div className="flex flex-col gap-4">
        <div>
          <h3 className="text-2xl font-semibold tracking-tight">HTML &lt;link&gt;</h3>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Load the same unified stylesheet from the document head.
          </p>
        </div>
        <CodeBlock
          filename="index.html"
          language="html"
          code={unifiedLinkTag(origin)}
        />
      </div>

      <div className="flex flex-col gap-4">
        <div>
          <h3 className="text-2xl font-semibold tracking-tight">
            Language pack stylesheet
          </h3>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Import only the selected pack when you do not need the other
            families.
          </p>
        </div>
        <CodeBlock
          filename={`${pack.id}.css`}
          language="css"
          code={packImportCss(pack, origin)}
        />
        <CodeBlock
          filename="index.html"
          language="html"
          code={packLinkTag(pack, origin)}
        />
      </div>

      <div className="flex flex-col gap-4">
        <div>
          <h3 className="text-2xl font-semibold tracking-tight">HTML &lt;style&gt;</h3>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
            Paste this block into the document head when you want the selected
            pack face inline. Font file URLs also use the current page origin.
          </p>
        </div>
        <CodeBlock
          filename="index.html"
          language="html"
          code={packStyleTag(pack, origin)}
        />
      </div>
    </>
  )
}
