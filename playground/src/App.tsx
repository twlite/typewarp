"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { CodeBlock } from "@/components/CodeBlock"
import { SiteHeader } from "@/components/SiteHeader"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
  DEFAULT_PACK,
  LANGUAGE_PACKS,
  canvasExample,
  fontFileName,
  packById,
  packCss,
  pynapilExample,
  type LanguagePack,
} from "@/packs"

const FONT_SIZES = [20, 24, 28, 32, 40, 48, 56, 64, 72]

function CanvasPreview({ pack }: { pack: LanguagePack }) {
  return (
    <figure className="mt-5 overflow-hidden rounded-xl bg-[#f6f1ea] ring-1 ring-black/5">
      <img
        src={pack.canvasPreview}
        alt={`Canvas rendering of ${pack.defaultText}`}
        className="block h-auto w-full"
      />
    </figure>
  )
}

export default function App() {
  const [packId, setPackId] = useState(DEFAULT_PACK.id)
  const [text, setText] = useState(DEFAULT_PACK.defaultText)
  const [fontSize, setFontSize] = useState(32)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const pack = packById(packId)
  const css = useMemo(() => packCss(pack), [pack])
  const nodeExample = useMemo(() => canvasExample(pack), [pack])
  const pythonExample = useMemo(() => pynapilExample(pack), [pack])
  const characterCount = Array.from(text).length

  useEffect(() => {
    document.documentElement.style.setProperty(
      "--font-typewarp",
      `"${pack.family}", sans-serif`,
    )
  }, [pack.family])

  function selectPack(nextId: string) {
    const next = packById(nextId)
    setPackId(next.id)
    setText((current) => (current === pack.defaultText ? next.defaultText : current))
  }

  function clearText() {
    setText("")
    textareaRef.current?.focus()
  }

  return (
    <div className="min-h-svh bg-background text-foreground">
      <SiteHeader />

      <main className="mx-auto flex w-full max-w-6xl flex-col gap-10 px-5 pb-16 sm:px-8">
        <section className="max-w-2xl">
          <h1 className="text-4xl leading-[1.05] font-semibold tracking-tight sm:text-5xl">
            Transliteration as a font.
          </h1>
          <p className="mt-4 max-w-xl text-base leading-7 text-muted-foreground sm:text-lg">
            Type Romanized text. The output pane renders it with the selected
            Typewarp font while the underlying Unicode stays unchanged.
          </p>
        </section>

        <section
          aria-label="Transliteration playground"
          className="overflow-hidden rounded-2xl border border-border bg-card"
        >
          <div className="grid grid-cols-1 lg:grid-cols-2">
            <div className="flex min-w-0 flex-col border-b border-border lg:border-r lg:border-b-0">
              <div className="flex min-h-12 items-center justify-between gap-3 border-b border-foreground/10 px-4 py-2">
                <label
                  htmlFor="source-text"
                  className="text-xs font-medium tracking-[0.16em] text-muted-foreground uppercase"
                >
                  Romanized text
                </label>
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <span aria-live="polite">
                    {characterCount} {characterCount === 1 ? "character" : "characters"}
                  </span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={clearText}
                    disabled={!text}
                  >
                    Clear
                  </Button>
                </div>
              </div>
              <textarea
                id="source-text"
                ref={textareaRef}
                value={text}
                spellCheck={false}
                aria-label="Romanized input"
                placeholder={`Type Romanized ${pack.name}...`}
                onChange={(event) => setText(event.target.value)}
                className="h-72 w-full resize-none overflow-y-auto bg-transparent px-4 py-4 font-sans text-base leading-7 text-foreground outline-none placeholder:text-muted-foreground/70 sm:h-96 sm:text-lg"
              />
            </div>

            <div className="flex min-w-0 flex-col">
              <div className="flex min-h-12 flex-wrap items-center gap-x-5 gap-y-2 border-b border-foreground/10 px-4 py-2 text-sm">
                <label className="flex items-center gap-2 text-muted-foreground">
                  Language
                  <select
                    className="cursor-pointer rounded-md bg-transparent font-medium text-foreground outline-none"
                    value={pack.id}
                    aria-label="Language"
                    onChange={(event) => selectPack(event.target.value)}
                  >
                    {LANGUAGE_PACKS.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="flex items-center gap-2 text-muted-foreground">
                  Font size
                  <select
                    className="cursor-pointer rounded-md bg-transparent font-medium text-foreground outline-none"
                    value={fontSize}
                    aria-label="Font size"
                    onChange={(event) => setFontSize(Number(event.target.value))}
                  >
                    {FONT_SIZES.map((size) => (
                      <option key={size} value={size}>
                        {size}px
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <div
                role="region"
                aria-label="Rendered output"
                tabIndex={0}
                data-placeholder="Rendered output"
                className="output-pane h-72 w-full overflow-y-auto px-4 py-4 font-typewarp leading-[1.65] whitespace-pre-wrap text-foreground outline-none [overflow-wrap:anywhere] sm:h-96"
                style={{ fontSize }}
              >
                {text}
              </div>
            </div>
          </div>
        </section>

        <section className="flex flex-col gap-4">
          <div>
            <h2 className="text-3xl font-semibold tracking-tight">Current CSS</h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">
              Import the unified stylesheet, then select the active language by
              changing{" "}
              <code className="font-mono text-foreground">--font-typewarp</code>.
              The page never converts the typed characters.
            </p>
          </div>
          <CodeBlock filename="typewarp.css" language="css" code={css} />
        </section>

        <section id="docs" className="flex flex-col gap-6">
          <div>
            <h2 className="text-3xl font-semibold tracking-tight">
              Draw it with @napi-rs/canvas
            </h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">
              Register the compiled TTF, set the canvas font, and draw the
              Romanized string. The PNG shows the target script while the source
              text stays unchanged.
            </p>
          </div>

          <Tabs defaultValue="node">
            <TabsList>
              <TabsTrigger value="node">Node</TabsTrigger>
              <TabsTrigger value="python">Python</TabsTrigger>
            </TabsList>
            <TabsContent value="node" className="grid gap-6 lg:grid-cols-[0.85fr_1.15fr] lg:items-start">
              <div>
                <p className="text-sm leading-6 text-muted-foreground">
                  Use the native Node canvas package directly. No browser or
                  DOM is required.
                </p>
                <pre className="mt-5 overflow-x-auto rounded-xl bg-card p-4 font-mono text-xs leading-6 text-muted-foreground ring-1 ring-black/5">
{`pnpm add @napi-rs/canvas
# place ${fontFileName(pack.ttf)} next to the script`}
                </pre>
                <CanvasPreview pack={pack} />
              </div>
              <CodeBlock filename="render.mjs" language="js" code={nodeExample} />
            </TabsContent>
            <TabsContent value="python" className="grid gap-6 lg:grid-cols-[0.85fr_1.15fr] lg:items-start">
              <div>
                <p className="text-sm leading-6 text-muted-foreground">
                  pynapil loads the same @napi-rs/canvas addon from Python, so
                  the drawing API stays the canvas API.
                </p>
                <pre className="mt-5 overflow-x-auto rounded-xl bg-card p-4 font-mono text-xs leading-6 text-muted-foreground ring-1 ring-black/5">
{`pip install pynapil
pnpm add @napi-rs/canvas
# place ${fontFileName(pack.ttf)} next to the script`}
                </pre>
                <CanvasPreview pack={pack} />
              </div>
              <CodeBlock filename="render.py" language="python" code={pythonExample} />
            </TabsContent>
          </Tabs>
        </section>
      </main>
    </div>
  )
}
