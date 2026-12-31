import { readFile } from "node:fs/promises"
import path from "node:path"
import { ImageResponse } from "next/og"
import { TypewarpIcon } from "@/components/TypewarpIcon"

export const dynamic = "force-static"

const size = { width: 1200, height: 630 }
const foreground = "#282a21"
const muted = "#818176"
const border = "#d7d0c3"

const examples = [
  { roman: "namaste", native: "नमस्ते", family: "Noto Devanagari", language: "ne" },
  { roman: "konnichiwa", native: "こんにちは", family: "Noto Japanese", language: "ja" },
  { roman: "annyeong", native: "안녕", family: "Noto Korean", language: "ko" },
]

const fontFiles = [
  { name: "Noto Sans", file: "NotoSans-Regular.ttf" },
  { name: "Noto Devanagari", file: "NotoSansDevanagari-Regular.ttf" },
  { name: "Noto Japanese", file: "NotoSansJP-Regular.ttf" },
  { name: "Noto Korean", file: "NotoSansKR-Regular.ttf" },
]

export async function GET() {
  const fonts = await Promise.all(
    fontFiles.map(async ({ name, file }) => ({
      name,
      data: await readFile(path.join(process.cwd(), "../fonts/noto", file)),
      style: "normal" as const,
      weight: 400 as const,
    })),
  )

  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          padding: 24,
          backgroundColor: "#f4efe5",
          color: foreground,
          fontFamily: "Noto Sans",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12, height: 40 }}>
          <TypewarpIcon width={40} height={40} />
          <span style={{ fontSize: 32, fontWeight: 600 }}>typewarp</span>
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            marginTop: 28,
            fontSize: 36,
            fontWeight: 600,
            lineHeight: "48px",
          }}
        >
          <span>Same text.</span>
          <span>Different script.</span>
        </div>
        <div style={{ marginTop: 8, color: muted, fontSize: 24, lineHeight: "34px" }}>
          Visual transliteration through OpenType fonts.
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            marginTop: 32,
            padding: "0 24px",
            border: `1px solid ${border}`,
            borderRadius: 12,
          }}
        >
          {examples.map((example, index) => (
            <div
              key={example.roman}
              style={{
                display: "flex",
                alignItems: "center",
                height: 100,
                borderBottom: index < examples.length - 1 ? `1px solid ${border}` : "none",
              }}
            >
              <span style={{ display: "flex", width: "45%", color: muted, fontSize: 27 }}>
                {example.roman}
              </span>
              <span
                style={{
                  display: "flex",
                  justifyContent: "center",
                  width: "10%",
                  color: muted,
                  fontSize: 28,
                }}
              >
                →
              </span>
              <span
                lang={example.language}
                style={{
                  display: "flex",
                  justifyContent: "center",
                  width: "45%",
                  fontFamily: example.family,
                  fontSize: 32,
                }}
              >
                {example.native}
              </span>
            </div>
          ))}
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            marginTop: "auto",
            color: muted,
            fontSize: 20,
          }}
        >
          <span>github.com/twlite/typewarp</span>
          <span>Open source</span>
        </div>
      </div>
    ),
    { ...size, fonts },
  )
}
