import type { RepoFile } from "@/lib/api";

interface TreeNode {
  name: string;
  children: Map<string, TreeNode>;
  file?: RepoFile;
}

function buildTree(files: RepoFile[]): TreeNode {
  const root: TreeNode = { name: "", children: new Map() };
  for (const file of files) {
    const parts = file.path.split("/");
    let node = root;
    parts.forEach((part, i) => {
      let child = node.children.get(part);
      if (!child) {
        child = { name: part, children: new Map() };
        node.children.set(part, child);
      }
      if (i === parts.length - 1) child.file = file;
      node = child;
    });
  }
  return root;
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function sortedChildren(node: TreeNode): TreeNode[] {
  return [...node.children.values()].sort((a, b) => {
    const aDir = a.children.size > 0 && !a.file;
    const bDir = b.children.size > 0 && !b.file;
    if (aDir !== bDir) return aDir ? -1 : 1; // folders first
    return a.name.localeCompare(b.name);
  });
}

function Node({ node, depth }: { node: TreeNode; depth: number }) {
  const indent = { paddingLeft: `${depth * 14}px` };

  if (node.file && node.children.size === 0) {
    return (
      <div
        style={indent}
        className="flex items-center justify-between gap-4 rounded px-2 py-1 text-sm hover:bg-white/5"
      >
        <span className="flex items-center gap-2 truncate text-zinc-300">
          <span className="text-zinc-600">○</span>
          <span className="truncate">{node.name}</span>
        </span>
        <span className="flex shrink-0 items-center gap-3 text-xs text-zinc-500">
          {node.file.language && (
            <span className="rounded bg-white/5 px-1.5 py-0.5">{node.file.language}</span>
          )}
          <span className="tabular-nums">{formatSize(node.file.size)}</span>
        </span>
      </div>
    );
  }

  return (
    <details open={depth < 1} className="group">
      <summary
        style={indent}
        className="flex cursor-pointer list-none items-center gap-2 rounded px-2 py-1 text-sm font-medium text-zinc-200 hover:bg-white/5"
      >
        <span className="text-zinc-500 transition group-open:rotate-90">▸</span>
        <span className="truncate">{node.name || "/"}</span>
      </summary>
      <div>
        {sortedChildren(node).map((child) => (
          <Node key={child.name} node={child} depth={depth + 1} />
        ))}
      </div>
    </details>
  );
}

export function FileTree({ files }: { files: RepoFile[] }) {
  if (files.length === 0) {
    return <p className="px-2 py-4 text-sm text-zinc-500">No files indexed.</p>;
  }
  const root = buildTree(files);
  return (
    <div className="font-mono">
      {sortedChildren(root).map((child) => (
        <Node key={child.name} node={child} depth={0} />
      ))}
    </div>
  );
}
