import { BASE_PATH, UNIFIED_CSS } from "@/packs"
import type { Metadata } from "next"
import "./globals.css"

export const metadata: Metadata = {
  metadataBase: new URL("https://twlite.github.io"),
  title: "Typewarp",
  description:
    "Language-agnostic OpenType fonts that visually transliterate Romanized text. The Unicode stays unchanged.",
  icons: {
    icon: { url: `${BASE_PATH}/favicon.svg`, type: "image/svg+xml" },
  },
  openGraph: {
    type: "website",
    siteName: "Typewarp",
    title: "Typewarp: Same text. Different script.",
    description: "Visual transliteration through OpenType fonts.",
    images: [
      {
        url: `${BASE_PATH}/opengraph-image.png`,
        width: 1200,
        height: 630,
        type: "image/png",
        alt: "Typewarp: Same text. Different script. Nepali, Japanese, and Korean examples.",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
  },
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <head>
        <link rel="stylesheet" href={UNIFIED_CSS} />
      </head>
      <body>{children}</body>
    </html>
  )
}
