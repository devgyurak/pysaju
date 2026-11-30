// @ts-check
import starlight from "@astrojs/starlight";
import { defineConfig } from "astro/config";

// 사이트를 어디서 내보내는지. 기본값은 운영 — 자기 도메인의 루트입니다. 다른 곳의 하위 경로로 내보낼
// 때만 SITE_BASE(와 SITE_URL)를 주세요. 예: GitHub 프로젝트 페이지라면 "/pysaju".
// scripts/sync-docs.mjs 와 scripts/check-links.mjs 가 같은 SITE_BASE 를 읽어, 고쳐 쓴 링크와 검사하는
// 링크가 Astro 가 내보내는 경로와 언제나 같습니다.
const site = process.env.SITE_URL ?? "https://pysaju.devgyurak.com";
const base = process.env.SITE_BASE ?? "/";
const root = `${site}${base.replace(/\/?$/, "/")}`;
const ogAlt =
  "pysaju — 파이썬으로 사주팔자를 계산합니다. 1987년 3월 8일 07:40 의 명식 壬辰·丙辰·癸卯·丁卯, 일간 丙 만 주황 동그라미.";

export default defineConfig({
  site,
  base,
  integrations: [
    starlight({
      title: "pysaju",
      // 로고는 저장소의 assets/logo/ 가 원본입니다. sync-docs.mjs 가 src/assets/ 로 복사합니다.
      logo: {
        light: "./src/assets/pysaju-lockup.svg",
        dark: "./src/assets/pysaju-lockup-dark.svg",
        replacesTitle: true,
      },
      description: "생년월일시로 사주팔자(四柱八字)를 계산하는 순수 파이썬 라이브러리.",
      defaultLocale: "root",
      locales: { root: { label: "한국어", lang: "ko" } },
      social: [{ icon: "github", label: "GitHub", href: "https://github.com/devgyurak/pysaju" }],
      // 공유 미리보기. 카드(assets/og-image.png, 원본 assets/src/og-image.html)는 1200×630 — 페이스북·링크드인·
      // 카카오톡·스레드가 권하는 1.91:1 이고 X 의 큰 카드(2:1)로 잘려도 내용이 남습니다. og:title·og:description·
      // og:url 은 Starlight 가 페이지마다 넣습니다(문서의 설명은 sync-docs.mjs 가 첫 문단에서 뽑음).
      head: [
        { tag: "meta", attrs: { property: "og:locale", content: "ko_KR" } },
        { tag: "meta", attrs: { property: "og:image", content: `${root}assets/og-image.png` } },
        { tag: "meta", attrs: { property: "og:image:secure_url", content: `${root}assets/og-image.png` } },
        { tag: "meta", attrs: { property: "og:image:type", content: "image/png" } },
        { tag: "meta", attrs: { property: "og:image:width", content: "1200" } },
        { tag: "meta", attrs: { property: "og:image:height", content: "630" } },
        { tag: "meta", attrs: { property: "og:image:alt", content: ogAlt } },
        { tag: "meta", attrs: { name: "twitter:card", content: "summary_large_image" } },
        { tag: "meta", attrs: { name: "twitter:image", content: `${root}assets/og-image.png` } },
        { tag: "meta", attrs: { name: "twitter:image:alt", content: ogAlt } },
        // 모바일 브라우저의 주소창 색을 종이·밤판에 맞춥니다.
        { tag: "meta", attrs: { name: "theme-color", content: "#fbf9f4", media: "(prefers-color-scheme: light)" } },
        { tag: "meta", attrs: { name: "theme-color", content: "#0e1728", media: "(prefers-color-scheme: dark)" } },
        { tag: "link", attrs: { rel: "apple-touch-icon", href: `${root.slice(site.length)}assets/logo/apple-touch-icon.png` } },
      ],
      sidebar: [
        {
          label: "시작하기",
          items: [
            { slug: "overview", label: "소개" },
            { slug: "four-pillars", label: "사주 계산" },
            { slug: "true-solar-time", label: "진태양시" },
            { slug: "calendar", label: "양력·음력과 24절기" },
          ],
        },
        {
          label: "참조",
          items: [
            { slug: "reference", label: "API 레퍼런스" },
            { slug: "accuracy", label: "정확도와 데이터 출처" },
          ],
        },
      ],
      // 랜딩 페이지만 site/ 에 있습니다. 동기화한 페이지는 자기 원본 파일을 editUrl 로 가집니다.
      editLink: { baseUrl: "https://github.com/devgyurak/pysaju/edit/develop/site/" },
      lastUpdated: false,
      // 글꼴: 한글·라틴은 Pretendard, Pretendard 에 없는 한자는 Noto Sans KR, 코드는 JetBrains Mono.
      customCss: [
        "@fontsource-variable/noto-sans-kr/wght.css",
        "pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css",
        "@fontsource/jetbrains-mono/400.css",
        "@fontsource/jetbrains-mono/500.css",
        "@fontsource/jetbrains-mono/600.css",
        "./src/styles/custom.css",
      ],
      // 코드 블록은 책의 예제처럼: 둥근 틀·창 장식 없이 괘선만. 색은 custom.css 의 토큰을 씁니다.
      expressiveCode: {
        themes: ["github-dark-default", "github-light-default"],
        useStarlightUiThemeColors: false,
        styleOverrides: {
          borderRadius: "0",
          borderWidth: "1px",
          borderColor: "var(--pj-rule)",
          codeBackground: "var(--pj-paper-2)",
          codeFontFamily: "var(--sl-font-mono)",
          codeFontSize: "0.875rem",
          codeLineHeight: "1.7",
          codePaddingBlock: "1.1rem",
          codePaddingInline: "1.35rem",
          uiFontFamily: "var(--sl-font)",
          frames: {
            shadowColor: "transparent",
            frameBoxShadowCssValue: "none",
            editorTabBarBackground: "var(--pj-paper-2)",
            editorActiveTabBackground: "var(--pj-paper-2)",
            editorActiveTabIndicatorTopColor: "transparent",
            editorActiveTabIndicatorBottomColor: "var(--pj-ink)",
            editorTabBarBorderBottomColor: "var(--pj-rule)",
            terminalTitlebarBackground: "var(--pj-paper-2)",
            terminalTitlebarBorderBottomColor: "var(--pj-rule)",
            terminalTitlebarDotsOpacity: "0",
            terminalBackground: "var(--pj-paper-2)",
            inlineButtonBorder: "var(--pj-rule)",
            inlineButtonForeground: "var(--pj-muted)",
            tooltipSuccessBackground: "var(--pj-ink)",
            tooltipSuccessForeground: "var(--pj-paper)",
          },
        },
      },
      components: {
        Header: "./src/components/Header.astro",
        Hero: "./src/components/Hero.astro",
        Footer: "./src/components/Footer.astro",
        ThemeSelect: "./src/components/ThemeToggle.astro",
      },
    }),
  ],
});
