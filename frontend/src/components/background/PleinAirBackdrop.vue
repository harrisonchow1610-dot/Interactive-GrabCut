<template>
  <div class="plein-air-backdrop" aria-hidden="true">
    <div class="plein-air-sky" />
    <svg class="plein-air-art" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="plein2-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#e8d5b3"/><stop offset=".46" stop-color="#d8d0b5"/><stop offset="1" stop-color="#aab39a"/>
        </linearGradient>
        <linearGradient id="plein2-far" x1="0" y1="0" x2=".2" y2="1">
          <stop offset="0" stop-color="#d0c6a7"/><stop offset="1" stop-color="#a4ad91"/>
        </linearGradient>
        <linearGradient id="plein2-mid" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#8e9a78"/><stop offset="1" stop-color="#657a60"/>
        </linearGradient>
        <linearGradient id="plein2-near" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#657b58"/><stop offset="1" stop-color="#344f3c"/>
        </linearGradient>
        <linearGradient id="plein2-water" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#8eaa9a"/><stop offset=".48" stop-color="#a8b7a3"/><stop offset="1" stop-color="#687e70"/>
        </linearGradient>
        <radialGradient id="plein2-sun">
          <stop offset="0" stop-color="#fff3cf" stop-opacity=".95"/><stop offset=".42" stop-color="#f6dfb1" stop-opacity=".55"/><stop offset="1" stop-color="#f6dfb1" stop-opacity="0"/>
        </radialGradient>
        <linearGradient id="plein2-reflection" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#f7e6bd" stop-opacity=".48"/><stop offset="1" stop-color="#f7e6bd" stop-opacity="0"/>
        </linearGradient>
        <filter id="plein2-soft"><feGaussianBlur stdDeviation="16"/></filter>
      </defs>
      <rect width="1600" height="900" fill="url(#plein2-sky)"/>
      <circle cx="1235" cy="172" r="250" fill="url(#plein2-sun)"/>
      <circle cx="1235" cy="172" r="43" fill="#f5e0b5" opacity=".48"/>
      <g class="plein-cloud cloud-one" fill="#fff5dc" opacity=".48">
        <path d="M-100 205c78-45 153-34 204-5 47-66 150-67 197-7 68-18 122 7 141 51 57 5 91 32 92 62H-100z"/>
      </g>
      <g class="plein-cloud cloud-two" fill="#fff4dc" opacity=".4">
        <path d="M930 265c53-44 117-36 157-8 42-53 129-57 171-10 62-18 122 12 131 54 58 8 89 33 93 58H900c-3-39 7-70 30-94z"/>
      </g>
      <path d="M0 535 100 424l78 53 112-171 84 108 126-164 94 116 124-191 120 151 103-99 110 121 96-85 119 116 107-70 127 111v280H0z" fill="url(#plein2-far)"/>
      <g class="mountain-sketch" fill="none" stroke="#777b62" stroke-linecap="round" stroke-linejoin="round">
        <path d="M82 518l91-88 34 21 84-126 40 48 112-142 74 92 109-155 91 117 112-81 99 110 82-72 97 103 91-53 102 91" stroke-width="3" opacity=".19"/>
        <path d="M280 506c82-34 132-26 197 2m151-33c74-24 128-22 191 5m112-27c58-18 104-12 151 9" stroke-width="2" opacity=".15"/>
      </g>
      <path d="m0 558 143-117 83 48 115-104 81 72 121-123 97 100 117-129 109 109 102-82 108 92 114-72 105 94 122-48v220H0z" fill="#c2c2a2" opacity=".72"/>
      <path d="M0 602c130-89 250-87 366-38 122 51 225-18 335-47 140-36 243 30 357 55 155 35 301-57 542-12v340H0z" fill="url(#plein2-mid)"/>
      <path d="M0 676c151-63 260-42 367-4 118 42 219 8 329-26 137-43 244-6 363 23 173 42 321-18 541-8v239H0z" fill="url(#plein2-water)"/>
      <g class="shore-sketch" fill="none" stroke="#e9e0c5" stroke-linecap="round" opacity=".25">
        <path d="M0 666c138-57 238-37 354 1 126 41 229 7 347-26 131-36 240-1 354 25 175 39 324-18 545-8" stroke-width="2"/>
        <path d="M65 690c91-25 162-23 240-2m392-24c77-20 148-19 222 0m345 13c82-17 148-14 222 3" stroke-width="1.6"/>
      </g>
      <path d="M1100 585c70 12 121 26 177 54 49 24 87 43 130 50-80-6-143-18-213-38-49-14-82-29-94-66z" fill="url(#plein2-reflection)" opacity=".9"/>
      <g class="plein-mist mist-back" fill="#fff0d3" opacity=".4" filter="url(#plein2-soft)">
        <path d="M-50 545c220-76 341 12 532-24 184-35 272-78 432-42 184 41 328-33 736-12v100H-50z"/>
      </g>
      <g class="plein-mist mist-front" fill="#f8edda" opacity=".34">
        <path d="M-30 654c177-48 269 28 431 0 160-28 273-54 424-21 153 32 249 0 399-12 150-12 275 20 419 1v78H-30z"/>
      </g>
      <g class="plein-water-lines" fill="none" stroke="#f7ebd2" stroke-linecap="round">
        <path d="M65 724c116-14 196-12 300 2m91-12c113-10 184-6 268 8m128-17c97-12 191-8 286 7m116-11c92-7 166-4 260 9" stroke-width="4" opacity=".42"/>
        <path d="M-20 773c111-10 175-6 251 5m92-5c141-15 221-9 343 6m123-9c122-12 199-5 296 7m97-9c120-12 224-5 374 8" stroke-width="2.5" opacity=".32"/>
        <path d="M188 826c89-6 149-4 220 5m128-9c95-8 174-3 249 7m123-7c108-8 188-2 264 7" stroke-width="2" opacity=".25"/>
        <path d="M1010 695c55-5 103-3 151 4m48 9c51-4 93-2 136 4m-512 31c67-5 118-3 166 3" stroke-width="5" opacity=".22"/>
      </g>
      <g class="plein-tree-line trees-left" fill="url(#plein2-near)" opacity=".9">
        <path d="M0 900V710l25-76 22 76v-50l20-59 20 59v-38l28-82 27 82v-56l21-58 20 58v-29l30-84 29 84v-46l24-68 24 68v409z"/>
        <path d="M90 900V802l18-45 17 45v-31l21-52 21 52v-35l22-58 23 58v-31l19-46 19 46v195z" opacity=".8"/>
      </g>
      <g class="plein-tree-line trees-right" fill="url(#plein2-near)" opacity=".88">
        <path d="M1330 900V720l20-59 19 59v-43l23-66 23 66v-33l28-82 28 82v-48l22-63 22 63v-34l28-77 28 77v-50l22-61 22 61v378z"/>
      </g>
      <g class="fine-trees" fill="#3d5940" opacity=".42">
        <path d="M260 900V795l18-48 18 48v-35l22-57 22 57v-37l20-53 21 53v-32l20-52 20 52v222z"/>
        <path d="M1160 900V790l17-46 17 46v-34l21-56 21 56v-29l20-54 20 54v-26l18-46 19 46v199z"/>
      </g>
    </svg>
    <div class="plein-air-light-beam" />
    <div class="plein-air-light-bloom" />
    <div class="plein-air-water-glint" />
    <div class="plein-air-paper-grain" />
    <div class="plein-air-warm-wash" />
  </div>
</template>

<style scoped>
.plein-air-backdrop{position:absolute;z-index:0;inset:0;overflow:hidden;pointer-events:none;opacity:1;isolation:isolate;background:linear-gradient(180deg,#e7d5b6 0%,#aab39a 55%,#607765 100%)}
.plein-air-sky{position:absolute;inset:-2%;background:radial-gradient(ellipse at 76% 18%,#fff0c9a8,transparent 32%),linear-gradient(180deg,#ead9bd 0%,#d8d0b5 42%,#a4b09a 100%);filter:blur(2px);transform:scale(1.02)}
/* Keep the landscape intentionally soft so the foreground workbench remains the visual focus. */
.plein-air-art{position:absolute;inset:-3% -2%;width:104%;height:106%;opacity:.96;filter:blur(1.35px) saturate(.88) contrast(.96);transform-origin:center bottom;animation:plein-air-breathe 36s ease-in-out infinite alternate;will-change:transform,filter}
.plein-air-light-beam{position:absolute;z-index:2;inset:-35% -22%;pointer-events:none;opacity:.38;mix-blend-mode:screen;filter:blur(30px);background:linear-gradient(112deg,transparent 30%,#fff0c34a 43%,#fff8df88 49%,#e9f2d34a 55%,transparent 68%);transform:translate3d(-16%,0,0) rotate(-5deg);animation:plein-light-travel 34s cubic-bezier(.42,0,.25,1) infinite alternate;will-change:transform,opacity}
.plein-air-light-bloom{position:absolute;z-index:2;inset:-12%;pointer-events:none;opacity:.52;mix-blend-mode:screen;filter:blur(26px);background:radial-gradient(ellipse at 76% 19%,#fff4d58a 0%,#f9e7bf42 18%,transparent 42%),radial-gradient(ellipse at 24% 72%,#dce9cf30 0%,transparent 35%);animation:plein-light-pulse 15s ease-in-out infinite alternate;will-change:opacity,transform}
.plein-air-water-glint{position:absolute;z-index:2;left:42%;right:4%;top:70%;height:14%;pointer-events:none;opacity:.28;filter:blur(14px);mix-blend-mode:screen;background:linear-gradient(90deg,transparent,#fff3d18a 35%,#fff9e7b0 52%,#fff0cf55 68%,transparent);transform:translateX(-8%);animation:plein-water-glint 19s ease-in-out infinite alternate}
.plein-cloud{transform-box:fill-box;transform-origin:center;animation:plein-cloud-drift 58s ease-in-out infinite alternate}
.cloud-two{animation-duration:72s;animation-direction:alternate-reverse}
.plein-mist{transform-box:fill-box;animation:plein-mist-drift 42s ease-in-out infinite alternate}
.mist-front{animation-duration:51s;animation-direction:alternate-reverse}
.plein-water-lines{animation:plein-water-shimmer 18s ease-in-out infinite alternate}
.mountain-sketch,.shore-sketch{transform-box:fill-box;animation:plein-sketch-drift 38s ease-in-out infinite alternate}
.plein-tree-line{transform-box:fill-box;transform-origin:50% 100%;animation:plein-tree-sway 26s ease-in-out infinite alternate}
.trees-right{animation-duration:31s;animation-direction:alternate-reverse}
.fine-trees{transform-box:fill-box;transform-origin:50% 100%;animation:plein-tree-sway 23s ease-in-out infinite alternate}
.plein-air-paper-grain{position:absolute;z-index:3;inset:0;opacity:.12;background:repeating-linear-gradient(178deg,transparent 0 8px,#fff4dc 9px,transparent 10px 19px);mix-blend-mode:soft-light;pointer-events:none}
.plein-air-warm-wash{position:absolute;z-index:4;inset:0;background:linear-gradient(90deg,#6e54301c,transparent 25%,transparent 75%,#31452b20),linear-gradient(180deg,#fff2d01c,transparent 42%,#334c3b18);pointer-events:none}
@keyframes plein-air-breathe{from{transform:scale(1) translateY(0);filter:blur(1.2px) saturate(.86) contrast(.96)}to{transform:scale(1.035) translateY(-.6%);filter:blur(1.55px) saturate(.92) contrast(.97)}}
@keyframes plein-light-travel{0%{transform:translate3d(-18%,1%,0) rotate(-7deg);opacity:.2}45%{opacity:.48}100%{transform:translate3d(20%,-2%,0) rotate(-2deg);opacity:.3}}
@keyframes plein-light-pulse{0%{opacity:.34;transform:scale(.98) translate3d(0,0,0)}100%{opacity:.62;transform:scale(1.06) translate3d(-.5%,.4%,0)}}
@keyframes plein-water-glint{0%{transform:translateX(-12%) scaleX(.82);opacity:.16}100%{transform:translateX(13%) scaleX(1.08);opacity:.38}}
@keyframes plein-cloud-drift{from{translate:-1.5% 0}to{translate:2.8% 1.3%}}
@keyframes plein-mist-drift{from{translate:-1.7% 0;opacity:.58}to{translate:2.8% -1.3%;opacity:1}}
@keyframes plein-water-shimmer{from{translate:-.5% 0;opacity:.72}to{translate:.8% 0;opacity:1}}
@keyframes plein-tree-sway{from{transform:skewX(-.2deg)}to{transform:skewX(.22deg)}}
@keyframes plein-sketch-drift{from{opacity:.65;translate:0 0}to{opacity:1;translate:.3% -.15%}}
@media(max-width:760px){.plein-air-art{opacity:.82;filter:blur(1.1px) saturate(.72) contrast(.94)}.plein-air-light-beam{opacity:.22;filter:blur(24px)}}
@media(prefers-reduced-motion:reduce){.plein-air-art,.plein-cloud,.plein-mist,.plein-water-lines,.plein-tree-line,.fine-trees,.plein-air-light-beam,.plein-air-light-bloom,.plein-air-water-glint{animation:none!important}}
</style>
