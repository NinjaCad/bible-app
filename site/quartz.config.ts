import { QuartzConfig } from "./quartz/cfg"
import * as Plugin from "./quartz/plugins"

// Quartz configuration for the public Bible App site.
// The GitHub Action copies this file over Quartz's own quartz.config.ts (see .github/workflows/deploy.yml).
// Only Bible/ and History/ are copied into content/, so nothing else in the vault can be published.
const config: QuartzConfig = {
  configuration: {
    pageTitle: "Bible App",
    pageTitleSuffix: " · Bible App",
    enableSPA: true,
    enablePopovers: true,
    analytics: null,
    locale: "en-US",
    baseUrl: "ninjacad.github.io/bible-app",
    ignorePatterns: ["private", "templates", ".obsidian"],
    defaultDateType: "modified",
    theme: {
      fontOrigin: "googleFonts",
      cdnCaching: true,
      typography: {
        header: "Cormorant Garamond",
        body: "Source Serif 4",
        code: "IBM Plex Mono",
      },
      colors: {
        lightMode: {
          light: "#fbf9f4",
          lightgray: "#e6e1d6",
          gray: "#b5ad9c",
          darkgray: "#4a4438",
          dark: "#241f17",
          secondary: "#6b3fa0",
          tertiary: "#c98a2b",
          highlight: "rgba(107, 63, 160, 0.10)",
          textHighlight: "#ffd16688",
        },
        darkMode: {
          light: "#0d0b1a",
          lightgray: "#2a2540",
          gray: "#5f5880",
          darkgray: "#d8d4ea",
          dark: "#f2efff",
          secondary: "#b388ff",
          tertiary: "#ffd166",
          highlight: "rgba(179, 136, 255, 0.12)",
          textHighlight: "#b388ff55",
        },
      },
    },
  },
  plugins: {
    transformers: [
      Plugin.FrontMatter(),
      Plugin.CreatedModifiedDate({ priority: ["frontmatter", "filesystem"] }),
      Plugin.SyntaxHighlighting({ theme: { light: "github-light", dark: "github-dark" }, keepBackground: false }),
      Plugin.ObsidianFlavoredMarkdown({ enableInHtmlEmbed: false }),
      Plugin.GitHubFlavoredMarkdown(),
      // poetry: a single newline inside a verse is a line break, as in Obsidian
      Plugin.HardLineBreaks(),
      Plugin.TableOfContents(),
      Plugin.CrawlLinks({ markdownLinkResolution: "shortest" }),
      Plugin.Description(),
    ],
    filters: [Plugin.RemoveDrafts()],
    emitters: [
      Plugin.AliasRedirects(),
      Plugin.ComponentResources(),
      Plugin.ContentPage(),
      Plugin.FolderPage(),
      Plugin.TagPage(),
      Plugin.ContentIndex({ enableSiteMap: true, enableRSS: false }),
      Plugin.Assets(),
      Plugin.Static(),
      Plugin.Favicon(),
      Plugin.NotFoundPage(),
      // CustomOgImages is left out: it renders an image per page, too slow for ~30,000 notes
    ],
  },
}

export default config
