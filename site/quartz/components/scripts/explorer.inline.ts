import { FileTrieNode } from "../../util/fileTrie"
import { FullSlug, resolveRelative, simplifySlug } from "../../util/path"
import { ContentDetails } from "../../plugins/emitters/contentIndex"

// Bible App changes to Quartz v4.5.2's explorer (copied over the original by the deploy workflow):
// - a folder's children are only built when the folder is open (the vault has ~23,000 pages);
// - clicking a folder opens its own page (John/John, Original/John/John (Original), Bible/Bible);
// - that page is listed first in its folder; books are in Bible order; Lexicon is last in Bible;
// - opening a page scrolls the explorer to it without scrolling the window.
type MaybeHTMLElement = HTMLElement | undefined

const BOOK_ORDER = new Map<string, number>(
  (["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy", "Joshua", "Judges", "Ruth", "1 Samuel", "2 Samuel", "1 Kings", "2 Kings", "1 Chronicles", "2 Chronicles", "Ezra", "Nehemiah", "Esther", "Job", "Psalms", "Proverbs", "Ecclesiastes", "Song of Solomon", "Isaiah", "Jeremiah", "Lamentations", "Ezekiel", "Daniel", "Hosea", "Joel", "Amos", "Obadiah", "Jonah", "Micah", "Nahum", "Habakkuk", "Zephaniah", "Haggai", "Zechariah", "Malachi", "Matthew", "Mark", "Luke", "John", "Acts", "Romans", "1 Corinthians", "2 Corinthians", "Galatians", "Ephesians", "Philippians", "Colossians", "1 Thessalonians", "2 Thessalonians", "1 Timothy", "2 Timothy", "Titus", "Philemon", "Hebrews", "James", "1 Peter", "2 Peter", "1 John", "2 John", "3 John", "Jude", "Revelation"] as string[]).map((name, i) => [name, i]),
)

// A folder's own page: named like the folder (Bible/KJV/John/John, History/Creeds/Creeds), or the folder
// name plus a qualifier for per-book folders outside KJV (Original/John/John (Original))
function isPageFor(folderSegment: string, fileSegment: string): boolean {
  return fileSegment === folderSegment || fileSegment.startsWith(folderSegment + "-(")
}

function folderPage(node: FileTrieNode): FileTrieNode | undefined {
  return node.children.find((c) => !c.isFolder && isPageFor(node.slugSegment, c.slugSegment))
}

function isFolderPage(node: FileTrieNode): boolean {
  const parts = node.slug.split("/")
  return (
    !node.isFolder && parts.length >= 2 && isPageFor(parts[parts.length - 2], parts[parts.length - 1])
  )
}

// Fixed order for the Bible folders (Lexicon last) and the History folders (as on History.md)
const FOLDER_ORDER = new Map<string, number>(
  [
    ...["KJV", "Original", "Study Notes", "People and Places", "Lexicon"],
    ...["Creeds", "Councils", "Confessions", "Catechisms", "Doctrines", "Heresies", "People", "Denominations"],
  ].map((name, i) => [name, i]),
)

function bibleSort(a: FileTrieNode, b: FileTrieNode): number {
  if (isFolderPage(a) !== isFolderPage(b)) return isFolderPage(a) ? -1 : 1
  if (a.isFolder !== b.isFolder) return a.isFolder ? -1 : 1
  for (const order of [BOOK_ORDER, FOLDER_ORDER]) {
    const ia = order.get(a.displayName)
    const ib = order.get(b.displayName)
    if (a.isFolder && ia !== undefined && ib !== undefined) return ia - ib
  }
  return a.displayName.localeCompare(b.displayName, undefined, { numeric: true, sensitivity: "base" })
}

let trieCache: Promise<{ trie: FileTrieNode; folderPaths: string[] }> | undefined

// Folders whose children are not built yet, by folder path
const pendingFolders = new Map<string, () => void>()

interface ParsedOptions {
  folderClickBehavior: "collapse" | "link"
  folderDefaultState: "collapsed" | "open"
  useSavedState: boolean
  sortFn: (a: FileTrieNode, b: FileTrieNode) => number
  filterFn: (node: FileTrieNode) => boolean
  mapFn: (node: FileTrieNode) => void
  order: "sort" | "filter" | "map"[]
}

type FolderState = {
  path: string
  collapsed: boolean
}

let currentExplorerState: Array<FolderState>
function toggleExplorer(this: HTMLElement) {
  const nearestExplorer = this.closest(".explorer") as HTMLElement
  if (!nearestExplorer) return
  const explorerCollapsed = nearestExplorer.classList.toggle("collapsed")
  nearestExplorer.setAttribute(
    "aria-expanded",
    nearestExplorer.getAttribute("aria-expanded") === "true" ? "false" : "true",
  )

  if (!explorerCollapsed) {
    // Stop <html> from being scrollable when mobile explorer is open
    document.documentElement.classList.add("mobile-no-scroll")
  } else {
    document.documentElement.classList.remove("mobile-no-scroll")
  }
}

function toggleFolder(evt: MouseEvent) {
  evt.stopPropagation()
  const target = evt.target as MaybeHTMLElement
  if (!target) return

  const folderContainer = target.closest(".folder-container") as MaybeHTMLElement
  if (!folderContainer) return
  const childFolderContainer = folderContainer.nextElementSibling as MaybeHTMLElement
  if (!childFolderContainer) return

  childFolderContainer.classList.toggle("open")
  const build = pendingFolders.get(folderContainer.dataset.folderpath as string)
  if (build && childFolderContainer.classList.contains("open")) build()

  // Collapse folder container
  const isCollapsed = !childFolderContainer.classList.contains("open")
  setFolderState(childFolderContainer, isCollapsed)

  const currentFolderState = currentExplorerState.find(
    (item) => item.path === folderContainer.dataset.folderpath,
  )
  if (currentFolderState) {
    currentFolderState.collapsed = isCollapsed
  } else {
    currentExplorerState.push({
      path: folderContainer.dataset.folderpath as FullSlug,
      collapsed: isCollapsed,
    })
  }

  const stringifiedFileTree = JSON.stringify(currentExplorerState)
  localStorage.setItem("fileTree", stringifiedFileTree)
}

function createFileNode(currentSlug: FullSlug, node: FileTrieNode): HTMLLIElement {
  const template = document.getElementById("template-file") as HTMLTemplateElement
  const clone = template.content.cloneNode(true) as DocumentFragment
  const li = clone.querySelector("li") as HTMLLIElement
  const a = li.querySelector("a") as HTMLAnchorElement
  a.href = resolveRelative(currentSlug, node.slug)
  a.dataset.for = node.slug
  a.textContent = node.displayName

  if (currentSlug === node.slug) {
    a.classList.add("active")
  }

  return li
}

function createFolderNode(
  currentSlug: FullSlug,
  node: FileTrieNode,
  opts: ParsedOptions,
): HTMLLIElement {
  const template = document.getElementById("template-folder") as HTMLTemplateElement
  const clone = template.content.cloneNode(true) as DocumentFragment
  const li = clone.querySelector("li") as HTMLLIElement
  const folderContainer = li.querySelector(".folder-container") as HTMLElement
  const titleContainer = folderContainer.querySelector("div") as HTMLElement
  const folderOuter = li.querySelector(".folder-outer") as HTMLElement
  const ul = folderOuter.querySelector("ul") as HTMLUListElement

  const folderPath = node.slug
  folderContainer.dataset.folderpath = folderPath

  const page = folderPage(node)
  if (page) {
    // The folder title opens the folder's own page; the arrow still just opens or closes it
    const button = titleContainer.querySelector(".folder-button") as HTMLElement
    const a = document.createElement("a")
    a.href = resolveRelative(currentSlug, page.slug)
    a.dataset.for = page.slug
    a.className = "folder-title"
    a.textContent = node.displayName
    if (currentSlug === page.slug) a.classList.add("active")
    button.replaceWith(a)
  } else if (opts.folderClickBehavior === "link") {
    // Replace button with link for link behavior
    const button = titleContainer.querySelector(".folder-button") as HTMLElement
    const a = document.createElement("a")
    a.href = resolveRelative(currentSlug, folderPath)
    a.dataset.for = folderPath
    a.className = "folder-title"
    a.textContent = node.displayName
    button.replaceWith(a)
  } else {
    const span = titleContainer.querySelector(".folder-title") as HTMLElement
    span.textContent = node.displayName
  }

  // if the saved state is collapsed or the default state is collapsed
  const isCollapsed =
    currentExplorerState.find((item) => item.path === folderPath)?.collapsed ??
    opts.folderDefaultState === "collapsed"

  // if this folder is a prefix of the current path we
  // want to open it anyways
  const simpleFolderPath = simplifySlug(folderPath)
  const folderIsPrefixOfCurrentSlug =
    simpleFolderPath === currentSlug.slice(0, simpleFolderPath.length)

  const isOpen = !isCollapsed || folderIsPrefixOfCurrentSlug
  if (isOpen) {
    folderOuter.classList.add("open")
  }

  const build = () => {
    pendingFolders.delete(folderPath)
    const fragment = document.createDocumentFragment()
    for (const child of node.children) {
      const childNode = child.isFolder
        ? createFolderNode(currentSlug, child, opts)
        : createFileNode(currentSlug, child)
      fragment.appendChild(childNode)
    }
    ul.appendChild(fragment)
  }
  if (isOpen) build()
  else pendingFolders.set(folderPath, build)

  return li
}

async function setupExplorer(currentSlug: FullSlug) {
  const allExplorers = document.querySelectorAll("div.explorer") as NodeListOf<HTMLElement>

  for (const explorer of allExplorers) {
    const dataFns = JSON.parse(explorer.dataset.dataFns || "{}")
    const opts: ParsedOptions = {
      folderClickBehavior: (explorer.dataset.behavior || "collapse") as "collapse" | "link",
      folderDefaultState: (explorer.dataset.collapsed || "collapsed") as "collapsed" | "open",
      useSavedState: explorer.dataset.savestate === "true",
      order: dataFns.order || ["filter", "map", "sort"],
      sortFn: new Function("return " + (dataFns.sortFn || "undefined"))(),
      filterFn: new Function("return " + (dataFns.filterFn || "undefined"))(),
      mapFn: new Function("return " + (dataFns.mapFn || "undefined"))(),
    }

    // Get folder state from local storage
    const storageTree = localStorage.getItem("fileTree")
    const serializedExplorerState = storageTree && opts.useSavedState ? JSON.parse(storageTree) : []
    const oldIndex = new Map<string, boolean>(
      serializedExplorerState.map((entry: FolderState) => [entry.path, entry.collapsed]),
    )

    // The tree of all ~23,000 pages is built and sorted once, not on every page change
    trieCache ??= fetchData.then((data) => {
      const entries = [...Object.entries(data)] as [FullSlug, ContentDetails][]
      const trie = FileTrieNode.fromEntries(entries)
      for (const fn of opts.order) {
        switch (fn) {
          case "filter":
            if (opts.filterFn) trie.filter(opts.filterFn)
            break
          case "map":
            if (opts.mapFn) trie.map(opts.mapFn)
            break
          case "sort":
            trie.sort(bibleSort)
            break
        }
      }
      return { trie, folderPaths: trie.getFolderPaths() }
    })
    const { trie, folderPaths } = await trieCache

    // Get folder paths for state management
    currentExplorerState = folderPaths.map((path) => {
      const previousState = oldIndex.get(path)
      return {
        path,
        collapsed:
          previousState === undefined ? opts.folderDefaultState === "collapsed" : previousState,
      }
    })

    const explorerUl = explorer.querySelector(".explorer-ul")
    if (!explorerUl) continue
    pendingFolders.clear()

    // Create and insert new content
    const fragment = document.createDocumentFragment()
    for (const child of trie.children) {
      const node = child.isFolder
        ? createFolderNode(currentSlug, child, opts)
        : createFileNode(currentSlug, child)

      fragment.appendChild(node)
    }
    explorerUl.insertBefore(fragment, explorerUl.firstChild)

    // restore explorer scrollTop position if it exists
    const scrollTop = sessionStorage.getItem("explorerScrollTop")
    if (scrollTop) {
      explorerUl.scrollTop = parseInt(scrollTop)
    } else {
      // try to scroll to the active element if it exists
      // Scroll only the explorer to the current page (scrollIntoView also scrolled the window)
      const activeElement = explorerUl.querySelector(".active")
      if (activeElement) {
        const offset =
          activeElement.getBoundingClientRect().top - explorerUl.getBoundingClientRect().top
        explorerUl.scrollTop += offset - explorerUl.clientHeight / 3
      }
    }

    // Set up event handlers
    const explorerButtons = explorer.getElementsByClassName(
      "explorer-toggle",
    ) as HTMLCollectionOf<HTMLElement>
    for (const button of explorerButtons) {
      button.addEventListener("click", toggleExplorer)
      window.addCleanup(() => button.removeEventListener("click", toggleExplorer))
    }

    // One click handler for every folder arrow and button, including ones built later
    const onClick = (evt: Event) => {
      const target = evt.target as HTMLElement
      const icon = target.closest(".folder-icon")
      const button = opts.folderClickBehavior === "collapse" ? target.closest(".folder-button") : null
      const hit = icon ?? button
      if (hit) toggleFolder(evt as MouseEvent)
    }
    explorerUl.addEventListener("click", onClick)
    window.addCleanup(() => explorerUl.removeEventListener("click", onClick))
  }
}

document.addEventListener("prenav", async () => {
  // save explorer scrollTop position
  const explorer = document.querySelector(".explorer-ul")
  if (!explorer) return
  sessionStorage.setItem("explorerScrollTop", explorer.scrollTop.toString())
})

document.addEventListener("nav", async (e: CustomEventMap["nav"]) => {
  const currentSlug = e.detail.url
  await setupExplorer(currentSlug)

  // if mobile hamburger is visible, collapse by default
  for (const explorer of document.getElementsByClassName("explorer")) {
    const mobileExplorer = explorer.querySelector(".mobile-explorer")
    if (!mobileExplorer) return

    if (mobileExplorer.checkVisibility()) {
      explorer.classList.add("collapsed")
      explorer.setAttribute("aria-expanded", "false")

      // Allow <html> to be scrollable when mobile explorer is collapsed
      document.documentElement.classList.remove("mobile-no-scroll")
    }

    mobileExplorer.classList.remove("hide-until-loaded")
  }
})

window.addEventListener("resize", function () {
  // Desktop explorer opens by default, and it stays open when the window is resized
  // to mobile screen size. Applies `no-scroll` to <html> in this edge case.
  const explorer = document.querySelector(".explorer")
  if (explorer && !explorer.classList.contains("collapsed")) {
    document.documentElement.classList.add("mobile-no-scroll")
    return
  }
})

function setFolderState(folderElement: HTMLElement, collapsed: boolean) {
  return collapsed ? folderElement.classList.remove("open") : folderElement.classList.add("open")
}
