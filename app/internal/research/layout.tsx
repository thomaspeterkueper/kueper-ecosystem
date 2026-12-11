import type { Metadata } from 'next'
import type { ReactNode } from 'react'

export const metadata: Metadata = {
  title: 'KUEPER Research · intern',
  robots: { index: false, follow: false },
}

export default function ResearchLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <div
        role="status"
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 50,
          padding: '0.45rem 0.8rem',
          borderBottom: '1px solid #5b4725',
          background: '#151106',
          color: '#d8b66f',
          fontFamily: 'Lato, sans-serif',
          fontSize: '0.72rem',
          fontWeight: 700,
          letterSpacing: '0.04em',
          textAlign: 'center',
        }}
      >
        Intern · Quelle kueper-research und Zielrepos · Entscheidungen und Freigaben gelten nur mit Passkey-Signatur von Thomas
      </div>
      {children}
    </>
  )
}
