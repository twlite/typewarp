export type LanguagePack = {
  id: string
  name: string
  script: string
  family: string
  ttf: string
  woff: string
  woff2: string
  css: string
  canvasPreview: string
  defaultText: string
  mappings: readonly string[]
}

export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || ""
export const UNIFIED_CSS = `${BASE_PATH}/typewarp.css`

export const LANGUAGE_PACKS: readonly LanguagePack[] = [
  {
    id: "ne",
    name: "Nepali",
    script: "Devanagari",
    family: "Typewarp Nepali",
    ttf: `${BASE_PATH}/fonts/Typewarp-ne.ttf`,
    woff: `${BASE_PATH}/fonts/Typewarp-ne.woff`,
    woff2: `${BASE_PATH}/fonts/Typewarp-ne.woff2`,
    css: `${BASE_PATH}/fonts/typewarp-ne.css`,
    canvasPreview: `${BASE_PATH}/typewarp-canvas.png`,
    defaultText: "bholi bihana 7:30 baje bhetau hai!",
    mappings: ["bholi", "7:30", "bhetau"],
  },
  {
    id: "mai",
    name: "Maithili",
    script: "Devanagari",
    family: "Typewarp Maithili",
    ttf: `${BASE_PATH}/fonts/Typewarp-mai.ttf`,
    woff: `${BASE_PATH}/fonts/Typewarp-mai.woff`,
    woff2: `${BASE_PATH}/fonts/Typewarp-mai.woff2`,
    css: `${BASE_PATH}/fonts/typewarp-mai.css`,
    canvasPreview: `${BASE_PATH}/typewarp-canvas-mai.png`,
    defaultText: "Ham neek chhi.",
    mappings: ["ham", "neek", "chhi"],
  },
  {
    id: "ja",
    name: "Japanese",
    script: "Hiragana",
    family: "Typewarp Japanese",
    ttf: `${BASE_PATH}/fonts/Typewarp-ja.ttf`,
    woff: `${BASE_PATH}/fonts/Typewarp-ja.woff`,
    woff2: `${BASE_PATH}/fonts/Typewarp-ja.woff2`,
    css: `${BASE_PATH}/fonts/typewarp-ja.css`,
    canvasPreview: `${BASE_PATH}/typewarp-canvas-ja.png`,
    defaultText: "konnichiwa, kinyou gakkou e iku.",
    mappings: ["konnichiwa", "kinyou", "gakkou"],
  },
  {
    id: "ko",
    name: "Korean",
    script: "Hangul",
    family: "Typewarp Korean",
    ttf: `${BASE_PATH}/fonts/Typewarp-ko.ttf`,
    woff: `${BASE_PATH}/fonts/Typewarp-ko.woff`,
    woff2: `${BASE_PATH}/fonts/Typewarp-ko.woff2`,
    css: `${BASE_PATH}/fonts/typewarp-ko.css`,
    canvasPreview: `${BASE_PATH}/typewarp-canvas-ko.png`,
    defaultText: "annyeonghaseyo, hangugeo hangul.",
    mappings: ["annyeonghaseyo", "hangugeo", "hangul"],
  },
]

export const DEFAULT_PACK = LANGUAGE_PACKS[0]

export function packById(id: string): LanguagePack {
  return LANGUAGE_PACKS.find((pack) => pack.id === id) ?? DEFAULT_PACK
}

export function fontFileName(path: string): string {
  return path.split("/").pop() ?? path
}

export function packAssetUrl(path: string, origin = ""): string {
  return origin ? `${origin}${path}` : path
}

export function packFontFace(
  pack: LanguagePack,
  urls: "absolute" | "relative" = "absolute",
  origin = "",
): string {
  const ttf =
    urls === "relative" ? `./${fontFileName(pack.ttf)}` : packAssetUrl(pack.ttf, origin)
  const woff =
    urls === "relative" ? `./${fontFileName(pack.woff)}` : packAssetUrl(pack.woff, origin)
  const woff2 =
    urls === "relative" ? `./${fontFileName(pack.woff2)}` : packAssetUrl(pack.woff2, origin)
  return `@font-face {
  font-family: "${pack.family}";
  src:
    url("${woff2}") format("woff2"),
    url("${woff}") format("woff"),
    url("${ttf}") format("truetype");
  font-display: swap;
}`
}

export function packFamilyCss(pack: LanguagePack): string {
  return `:root {
  --font-typewarp: "${pack.family}", sans-serif;
}

.font-typewarp {
  font-family: var(--font-typewarp);
}
`
}

export function packCss(pack: LanguagePack): string {
  return `@import url("${UNIFIED_CSS}");

${packFamilyCss(pack)}`
}

export function unifiedImportCss(pack: LanguagePack, origin = ""): string {
  return `@import url("${packAssetUrl(UNIFIED_CSS, origin)}");

${packFamilyCss(pack)}`
}

export function unifiedLinkTag(origin = ""): string {
  return `<link rel="stylesheet" href="${packAssetUrl(UNIFIED_CSS, origin)}">
`
}

export function packImportCss(pack: LanguagePack, origin = ""): string {
  return `@import url("${packAssetUrl(pack.css, origin)}");

${packFamilyCss(pack)}`
}

export function packLinkTag(pack: LanguagePack, origin = ""): string {
  return `<link rel="stylesheet" href="${packAssetUrl(pack.css, origin)}">
`
}

export function packStyleTag(pack: LanguagePack, origin = ""): string {
  return `<style>
${packFontFace(pack, "absolute", origin)}

${packFamilyCss(pack)}</style>
`
}

export function canvasExample(pack: LanguagePack): string {
  const file = fontFileName(pack.ttf)
  return `import { createCanvas, GlobalFonts } from "@napi-rs/canvas"
import { writeFileSync } from "node:fs"

GlobalFonts.registerFromPath("./${file}", "${pack.family}")

const canvas = createCanvas(1200, 280)
const ctx = canvas.getContext("2d")

ctx.fillStyle = "#f6f1ea"
ctx.fillRect(0, 0, canvas.width, canvas.height)
ctx.fillStyle = "#1b1714"
ctx.font = '64px "${pack.family}"'
ctx.fillText("${pack.defaultText}", 48, 160)

writeFileSync("typewarp.png", canvas.toBuffer("image/png"))
`
}

export function pynapilExample(pack: LanguagePack): string {
  const file = fontFileName(pack.ttf)
  return `from pathlib import Path
from pynapil import dlopen, find_binding

binding = find_binding("@napi-rs/canvas", cwd=".")
canvas_mod = dlopen(binding)
canvas_mod.GlobalFonts.registerFromPath(str(Path("${file}").resolve()), "${pack.family}")
canvas = canvas_mod.CanvasElement(1200, 280)
ctx = canvas.getContext("2d")
ctx.fillStyle = "#f6f1ea"
ctx.fillRect(0, 0, 1200, 280)
ctx.fillStyle = "#1b1714"
ctx.font = '64px "${pack.family}"'
ctx.fillText("${pack.defaultText}", 48, 160)
Path("typewarp.png").write_bytes(bytes(canvas.encodeSync("png")))
`
}
