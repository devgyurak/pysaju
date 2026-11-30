// dist/ 의 어느 페이지든 이 사이트 안의 없는 페이지·파일·앵커로 링크하면 빌드를 실패시킵니다.
// 베이스 아래 절대 링크와 상대 링크를 모두 그 링크가 든 페이지 기준으로 풀어 보므로, sync-docs.mjs 가
// 놓친 고쳐 쓰기나 한 베이스에서만 맞는 상대 링크가 배포 뒤의 404 가 아니라 여기서 드러납니다.
// 앵커(#…)는 대상 페이지에 그 id 가 있는지까지 봅니다 — 문서의 한글 앵커가 제목 슬러그와 어긋나면
// GitHub 에서는 맞아도 여기서 걸립니다. 바깥 링크는 가져오지 않습니다.
import { readdir, readFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DIST = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../dist");
const BASE = (process.env.SITE_BASE ?? "/").replace(/\/$/, "");
const ORIGIN = "https://site.invalid";

async function* html(dir) {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) yield* html(full);
    else if (entry.name.endsWith(".html")) yield full;
  }
}

/** 베이스 아래 경로 → dist 안의 파일(없으면 null). */
async function resolveFile(pathname) {
  if (!pathname.startsWith(`${BASE}/`) && pathname !== `${BASE}/`) return null;
  const rel = decodeURIComponent(pathname.slice(BASE.length)).replace(/^\//, "");
  for (const candidate of [rel, path.join(rel, "index.html")]) {
    const full = path.join(DIST, candidate);
    try {
      if ((await stat(full)).isFile()) return full;
    } catch {}
  }
  return null;
}

const idCache = new Map();
async function ids(file) {
  if (!idCache.has(file)) {
    const text = await readFile(file, "utf8");
    idCache.set(file, new Set([...text.matchAll(/\bid="([^"]+)"/g)].map((m) => m[1])));
  }
  return idCache.get(file);
}

const broken = [];
let checked = 0;
for await (const file of html(DIST)) {
  const rel = path.relative(DIST, file).split(path.sep).join("/");
  const pageDir = rel.endsWith("index.html") ? rel.slice(0, -"index.html".length) : rel;
  const pageUrl = new URL(`${BASE}/${pageDir}`, ORIGIN);
  const text = await readFile(file, "utf8");
  for (const [, raw] of text.matchAll(/(?:href|src|srcset)="([^"]+)"/g)) {
    const target = raw.split(/\s+/)[0];
    if (/^(mailto:|data:|javascript:)/.test(target)) continue;
    const url = new URL(target.replace(/&amp;/g, "&"), pageUrl);
    if (url.origin !== ORIGIN) continue;
    // pagefind/ 는 검색 색인이 실행 중에 불러옵니다. _astro/ 는 검사합니다 — 콘텐츠 캐시가 낡으면 페이지가
    // 이미 없는 스타일 파일을 가리킬 수 있기 때문입니다(package.json 의 build 가 --force 로 캐시를 버리는 이유).
    if (url.pathname.startsWith(`${BASE}/pagefind/`)) continue;
    checked++;
    const dest = await resolveFile(url.pathname);
    if (!dest) {
      broken.push(`${rel}: ${target}`);
      continue;
    }
    const fragment = decodeURIComponent(url.hash.slice(1));
    if (fragment && dest.endsWith(".html") && !(await ids(dest)).has(fragment)) {
      broken.push(`${rel}: ${target} (앵커 없음)`);
    }
  }
}
for (const b of broken) console.error(`broken link ${b}`);
console.log(`checked ${checked} internal links under base "${BASE || "/"}", ${broken.length} broken`);
process.exit(broken.length ? 1 : 0);
