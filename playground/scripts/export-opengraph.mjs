import { mkdir, writeFile } from "node:fs/promises"
import path from "node:path"
import { pathToFileURL } from "node:url"

const basePath = process.env.NEXT_PUBLIC_BASE_PATH || ""
const { default: handleRequest } = await import(
  pathToFileURL(path.resolve("dist/server/index.js")).href
)

// vinext's static export skips route handlers, so render the built next/og route here.
const response = await handleRequest(
  new Request(`https://twlite.github.io${basePath}/opengraph-image.png`),
)

if (!response.ok || response.headers.get("content-type") !== "image/png") {
  throw new Error(`Open Graph export returned ${response.status} ${response.statusText}`)
}

const image = new Uint8Array(await response.arrayBuffer())
const outputDirectory = path.join("dist/client", basePath.replace(/^\//, ""))

await mkdir(outputDirectory, { recursive: true })
await writeFile(path.join(outputDirectory, "opengraph-image.png"), image)
console.log("Exported Open Graph image")
