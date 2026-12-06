import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Newsreader } from "next/font/google";
import type { ReactNode } from "react";

import { ThemeScript } from "@/components/theme";
import { getMessages } from "@/lib/messages";
import { TelemetryProvider } from "@/lib/telemetry";

import "../styles/globals.css";

// The token layer names these families and their fallbacks; next/font registers
// the loaded faces under the same family names, so every type utility resolves
// to the loaded face without a second mapping.
const display = Newsreader({
  subsets: ["latin"],
  variable: "--font-newsreader",
  display: "swap",
});
const body = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});
const mono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains-mono",
  display: "swap",
});

const messages = getMessages(undefined);

export const metadata: Metadata = {
  title: {
    default: messages.shell.productName,
    template: `%s · ${messages.shell.productName}`,
  },
  description: messages.shell.productLine,
  applicationName: messages.shell.productName,
  icons: {
    icon: [{ url: "/favicon.svg", type: "image/svg+xml" }],
  },
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${display.variable} ${body.variable} ${mono.variable}`}
      suppressHydrationWarning
    >
      <head>
        <ThemeScript />
      </head>
      <body className="font-body">
        <TelemetryProvider>{children}</TelemetryProvider>
      </body>
    </html>
  );
}
