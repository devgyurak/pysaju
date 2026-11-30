// 저장소의 마크다운과 그림을 빌드할 때 사이트로 복사합니다. 모든 페이지의 원본은 하나 — README.md 와
// docs/ 가 정본이고 여기서 손으로 고치는 것은 없습니다. 만든 파일은 gitignore 되어 있습니다.
// 파일마다 하는 일:
//   - 첫 H1 을 front matter 의 제목으로 옮기고 본문에서 지웁니다(Starlight 가 제목을 그립니다);
//   - 첫 문단을 front matter 의 description 으로 씁니다(검색 결과·공유 미리보기의 설명);
//   - README 의 머리(로고·배지·바로가기 줄이 든 <div align="center">)를 지웁니다;
//   - 문서 첫머리의 "같은 페이지 앵커만 모은 목차" 를 지웁니다(Starlight 가 오른쪽에 목차를 그립니다);
//   - GitHub 알림(> [!NOTE] …)을 Starlight 의 :::note 로 바꿉니다;
//   - <picture> 의 밝은·어두운 그림을 사이트의 테마 전환을 따르는 두 <img> 로 바꿉니다
//     (prefers-color-scheme 는 운영체제 설정이라 사이트의 테마 버튼을 따르지 않습니다);
//   - 저장소 링크를 고쳐 씁니다: 사이트에 있는 페이지 → 그 경로, assets/ → public/assets/,
//     그 밖 → GitHub 의 파일. github.com·raw.githubusercontent.com 의 이 저장소 주소도 같은 규칙을 탑니다.
import { cp, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const REPO = path.resolve(SITE, "..");
const BASE = (process.env.SITE_BASE ?? "/").replace(/\/$/, "");
const SLUG = "devgyurak/pysaju";
const GITHUB = `https://github.com/${SLUG}/blob/main`;
// 저장소 안의 경로를 가리키는 절대 주소. README 는 PyPI 에서도 읽히므로 이렇게 적혀 있습니다.
const ABSOLUTE = [
  new RegExp(`^https://github\\.com/${SLUG}/blob/main/`),
  new RegExp(`^https://raw\\.githubusercontent\\.com/${SLUG}/main/`),
];

// 저장소 파일 → 사이트 경로. 페이지 목록은 여기 한 곳에 둡니다(사이드바는 astro.config.mjs).
const PAGES = {
  "README.md": { route: "/overview/", out: "overview.md", title: "소개" },
  "docs/four-pillars.md": { route: "/four-pillars/", out: "four-pillars.md" },
  "docs/true-solar-time.md": { route: "/true-solar-time/", out: "true-solar-time.md" },
  "docs/calendar.md": { route: "/calendar/", out: "calendar.md" },
  "docs/accuracy.md": { route: "/accuracy/", out: "accuracy.md" },
  "docs/reference.md": { route: "/reference/", out: "reference.md" },
};
const ASSETS = "assets";
const CONTENT = path.join(SITE, "src/content/docs");
const ALERTS = { NOTE: "note", TIP: "tip", IMPORTANT: "note", WARNING: "caution", CAUTION: "danger" };

function rewriteTarget(target, fromFile) {
  const absolute = ABSOLUTE.find((re) => re.test(target));
  if (absolute) return rewriteTarget(`/${target.replace(absolute, "")}`, fromFile);
  if (/^([a-z]+:|#)/i.test(target)) return target;
  const [file, hash] = target.split("#");
  const resolved = file.startsWith("/")
    ? path.posix.normalize(file.slice(1))
    : path.posix.normalize(path.posix.join(path.posix.dirname(fromFile), file));
  const anchor = hash ? `#${hash}` : "";
  if (PAGES[resolved]) return `${BASE}${PAGES[resolved].route}${anchor}`;
  if (resolved.startsWith(`${ASSETS}/`)) return `${BASE}/${resolved}`;
  return `${GITHUB}/${resolved}${anchor}`;
}

function rewriteLinks(text, fromFile) {
  return text
    .replace(/\]\(([^)\s]+)\)/g, (_, t) => `](${rewriteTarget(t, fromFile)})`)
    .replace(/\b(src|srcset|href)="([^"]+)"/g, (_, a, t) => `${a}="${rewriteTarget(t, fromFile)}"`);
}

// <picture><source media="(prefers-color-scheme: dark)" srcset="어두운"><img … src="밝은" …></picture>
function splitPictures(text) {
  return text.replace(
    /<picture>\s*<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)">\s*<img ([^>]*?)src="([^"]+)"([^>]*?)\/?>\s*<\/picture>/g,
    (_, dark, before, light, after) =>
      `<img ${before}src="${light}"${after} class="pysaju-only-light">` +
      `<img ${before}src="${dark}"${after} class="pysaju-only-dark">`,
  );
}

// > [!NOTE]\n> 본문 … → :::note\n본문\n:::
function convertAlerts(text) {
  return text.replace(/^> \[!(\w+)\]\n((?:>.*\n?)+)/gm, (whole, kind, body) => {
    const type = ALERTS[kind.toUpperCase()];
    if (!type) return whole;
    const inner = body.replace(/^> ?/gm, "").replace(/\n$/, "");
    return `:::${type}\n${inner}\n:::\n`;
  });
}

// 첫머리 목차: 같은 페이지 앵커 링크만으로 된 목록 줄이 이어진 덩어리.
function dropAnchorToc(text) {
  return text.replace(/(?:^- (?:\[[^\]]+\]\(#[^)]+\)(?: · )?)+\n)+\n?/m, "");
}

// 첫 문단 → 한두 문장의 설명. 표·목록·코드·HTML·알림이 아닌 첫 덩어리를 골라 마크다운 표시를 걷어 냅니다.
function describe(body) {
  const first = body
    .split(/\n{2,}/)
    .map((chunk) => chunk.trim())
    // 코드 블록(```)은 건너뛰되, 인라인 코드(`이름`)로 시작하는 문단은 씁니다.
    .find((chunk) => chunk && !/^([|#<>:-]|```|\d+\.)/.test(chunk));
  if (!first) return undefined;
  const plain = first
    .replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1")
    // 굵게(**)와 인라인 코드 표시만 걷습니다. 밑줄은 식별자(calculate_four_pillars)의 일부입니다.
    .replace(/[`*]/g, "")
    .replace(/\s+/g, " ")
    .trim();
  if (plain.length <= 160) return plain;
  // 160자 안에서 끝나는 마지막 문장까지.
  const cut = plain.slice(0, 160);
  const end = Math.max(cut.lastIndexOf("다. "), cut.lastIndexOf("다."));
  return end > 40 ? cut.slice(0, end + 2) : `${cut.trimEnd()}…`;
}

function transform(text, fromFile, titleOverride) {
  let body = text.replace(/\r\n/g, "\n");
  if (fromFile === "README.md") body = body.slice(body.indexOf("</div>") + "</div>".length);
  const h1 = body.match(/^# (.+)$/m);
  const title = titleOverride ?? (h1 ? h1[1].replace(/`/g, "").trim() : path.basename(fromFile, ".md"));
  if (h1) body = body.replace(h1[0], "");
  // 코드 블록 안은 건드리지 않습니다.
  const parts = body.split(/(^```[\s\S]*?^```)/m);
  body = parts
    .map((part, i) => (i % 2 === 1 ? part : rewriteLinks(splitPictures(convertAlerts(dropAnchorToc(part))), fromFile)))
    .join("");
  const editUrl = `https://github.com/${SLUG}/edit/develop/${fromFile}`;
  const description = describe(body);
  const front =
    `---\ntitle: ${JSON.stringify(title)}\n` +
    (description ? `description: ${JSON.stringify(description)}\n` : "") +
    `editUrl: ${JSON.stringify(editUrl)}\n---\n`;
  return front + body.replace(/^\n+/, "\n");
}

for (const [from, { out, title }] of Object.entries(PAGES)) {
  const dest = path.join(CONTENT, out);
  await mkdir(path.dirname(dest), { recursive: true });
  await writeFile(dest, transform(await readFile(path.join(REPO, from), "utf8"), from, title));
}

// 그림: assets/ 를 통째로 public/assets/ 로. 헤더 로고는 Astro 가 가져다 쓰므로 src/assets/ 로,
// 파비콘은 Starlight 가 찾는 public/favicon.svg 로 복사합니다. 원본은 언제나 저장소의 assets/ 입니다.
const LOGO = path.join(REPO, ASSETS, "logo");
await rm(path.join(SITE, "public/assets"), { recursive: true, force: true });
await cp(path.join(REPO, ASSETS), path.join(SITE, "public/assets"), {
  recursive: true,
  filter: (src) => !src.startsWith(path.join(REPO, ASSETS, "src")),
});
await mkdir(path.join(SITE, "src/assets"), { recursive: true });
// 헤더 로고(가로 조합 두 벌)와, 첫 화면·푸터가 글자로 넣어 테마 색을 입히는 원본(기본형 가로 조합·심볼).
for (const name of ["pysaju-lockup.svg", "pysaju-lockup-dark.svg", "pysaju-mark.svg"]) {
  await cp(path.join(LOGO, name), path.join(SITE, "src/assets", name));
}
await cp(path.join(LOGO, "favicon.svg"), path.join(SITE, "public/favicon.svg"));

// Astro 의 콘텐츠 캐시를 버립니다. 캐시는 마크다운 원문이 같으면 렌더 결과를 다시 쓰는데, 그 결과에는 코드 블록
// 스타일 파일의 해시가 박혀 있습니다. 그래서 astro.config.mjs 의 expressiveCode 같은 설정만 바꾸면 동기화한 문서가
// 이미 없는 스타일을 가리켜 코드 블록이 가로 스크롤 없이 판면 밖으로 넘칩니다. 개발 서버를 백그라운드로 띄우면
// `astro dev --force` 도 이 캐시를 지우지 못했습니다. 문서를 다시 만드는 이 스크립트가 캐시도 같이 지웁니다.
await rm(path.join(SITE, ".astro/data-store.json"), { force: true });
console.log(`synced ${Object.keys(PAGES).length} pages and ${ASSETS}/ (base ${BASE || "/"})`);
