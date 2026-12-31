import type { SVGProps } from "react"

export function TypewarpIcon(props: SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 128 128"
      width="32"
      height="32"
      fill="none"
      aria-hidden="true"
      {...props}
    >
      <path
        d="M25 35 H103 M54 19 V83 Q54 105 76 105 H91 M34 57 H82"
        stroke="currentColor"
        strokeWidth="11"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
