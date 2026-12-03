// Original vector placeholders shared by both renderers.
const svg = (width, height, content) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">${content}</svg>`;

const themes = {
  day: {
    sky: ['#b6d6c9', '#f4ebbd'], water: ['#72b9a7', '#287e7b'],
    far: '#91ae8e', near: '#597e5c', bank: '#385f49', reed: '#315941',
    line: '#bce0bd', cloud: '#fff1cb', light: '#ffecaa',
  },
  night: {
    sky: ['#222c49', '#465569'], water: ['#346575', '#1b414f'],
    far: '#516676', near: '#344e5c', bank: '#274954', reed: '#1e3942',
    line: '#84b0ab', cloud: '#7e8995', light: '#ffedb7',
  },
};

function backdrop(night) {
  const palette = themes[night ? 'night' : 'day'];
  const { sky, water, far, near, bank, reed, line, cloud, light } = palette;
  const skyMarks = night
    ? `<g fill="${light}" opacity=".78">
        <circle cx="102" cy="82" r="2"/><circle cx="184" cy="55" r="2.5"/><circle cx="291" cy="94" r="1.5"/>
        <circle cx="489" cy="69" r="2"/><circle cx="623" cy="125" r="2"/><circle cx="865" cy="63" r="2"/>
        <path d="M407 113v14m-7-7h14m476-11v12m-6-6h12" fill="none" stroke="${light}" stroke-width="2"/>
      </g><path d="M761 51a36 36 0 1 0 34 55 38 38 0 0 1-34-55" fill="${light}"/>`
    : `<circle cx="764" cy="79" r="51" fill="${light}" opacity=".4"/>
      <circle cx="764" cy="79" r="35" fill="${light}"/>
      <path d="M81 102c12-10 25-13 40-9 15-20 43-19 57 2 21-3 31 3 36 10H81zm278-24c8-7 20-10 33-7 13-15 33-12 42 2 14-3 27 1 33 7H359z"
        fill="${cloud}" opacity=".82"/>`;
  const reeds = (x, y, scale, mirror = 1) => `<g transform="translate(${x} ${y}) scale(${scale * mirror} ${scale})">
    <path d="M0 0q-3-52-24-91M9 0q-4-71 11-114M18 0q13-61 36-83M4 0q-31-51-55-57"
      fill="none" stroke="${reed}" stroke-width="5" stroke-linecap="round"/>
    <path d="M-22-90l-6-19m48-3 6-22m28 51 14-18" stroke="${night ? '#846b67' : '#885b3f'}" stroke-width="9" stroke-linecap="round"/>
    <path d="M6 0q-46-7-53-44 36 15 53 44M11 0q8-36 37-53-11 39-37 53M16 0q34-29 62-23-26 21-62 23"
      fill="${near}"/></g>`;
  return svg(960, 540, `
    <defs>
      <linearGradient id="sky" x2="0" y2="1"><stop stop-color="${sky[0]}"/><stop offset="1" stop-color="${sky[1]}"/></linearGradient>
      <linearGradient id="water" x2="0" y2="1"><stop stop-color="${water[0]}"/><stop offset="1" stop-color="${water[1]}"/></linearGradient>
    </defs>
    <path fill="url(#sky)" d="M0 0h960v288H0z"/>${skyMarks}
    <path fill="${far}" d="M0 185q77-29 157-3 103 34 180-17 93-61 178-19 87 43 164 12 163-66 281 9v117H0z"/>
    <path fill="${near}" d="M0 211q79-29 177 0 91 28 175-17 86-44 175-4 81 38 171 8 156-52 262 15v76H0z"/>
    <path fill="${bank}" d="M0 248q86-36 203 0 160 35 302-3 145-40 274-4 83 21 181-6v68H0z"/>
    <path fill="url(#water)" d="M0 278q97-16 216-10 124 12 273 2 175-17 307 3 74 9 164-4v271H0z"/>
    <path fill="none" stroke="${line}" opacity=".35" stroke-width="2.3" stroke-linecap="round"
      d="M98 298q80-7 140-4m67-8h115m246 8q55-4 112 1m-547 32q47-5 84-3m-135 23h42m446-16q74 5 135 1m-396 42q44 5 77 1m199 25q57-7 95-5m-621 31q41-5 92 0m405 32h134m-565 26q63-5 113-3m165 19q68 2 139-4"/>
    <g fill="${bank}" opacity=".25"><ellipse cx="127" cy="360" rx="43" ry="10"/><ellipse cx="819" cy="381" rx="44" ry="10"/>
      <ellipse cx="609" cy="475" rx="30" ry="7"/><ellipse cx="198" cy="466" rx="21" ry="5"/></g>
    ${reeds(47, 327, .77)}${reeds(904, 319, .66, -1)}
    <path fill="${bank}" d="M0 485q25-16 48 4 25 17 76 29l45 22H0zm960-30q-22-6-46 23-35 41-82 62h128z"/>
    ${reeds(38, 540, .95)}${reeds(917, 540, .99, -1)}
  `);
}

const leaf = svg(110, 64, `
  <ellipse cx="57" cy="42" rx="42" ry="11" fill="#174b48" opacity=".35"/>
  <path d="M12 39Q39 3 96 17 86 49 50 53 27 56 12 39Z" fill="#d3b54f" stroke="#6d672f" stroke-width="3"/>
  <path d="M12 39q40 2 69-17m-40 16-7-12m18 10 13 7m-1-11 4-10" fill="none" stroke="#746b31" stroke-width="2" stroke-linecap="round"/>
`);
const lily = svg(182, 85, `
  <ellipse cx="93" cy="62" rx="82" ry="17" fill="#153d39" opacity=".38"/>
  <path d="M90 43l58-24a82 30 0 1 0 16 31z" fill="#628f52" stroke="#335c42" stroke-width="3"/>
  <path d="M90 43 33 50m57-7L65 23m25 20-15 19" fill="none" stroke="#96b972" stroke-width="2" opacity=".75"/>
`);
const frog = svg(150, 112, `
  <path d="M40 83Q14 67 10 89q4 15 37 10m63-16q26-16 30 6-4 15-37 10" fill="#507c49" stroke="#294d39" stroke-width="3"/>
  <ellipse cx="75" cy="75" rx="42" ry="29" fill="#83ad56" stroke="#365940" stroke-width="3"/>
  <ellipse cx="75" cy="83" rx="27" ry="17" fill="#d8d798"/>
  <path d="M35 62q-9-12-5-26a21 21 0 0 1 40-8h12a21 21 0 0 1 39 8q5 14-5 26c-9 16-71 18-81 0z"
    fill="#9abc62" stroke="#365940" stroke-width="3"/>
  <circle cx="49" cy="36" r="12" fill="#f2e7ac"/><circle cx="100" cy="36" r="12" fill="#f2e7ac"/>
  <g fill="#294433"><circle cx="51" cy="37" r="6"/><circle cx="99" cy="37" r="6"/></g>
  <g fill="#d5aa70"><ellipse cx="43" cy="55" rx="8" ry="4"/><ellipse cx="108" cy="55" rx="8" ry="4"/></g>
  <path d="M61 55q14 13 29 0" fill="none" stroke="#365940" stroke-width="3" stroke-linecap="round"/>
`);
const ring = svg(128, 62, `
  <ellipse cx="64" cy="31" rx="60" ry="27" fill="none" stroke="#e5f2cf" stroke-width="3"/>
  <ellipse cx="64" cy="31" rx="41" ry="17" fill="none" stroke="#e5f2cf" stroke-width="2.5" opacity=".68"/>
`);
const glow = svg(154, 112, `
  <ellipse cx="77" cy="58" rx="73" ry="49" fill="none" stroke="#ffedb2" stroke-width="4" stroke-dasharray="7 7"/>
`);
const leafContact = svg(123, 66, `
  <ellipse cx="61" cy="34" rx="58" ry="28" fill="none" stroke="#fff0b7" stroke-width="4" stroke-dasharray="7 7"/>
`);
const stone = svg(92, 64, `
  <path d="M8 43q7-25 26-30 19-8 35 8 10 6 15 25-2 9-19 9H28Q11 55 8 43Z"
    fill="#aaa899" stroke="#514f4b" stroke-width="4"/>
  <path d="M24 34q11-14 26-12" fill="none" stroke="#dfd8bc" stroke-width="4" stroke-linecap="round"/>
`);

const imageSource = (source) => `data:image/svg+xml;charset=utf-8,${encodeURIComponent(source)}`;
export const activityArt = { frog: imageSource(frog), lily_pad: imageSource(lily), stone: imageSource(stone) };
export const lifeCycleArt = {
  frog_eggs: imageSource(svg(150, 112, `
    <g fill="#d4e8ad" stroke="#628163" stroke-width="3">
      <circle cx="53" cy="48" r="22"/><circle cx="84" cy="40" r="21"/>
      <circle cx="105" cy="65" r="22"/><circle cx="72" cy="72" r="23"/><circle cx="41" cy="75" r="18"/>
    </g><g fill="#385044"><circle cx="51" cy="48" r="7"/><circle cx="84" cy="39" r="7"/>
      <circle cx="107" cy="66" r="7"/><circle cx="71" cy="73" r="7"/><circle cx="38" cy="76" r="6"/></g>`)),
  tadpole: imageSource(svg(150, 112, `
    <path d="M70 43q32-22 65-13-22 9-37 29-9 15-29 14z" fill="#83a469" stroke="#415b44" stroke-width="4"/>
    <ellipse cx="53" cy="57" rx="29" ry="25" fill="#506e4d" stroke="#344f42" stroke-width="4"/>
    <circle cx="40" cy="52" r="6" fill="#eee5a7"/><circle cx="40" cy="52" r="3" fill="#233f35"/>`)),
  froglet: imageSource(svg(150, 112, `
    <path d="M95 53q19-11 37-8-9 12-31 22z" fill="#759a62" stroke="#355746" stroke-width="3"/>
    <path d="M55 66l-17 18-14-2m42-14-5 22-14 2m39-19 15 15 14-5m-21-21 20 4 9-7" fill="none" stroke="#496c4a" stroke-width="8" stroke-linecap="round"/>
    <ellipse cx="74" cy="55" rx="29" ry="22" fill="#85ad5e" stroke="#355746" stroke-width="4"/>
    <circle cx="49" cy="48" r="12" fill="#a9be69" stroke="#355746" stroke-width="3"/>
    <circle cx="48" cy="47" r="5" fill="#344f42"/>`)),
  adult_frog: activityArt.frog,
};
export const routeReeds = imageSource(svg(76, 67, `
  <path d="M32 61 22 16m18 45 2-53m5 53 15-36M31 58 12 40m34 18 17-13" fill="none" stroke="#396249" stroke-width="5" stroke-linecap="round"/>
  <path d="m21 12-3-6m24-1v9m20 8 4-9" stroke="#895b41" stroke-width="8" stroke-linecap="round"/>`));
export const illustrations = {
  day: backdrop(false), night: backdrop(true), lily, leaf, frog, ring, 'frog-glow': glow, 'leaf-contact': leafContact,
};

export async function loadIllustrations() {
  const entries = await Promise.all(Object.entries(illustrations).map(async ([name, source]) => {
    const image = new Image();
    image.src = imageSource(source);
    await image.decode();
    return [name, image];
  }));
  return Object.fromEntries(entries);
}
