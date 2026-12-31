"use client"

import { useMemo, useState } from "react"
import { Check, Copy } from "lucide-react"
import { Button } from "@/components/ui/button"

type Token = {
  text: string
  kind: "plain" | "comment" | "string" | "keyword" | "number" | "fn" | "punct"
}

type Language = "js" | "python" | "css" | "html"

const KEYWORDS: Record<Language, Set<string>> = {
  js: new Set([
    "import",
    "from",
    "const",
    "let",
    "var",
    "new",
    "return",
    "await",
    "async",
    "function",
    "export",
    "default",
    "true",
    "false",
    "null",
    "undefined",
  ]),
  python: new Set([
    "import",
    "from",
    "as",
    "def",
    "return",
    "class",
    "with",
    "for",
    "in",
    "if",
    "else",
    "elif",
    "True",
    "False",
    "None",
    "and",
    "or",
    "not",
  ]),
  css: new Set([
    "font-family",
    "src",
    "url",
    "format",
    "font-display",
    "swap",
  ]),
  html: new Set(["link", "style", "rel", "href", "stylesheet"]),
}

const TOKEN_CLASS: Record<Token["kind"], string> = {
  plain: "text-[#f4ece3]",
  comment: "text-[#9c9186]",
  string: "text-[#e2b48a]",
  keyword: "text-[#d7a6e8]",
  number: "text-[#8ec8c0]",
  fn: "text-[#9ec0ea]",
  punct: "text-[#cbbfb3]",
}

function tokenize(code: string, language: Language): Token[] {
  const tokens: Token[] = []
  const pattern =
    language === "python"
      ? /(#[^\n]*)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(\b(?:import|from|as|def|return|class|with|for|in|if|else|elif|True|False|None|and|or|not)\b)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][\w]*)|(\s+)|(.)/g
      : language === "css" || language === "html"
        ? /(\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|((?:--)?[A-Za-z-]+(?=\s*[:=]))|(\b\d+(?:\.\d+)?(?:px|rem|em)?\b)|([A-Za-z-]+)|(\s+)|(.)/g
        : /(\/\/[^\n]*|\/\*[\s\S]*?\*\/)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|(\b(?:import|from|const|let|var|new|return|await|async|function|export|default|true|false|null|undefined)\b)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_$][\w$]*)|(\s+)|(.)/g

  for (const match of code.matchAll(pattern)) {
    const [text, comment, string, keyword, number, ident, space, other] = match
    if (comment) tokens.push({ text, kind: "comment" })
    else if (string) tokens.push({ text, kind: "string" })
    else if (keyword || (ident && KEYWORDS[language].has(ident))) {
      tokens.push({ text, kind: language === "css" || language === "html" ? "fn" : "keyword" })
    } else if (number) tokens.push({ text, kind: "number" })
    else if (ident) tokens.push({ text, kind: "plain" })
    else if (space) tokens.push({ text, kind: "plain" })
    else tokens.push({ text: other ?? text, kind: "punct" })
  }

  return tokens.map((token, index) => {
    if (token.kind !== "plain" || !/^[A-Za-z_]/.test(token.text)) return token
    const next = tokens[index + 1]
    if (next?.text === "(") return { ...token, kind: "fn" }
    return token
  })
}

export function CodeBlock({
  code,
  filename,
  language = "js",
}: {
  code: string
  filename: string
  language?: Language
}) {
  const tokens = useMemo(() => tokenize(code, language), [code, language])
  const [copied, setCopied] = useState(false)

  async function copy() {
    await navigator.clipboard.writeText(code)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1600)
  }

  return (
    <div className="overflow-hidden rounded-2xl bg-[#221c18] shadow-[0_18px_40px_rgba(48,32,20,0.12)] ring-1 ring-black/10">
      <div className="flex items-center justify-between border-b border-white/8 px-4 py-3">
        <p className="font-mono text-xs text-[#cbbfb3]">{filename}</p>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => void copy()}
          className="text-[#f4ece3] hover:bg-white/8 hover:text-white"
        >
          {copied ? <Check /> : <Copy />}
          {copied ? "Copied" : "Copy"}
        </Button>
      </div>
      <pre className="overflow-x-auto p-4 font-mono text-[13px] leading-6">
        <code>
          {tokens.map((token, index) => (
            <span key={`${index}-${token.text}`} className={TOKEN_CLASS[token.kind]}>
              {token.text}
            </span>
          ))}
        </code>
      </pre>
    </div>
  )
}
