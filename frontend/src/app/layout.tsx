import { themeBootstrap } from "@/lib/theme-preference";
import { ApiProvider } from "@/components/api-provider";
import type { Metadata } from "next";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@/styles/globals.css";

export const metadata: Metadata = { title: "FinLit Sandbox | Foundation" };
export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script>{themeBootstrap}</script>
      </head>
      <body>
        <ApiProvider>{children}</ApiProvider>
      </body>
    </html>
  );
}
