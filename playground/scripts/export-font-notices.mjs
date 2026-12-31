import { copyFile, mkdir } from "node:fs/promises"
import path from "node:path"

const basePath = process.env.NEXT_PUBLIC_BASE_PATH || ""
const outputDirectory = path.join("dist/client", basePath.replace(/^\//, ""), "fonts")
const fontDirectory = path.resolve("../fonts/noto")

await mkdir(outputDirectory, { recursive: true })

for (const file of ["OFL.txt", "OFL-Latin.txt", "OFL-JP.txt", "OFL-KR.txt"]) {
  await copyFile(path.join(fontDirectory, file), path.join(outputDirectory, file))
}

await copyFile(
  path.resolve("../THIRD_PARTY_NOTICES.md"),
  path.join(outputDirectory, "THIRD_PARTY_NOTICES.md"),
)

console.log("Exported font licenses and third-party notices")
