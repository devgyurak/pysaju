# 프로젝트 사이트

랜딩 페이지와 문서 사이트는 [`site/`](../site/)에 있고 [Astro Starlight](https://starlight.astro.build)로
만듭니다. `site/` 에서 직접 쓰는 페이지는 랜딩(`site/src/content/docs/index.mdx`) 하나뿐입니다. 나머지는
빌드할 때 `site/scripts/sync-docs.mjs` 가 저장소의 `README.md` 와 `docs/` 에서 만들고, 그림은 `assets/` 에서
복사합니다 — 사이트를 고치려면 `README.md`·`docs/`·`assets/` 를 고치세요. 만든 파일은 gitignore 되어 있습니다.

| 원본 | 사이트 경로 |
| --- | --- |
| `README.md` | `/overview/` (소개) |
| `docs/four-pillars.md` | `/four-pillars/` |
| `docs/true-solar-time.md` | `/true-solar-time/` |
| `docs/calendar.md` | `/calendar/` |
| `docs/accuracy.md` | `/accuracy/` |
| `docs/reference.md` | `/reference/` |
| `assets/` (`src/` 제외) | `/assets/` · 헤더 로고 · 첫 화면·푸터의 로고 · 파비콘 |

페이지를 더하려면 `sync-docs.mjs` 의 `PAGES` 와 `site/astro.config.mjs` 의 `sidebar` 에 함께 적습니다. 동기화할
때 하는 일(제목 옮기기, README 머리 지우기, GitHub 알림 → Starlight 알림, `<picture>` 를 사이트의 테마 버튼을
따르는 두 그림으로 나누기, 저장소 링크 고쳐 쓰기)은 그 스크립트 머리말에 있습니다.

## 디자인

역서(曆書)처럼 짠 편집형입니다. 종이 바탕에 쪽빛 잉크, 가는 괘선. 글꼴은 Pretendard 하나를 굵기와 자간으로
나눠 쓰고, Pretendard 에 없는 한자는 Noto Sans KR, 코드는 JetBrains Mono 입니다(명식 카드처럼 한자도 고딕). 카드·둥근 상자·색 칠한 알림은 쓰지 않습니다. 색은 `assets/logo/README.md`
의 규정을 따릅니다 — 해(주황)는 일간 한 곳에만 쓰므로 Starlight 의 주황 caution 상자도 쪽빛으로 바꿨습니다.
토큰과 문서 페이지(헤더·사이드바·표·코드·알림)의 모양은 `site/src/styles/custom.css`, 코드 블록은
`site/astro.config.mjs` 의 `expressiveCode` 에 있습니다.

랜딩·머리·푸터는 `site/src/components/` 의 부품으로 짭니다.

| 부품 | 쓰임 |
| --- | --- |
| `Hero.astro` | 속표지(판권 줄·로고·제목·설치 한 줄)와 "圖一" 명식 도판. 로고는 `assets/logo/pysaju-lockup.svg` 를 글자 그대로 넣고 색만 테마 토큰으로 바꿉니다. 첫 화면은 한 흐름으로 등장합니다 — 판권 줄 → 로고(칸 → 글자 → 일간의 점) → 제목·소개·설치·바로가기 → 도판(칸 → 이름·풀이 → 마지막에 일간의 해). 움직임 줄이기 설정이면 전부 멈춥니다 |
| `Rubric.astro` | 用例·本文·目次 같은 작은 머리말 |
| `Chapter.astro` | 01·02·03 번호를 단 절. 오른쪽 여백의 숫자는 README·`docs/` 에 적힌 값만 씁니다 |
| `Contents.astro` | 점선으로 잇는 문서 목차 |
| `Header.astro` | Starlight 기본 머리에 좁은 화면용 테마 스위치를 더함(사이드바가 없는 첫 화면에는 모바일 메뉴가 없어서) |
| `ThemeToggle.astro` | 밝은·어두운 테마 스위치(Starlight 의 선택 상자 대신). 기본은 시스템 설정이고, 고른 테마가 시스템 설정과 같아지면 저장값을 비워 다시 시스템을 따릅니다. 저장 키는 Starlight 와 같은 `starlight-theme` |
| `Footer.astro` | 모든 페이지의 푸터. Starlight 기본 푸터(쪽 넘김·편집 링크) 아래에 로고 심볼·바로가기·자료 출처(`NOTICE` 요약)·저작권 |

명식 도판은 `assets/chart-*.png` 를 글자로 다시 짠 것입니다. 적힌 값은 pysaju 로 계산한 결과라, 계산 결과가
바뀌면 그림과 함께 고칩니다.

## 로컬에서 보기

Node 22 이상(`site/.nvmrc`).

```sh
cd site
npm ci
npm run dev        # http://localhost:4321/
```

랜딩은 고치는 대로 다시 그려집니다. 저장소 문서를 고쳤다면 `npm run sync` 로 다시 복사하세요. 배포본과 같은
빌드를 보려면 `npm run build && npm run preview`.

`npm run build` 는 동기화 → 빌드 → 내부 링크 검사 순서이고, 이 사이트 안의 없는 페이지·파일(`_astro/` 의 스타일
포함)·**앵커**로 가는 링크가 하나라도 있으면 실패합니다. 문서의 한글 앵커가 제목과 어긋나면 여기서 걸립니다.
`npm run check` 는 타입 검사입니다.

Astro 의 콘텐츠 캐시(`site/.astro/data-store.json`)는 `npm run sync` 가 매번 지웁니다(빌드는 `--force` 도 줍니다).
캐시된 문서는 코드 블록 스타일 파일의 해시를 들고 있어서, `astro.config.mjs` 의 코드 블록 설정만 바꾸면 이미 없는
스타일을 가리켜 코드 블록이 판면 밖으로 넘친 적이 있습니다. 백그라운드로 띄운 개발 서버에서는 `--force` 도 이
캐시를 지우지 못했습니다.

## 설정

| 변수 | 기본값 | 뜻 |
| --- | --- | --- |
| `SITE_URL` | `https://pysaju.devgyurak.com` | 사이트를 내보내는 출처(정규 주소, 사이트맵, 소셜 미리보기 그림 주소) |
| `SITE_BASE` | `/` | 그 출처 아래의 경로. 하위 경로로 내보낼 때만 줍니다(예: `/pysaju`) |

## 공유 미리보기

링크를 스레드·인스타그램·카카오톡·X·페이스북·링크드인에 붙이면 보이는 카드입니다.

| 항목 | 값 |
| --- | --- |
| 이미지 | `assets/og-image.png` 1200×630(1.91:1). X 의 큰 카드(2:1)로 잘려도 위아래 15px 만 빠집니다 |
| 이미지 원본 | `assets/src/og-image.html` — 사이트와 같은 글꼴을 `site/node_modules` 에서 읽으므로 `npm ci` 뒤에 찍습니다(명령은 파일 머리말). 명식 값이 바뀌면 다시 찍으세요 |
| 사이트 전체 | `site/astro.config.mjs` 의 `head` — `og:image`(크기·형식·대체 텍스트), `twitter:card`(`summary_large_image`), `og:locale`(`ko_KR`), 주소창 색 `theme-color` |
| 첫 화면 | `index.mdx` front matter 의 `head` 와 `description` — 제목 "pysaju — 파이썬으로 사주팔자를 계산합니다", `og:type` website |
| 문서 페이지 | 제목은 문서의 H1, 설명은 `sync-docs.mjs` 가 첫 문단에서 뽑습니다(160자 안의 마지막 문장까지) |

카카오톡·페이스북은 미리보기를 오래 캐시합니다. 이미지나 설명을 바꾼 뒤에는 카카오 개발자 사이트의 공유 디버거,
페이스북의 공유 디버거에서 캐시를 지우세요.

## CI

`.github/workflows/site.yml` 이 `site/`·`README.md`·`docs/`·`assets/` 를 건드리는 PR·push 에서
`npm ci` → `npm audit`(운영 의존성, moderate 이상이면 실패) → `npm run build` 를 돌립니다. 경로 필터가 걸려
있어 필수 체크(`ci-ok`)는 아닙니다. 배포는 하지 않습니다.

## Cloudflare Workers 로 배포하기

정적 사이트라 Worker 스크립트 없이 Workers 정적 에셋(`site/wrangler.jsonc`)으로 내보냅니다. Cloudflare 가 이
저장소에서 직접 빌드하므로(Workers Builds) GitHub 에 Cloudflare 자격 증명을 두지 않고, 다른 브랜치마다
미리보기 주소가 생깁니다.

1. Cloudflare 대시보드 → **Workers & Pages → Create application → Import a repository** → `devgyurak/pysaju`.
2. 설정:

   | 항목 | 값 |
   | --- | --- |
   | Project name | `pysaju` (`site/wrangler.jsonc` 의 `name` 과 같아야 합니다) |
   | Production branch | `main` (`develop` 이 `main` 에 합쳐져야 사이트가 생깁니다) |
   | Build command | `npm run build` |
   | Deploy command | `npx wrangler deploy` |
   | Non-production branch deploy command | `npx wrangler versions upload` |
   | Path (고급 설정의 루트 디렉터리) | `/site` |

3. 빌드 변수(고급): `NODE_VERSION` = `22`. `SITE_URL`·`SITE_BASE` 는 기본값이 이 도메인과 루트라 주지 않아도
   됩니다.
4. 첫 배포 뒤: Worker → **Settings → Domains & Routes → Add → Custom domain** → `pysaju.devgyurak.com`.
   `devgyurak.com` 존이 Cloudflare 에 있으면 DNS 레코드와 인증서가 자동으로 만들어집니다. 레코드를 먼저 손으로
   만들지 마세요.

`wrangler` 는 고정된 dev 의존성이라 `npx wrangler` 는 잠긴 버전을 씁니다. 배포 없이 번들만 확인하려면
`npm run build && npx wrangler deploy --dry-run`.

`site/public/_headers` 가 Cloudflare 의 응답 헤더를 정합니다(프레임 금지, MIME 추측 금지, HSTS, 해시가 붙은
에셋의 영구 캐시). 글꼴(Pretendard, Noto Sans KR, JetBrains Mono)은 자체 호스팅이라 페이지를 열어도 제3자에게 요청이 가지
않습니다.
