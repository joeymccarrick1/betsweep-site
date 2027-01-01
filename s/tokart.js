/* BetSweep: Scraps, full body, dressed from the Locker (tokens_data.py holds the list). window.bsScraps.svg(look, width) -> an <svg>.
   look = {face, top, legs, feet, hand, scene}; anything missing is his own plain tee, shorts and sneakers. Loaded only where he is drawn. */
(function(){
  var K = '#0D171E', F = '#5E7A8C', C = '#F1E8D7', R = '#D7332A', Y = '#E6B94F', N = 0;
  var S = ' stroke="' + C + '" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"';
  var TOP = 'M150 276C116 290 96 330 88 388L122 398L138 352V436H262V352L278 398L312 388C304 330 284 290 250 276Z';
  var TEE = 'M150 276C122 288 104 314 94 350L134 366L138 352V436H262V352L266 366L306 350C296 314 278 288 250 276Z';
  var LEG = 'M146 420H254L262 512H210L200 454L190 512H138Z', SHORT = 'M146 420H254L262 474H206L200 448L194 474H138Z';
  function p(d, f, x){ return '<path d="' + d + '" fill="' + f + '"' + (x == null ? S : x) + '/>'; }
  function l(d, c, w, x){ return '<path d="' + d + '" fill="none" stroke="' + c + '" stroke-width="' + w + '" stroke-linecap="round" stroke-linejoin="round"' + (x || '') + '/>'; }
  function arms(c){ return l('M108 352L102 392M292 352L298 392', F, 26) ; }
  /* a pattern kept inside a piece of cloth */
  function cut(d, inner){ var i = 'bsc' + (++N); return '<clipPath id="' + i + '"><path d="' + d + '"/></clipPath><g clip-path="url(#' + i + ')">' + inner + '</g>'; }
  function line(d){ return '<path d="' + d + '" fill="none"' + S + '/>'; }
  var T = {
    '': function(){ return arms() + p(TEE, '#FFFDF6', ' stroke="#C9C0AC" stroke-width="5" stroke-linejoin="round"'); },
    't-hood': function(){ return p(TOP, R) + l('M160 436V404H240V436', K, 5, ' opacity=".5"') + l('M186 292V326M214 292V326', C, 5); },
    't-jersey': function(){ return arms() + cut(TEE, p(TEE, '#1F6FB2', '') + '<path d="M80 352H320V372H80Z" fill="' + Y + '"/><path d="M138 410H262V420H138Z" fill="' + Y + '"/>') + line(TEE) + '<text x="200" y="404" text-anchor="middle" font-family="Barlow Condensed,Impact,sans-serif" font-weight="800" font-size="62" fill="#fff">27</text>'; },
    't-flannel': function(){ var g = ''; for(var i = 0; i < 9; i++) g += '<path d="M' + (92 + i * 28) + ' 270V440" stroke="#5B1712" stroke-width="10" opacity=".75"/><path d="M80 ' + (286 + i * 24) + 'H320" stroke="#5B1712" stroke-width="9" opacity=".6"/><path d="M' + (106 + i * 28) + ' 270V440" stroke="' + Y + '" stroke-width="2.5" opacity=".8"/>';
      return cut(TOP, p(TOP, '#B23A2A', '') + g) + line(TOP) + l('M200 290V434', C, 5) + p('M176 278L200 306L224 278Z', C, ''); },
    't-island': function(){ var g = ''; [[120, 320], [168, 304], [232, 318], [282, 334], [158, 372], [214, 366], [246, 410], [180, 420], [130, 350]].forEach(function(a, i){ var c = i % 2 ? '#F7B733' : '#FF6F61'; for(var k = 0; k < 5; k++) g += '<ellipse cx="' + a[0] + '" cy="' + (a[1] - 9) + '" rx="5" ry="9" fill="' + c + '" transform="rotate(' + k * 72 + ' ' + a[0] + ' ' + a[1] + ')"/>'; g += '<circle cx="' + a[0] + '" cy="' + a[1] + '" r="3.5" fill="#fff"/>'; });
      return arms() + cut(TEE, p(TEE, '#147A78', '') + g) + line(TEE) + p('M174 276L200 320L226 276Z', C, '') + l('M200 322V434', C, 4); },
    't-track': function(){ return cut(TOP, p(TOP, '#1E6B4B', '') + '<path d="M138 276H262V322H138Z" fill="#164F38"/>') + l('M112 312L98 386M288 312L302 386', C, 6) + l('M124 314L112 390M276 314L288 390', C, 6) + line(TOP) + l('M200 292V434', C, 6) + p('M168 272H232L226 296H174Z', '#164F38'); },
    't-varsity': function(){ return p(TOP, '#EFE6D3') + p('M146 280H254V436H146Z', '#7A1F2B') + l('M200 296V434', C, 5) + [318, 348, 378, 408].map(function(y){ return '<circle cx="210" cy="' + y + '" r="4.5" fill="' + Y + '"/>'; }).join('') + l('M146 428H254M92 380L124 390M308 380L276 390', Y, 8) + '<text x="170" y="356" text-anchor="middle" font-family="Barlow,Georgia,serif" font-style="italic" font-weight="800" font-size="40" fill="' + Y + '">S</text>'; },
    't-puffer': function(){ return cut(TOP, p(TOP, '#E0812E', '') + [306, 334, 362, 390, 418].map(function(y){ return l('M76 ' + y + 'Q140 ' + (y + 12) + ' 200 ' + y + 'T324 ' + y, '#9C4F12', 5); }).join('')) + line(TOP) + l('M200 288V434', C, 6) + p('M160 262H240L248 292H152Z', '#E0812E'); },
    't-tux': function(){ return p(TOP, '#15202A') + p('M172 276L200 372L228 276Z', '#FFFDF6', '') + l('M170 278L198 378V434M230 278L202 378', '#3A4B58', 5) + p('M200 300L178 288V314ZM200 300L222 288V314Z', R, '') + [330, 352].map(function(y){ return '<circle cx="200" cy="' + y + '" r="3.5" fill="' + K + '"/>'; }).join('') + '<path d="M228 322L246 318L244 332Z" fill="' + R + '"/>'; },
    't-gold': function(){ return p(TOP, Y) + p('M174 276L200 360L226 276Z', '#FFFDF6', '') + l('M172 278L198 372V434M228 278L202 372', '#9A7420', 6) + '<path d="M230 314h22v16q0 10-11 14q-11-4-11-14z" fill="#FFF6DA" stroke="#9A7420" stroke-width="3"/>' + l('M196 284L192 350L200 364L208 350L204 284', K, 1) + p('M194 290H206L209 348L200 362L191 348Z', K, ''); },
    't-legend': function(){ return cut(TOP, p(TOP, '#5A2A86', '') + l('M150 280V440M250 280V440', Y, 12)) + line(TOP) + p('M150 272C170 300 230 300 250 272L268 300C240 336 160 336 132 300Z', '#FFFDF6') + [[160, 306], [184, 318], [216, 318], [240, 306]].map(function(a){ return '<path d="M' + a[0] + ' ' + (a[1] - 7) + 'v11" stroke="' + K + '" stroke-width="5" stroke-linecap="round"/>'; }).join('') + p('M138 404H262V428H138Z', Y) + '<circle cx="200" cy="416" r="18" fill="#FFF6DA" stroke="#9A7420" stroke-width="5"/>'; }
  };
  var L = {
    '': function(){ return l('M164 470L158 510M236 470L242 510', F, 24) + p(SHORT, '#4A5C68'); },
    'l-jeans': function(){ return p(LEG, '#2F5D8C') + l('M152 430V504M248 430V504', '#86B2DA', 3, ' stroke-dasharray="7 6"') + l('M176 424Q172 440 158 440M224 424Q228 440 242 440', '#86B2DA', 3); },
    'l-jogger': function(){ return p(LEG, '#7B868E') + l('M140 502H190M210 502H260', '#525C64', 10) + l('M192 428V446M208 428V446', C, 4); },
    'l-cargo': function(){ return p(LEG, '#6B7248') + p('M142 458H168V484H140Z', '#565C38', ' stroke="#8F966A" stroke-width="3"') + p('M232 458H258L260 484H232Z', '#565C38', ' stroke="#8F966A" stroke-width="3"'); },
    'l-stripe': function(){ return p(LEG, '#F4EFE2', ' stroke="#C9C0AC" stroke-width="5" stroke-linejoin="round"') + l('M154 430L147 506M246 430L253 506', R, 9); },
    'l-suit': function(){ return p(LEG, '#15202A') + l('M168 434L164 508M232 434L236 508', '#3A4B58', 4); },
    'l-legend': function(){ return p(LEG, '#3C1B5C') + l('M154 430L147 506M246 430L253 506', Y, 9); }
  };
  var SH = 'M134 508H192V534H116C114 518 122 510 134 508ZM266 508H208V534H284C286 518 278 510 266 508Z', BT = 'M138 478H192V534H112C112 516 124 510 138 506ZM262 478H208V534H288C288 516 276 510 262 506Z';
  var E = {
    '': function(){ return p(SH, '#FFFDF6', ' stroke="#C9C0AC" stroke-width="5" stroke-linejoin="round"') + l('M118 530H190M210 530H282', '#8B949A', 5); },
    's-high': function(){ return p(BT, R) + l('M116 530H190M210 530H284', '#fff', 7) + l('M150 490H176M148 500H174M250 490H224M252 500H226', '#fff', 4); },
    's-slides': function(){ return l('M146 520H188M212 520H254', F, 20) + l('M118 532H192M208 532H282', K, 10) + l('M140 512Q160 500 184 512M216 512Q240 500 260 512', '#1F6FB2', 13) + l('M118 538H192M208 538H282', C, 3); },
    's-cleats': function(){ return p(SH, '#3DCB8C') + l('M150 514L172 526M250 514L228 526', K, 5) + l('M126 538V543M150 538V543M178 538V543M222 538V543M250 538V543M274 538V543', C, 6); },
    's-boots': function(){ return p(BT, '#8A5A34') + l('M146 490Q164 502 184 490M254 490Q236 502 216 490', Y, 4) + l('M116 531H190M210 531H284', '#4E2F17', 7); },
    's-gold': function(){ return p(BT, Y) + l('M116 530H190M210 530H284', '#FFF6DA', 7) + l('M150 490H176M148 500H174M250 490H224M252 500H226', '#9A7420', 4); },
    's-legend': function(){ return p(BT, '#5A2A86') + l('M142 484H190M210 484H258', Y, 8) + l('M116 531H190M210 531H284', Y, 6); }
  };
  var H = {
    '': function(){ return ''; },
    'h-foot': function(){ return '<ellipse cx="316" cy="414" rx="38" ry="24" transform="rotate(-25 316 414)" fill="#8A4B2A"' + S + '/>' + l('M300 421L332 407M308 412L312 422M318 408L322 418', C, 4); },
    'h-hoop': function(){ return '<circle cx="318" cy="416" r="33" fill="#D9742B"' + S + '/>' + l('M285 416H351M318 383V449M296 391Q310 416 296 441M340 391Q326 416 340 441', K, 4); },
    'h-corn': function(){ return p('M292 388H346L338 448H300Z', '#FFFDF6') + l('M306 392L310 444M332 392L328 444', R, 8) + [[296, 380], [312, 370], [328, 372], [342, 382], [320, 382]].map(function(a){ return '<circle cx="' + a[0] + '" cy="' + a[1] + '" r="11" fill="#FFE9A8" stroke="#D8B24A" stroke-width="3"/>'; }).join(''); },
    'h-finger': function(){ return '<g transform="rotate(12 316 380)">' + p('M288 410V342C288 334 296 330 302 334V284C302 268 326 268 326 284V330C346 326 352 342 352 352V400C352 416 340 424 326 424H302C292 424 288 418 288 410Z', '#1F6FB2') + '<text x="320" y="392" text-anchor="middle" font-family="Barlow Condensed,Impact,sans-serif" font-weight="800" font-size="40" fill="#fff">1</text></g>'; },
    'h-flag': function(){ return l('M300 452L330 250', C, 10) + l('M300 452L330 250', '#8A5A34', 5) + p('M330 252C356 240 366 266 394 252L386 312C360 326 348 300 322 312Z', R) + '<text x="357" y="298" text-anchor="middle" font-family="Barlow,Georgia,serif" font-style="italic" font-weight="800" font-size="34" fill="' + C + '">S</text>'; },
    'h-cup': function(){ return l('M288 364C270 364 272 396 296 396M348 364C366 364 364 396 340 396', Y, 8) + p('M286 350H350C350 394 338 410 326 414V430H344V446H292V430H310V414C298 410 286 394 286 350Z', Y, ' stroke="#FFF6DA" stroke-width="5" stroke-linejoin="round"') + '<path d="M318 362l5 11 12 1-9 8 3 12-11-6-11 6 3-12-9-8 12-1z" fill="#FFF6DA"/>'; }
  };
  /* scenes fill the whole card behind him */
  var B = {
    '': function(){ return ''; },
    'b-night': function(){ return '<rect width="400" height="560" fill="#0B1730"/><path d="M0 330H400V470H0Z" fill="#16264A"/>' + dots('#8fa6d8', 330, 462) + '<path d="M0 462H400V560H0Z" fill="#1E6B3E"/>' + l('M60 560L110 462M200 560V462M340 560L290 462', '#CFE8D6', 4, ' opacity=".7"') + [70, 330].map(function(x){ return l('M' + x + ' 330V150', '#8B949A', 7) + '<rect x="' + (x - 46) + '" y="112" width="92" height="42" rx="5" fill="#CBD5DB"/>' + [-30, -10, 10, 30].map(function(d){ return '<circle cx="' + (x + d) + '" cy="133" r="8" fill="#FFF8D6"/>'; }).join('') + '<path d="M' + (x - 46) + ' 154L' + (x - 120) + ' 470H' + (x + 120) + 'L' + (x + 46) + ' 154Z" fill="#FFF8D6" opacity=".09"/>'; }).join(''); },
    'b-beach': function(){ return '<rect width="400" height="560" fill="#F7A868"/><circle cx="292" cy="170" r="62" fill="#FFE08A"/><path d="M0 300H400V440H0Z" fill="#1F8FA3"/>' + l('M20 340Q50 328 80 340T140 340M240 380Q270 368 300 380T360 380', '#BFEAF0', 5) + '<path d="M0 430Q200 400 400 430V560H0Z" fill="#F0D7A1"/>' + l('M52 440C60 340 54 270 76 200', '#7A4B22', 14) + [[-70, 20], [-56, -34], [6, -58], [64, -26], [66, 24]].map(function(a){ return '<path d="M76 200Q' + (76 + a[0] / 2) + ' ' + (180 + a[1] / 2 - 14) + ' ' + (76 + a[0]) + ' ' + (200 + a[1]) + 'Q' + (76 + a[0] / 2) + ' ' + (206 + a[1] / 2) + ' 76 200Z" fill="#1E6B3E"/>'; }).join(''); },
    'b-city': function(){ var g = '<rect width="400" height="560" fill="#2A1E48"/><circle cx="86" cy="96" r="34" fill="#F4EBD0"/>'; [[0, 230, 70], [64, 170, 62], [122, 260, 58], [176, 130, 70], [242, 220, 60], [298, 160, 56], [350, 240, 60]].forEach(function(b, i){ g += '<rect x="' + b[0] + '" y="' + b[1] + '" width="' + b[2] + '" height="' + (480 - b[1]) + '" fill="' + (i % 2 ? '#17122E' : '#1F183C') + '"/>'; for(var y = b[1] + 16; y < 450; y += 26) for(var x = b[0] + 10; x < b[0] + b[2] - 10; x += 18) if((x * 7 + y * 3 + i) % 5 > 1) g += '<rect x="' + x + '" y="' + y + '" width="8" height="12" fill="#FFD97A" opacity="' + ((x + y) % 3 ? '.85' : '.35') + '"/>'; }); return g + '<path d="M0 476H400V560H0Z" fill="#3A3F4A"/>' + l('M20 546H90M150 546H250M310 546H380', '#F4EBD0', 5); },
    'b-confetti': function(){ var g = '<rect width="400" height="560" fill="#7A1F2B"/><path d="M200 -40L-40 560H440Z" fill="#fff" opacity=".07"/><path d="M0 486H400V560H0Z" fill="#4E121B"/>', c = [Y, C, '#3DCB8C', '#1F6FB2', '#fff']; for(var i = 0; i < 64; i++){ var x = (i * 97) % 396, y = (i * 61 + (i % 7) * 23) % 480; g += '<rect x="' + x + '" y="' + y + '" width="8" height="15" rx="2" fill="' + c[i % 5] + '" transform="rotate(' + (i * 47) % 180 + ' ' + x + ' ' + y + ')"/>'; } return g; },
    'b-legend': function(){ return '<rect width="400" height="560" fill="#170B26"/><path d="M120 0L10 560H390L280 0Z" fill="' + Y + '" opacity=".16"/><path d="M160 0L90 560H310L240 0Z" fill="#FFF6DA" opacity=".16"/><ellipse cx="200" cy="530" rx="170" ry="30" fill="' + Y + '" opacity=".4"/>' + [[50, 120, 9], [350, 90, 11], [70, 300, 7], [342, 280, 8], [110, 60, 6], [298, 190, 6]].map(function(a){ return '<path d="M' + a[0] + ' ' + (a[1] - a[2] * 2) + 'Q' + a[0] + ' ' + a[1] + ' ' + (a[0] + a[2] * 2) + ' ' + a[1] + 'Q' + a[0] + ' ' + a[1] + ' ' + a[0] + ' ' + (a[1] + a[2] * 2) + 'Q' + a[0] + ' ' + a[1] + ' ' + (a[0] - a[2] * 2) + ' ' + a[1] + 'Q' + a[0] + ' ' + a[1] + ' ' + a[0] + ' ' + (a[1] - a[2] * 2) + 'Z" fill="#FFF6DA"/>'; }).join(''); }
  };
  function dots(c, y0, y1){ var g = ''; for(var y = y0 + 10; y < y1; y += 15) for(var x = 6 + (y % 2) * 8; x < 400; x += 17) g += '<circle cx="' + x + '" cy="' + y + '" r="4" fill="' + c + '" opacity="' + (0.25 + ((x * 3 + y) % 5) / 9) + '"/>'; return g; }
  function pick(o, k){ return (Object.prototype.hasOwnProperty.call(o, k || '') ? o[k || ''] : o[''])(); }
  function svg(w, width, label){ w = w || {}; var f = /^[a-z]{2,5}$/.test(w.face || '') ? w.face : 'lock';
    return '<svg class="bsbody" viewBox="0 0 400 560"' + (width ? ' width="' + width + '"' : '') + ' role="img" aria-label="' + (label || 'Scraps, dressed from the Locker') + '">' + pick(B, w.scene)
      + '<ellipse cx="200" cy="542" rx="120" ry="12" fill="#000" opacity=".35"/>'
      + p('M262 430C350 440 384 380 366 310C360 282 330 280 322 304C330 350 312 384 258 384Z', F) + l('M364 334L322 326M358 372L316 352M334 404L302 372', K, 15)
      + pick(L, w.legs) + pick(E, w.feet) + pick(T, w.top)
      + '<circle cx="104" cy="402" r="17" fill="' + K + '"' + S + '/>' + pick(H, w.hand) + '<circle cx="296" cy="402" r="17" fill="' + K + '"' + S + '/>'
      + '<image href="/s/scraps/' + f + '.svg" x="58" y="4" width="284" height="284"/></svg>'; }
  /* one piece by itself, for a Locker tile: he wears it, cropped to the part that changes */
  var CROP = {top: '74 250 252 200', legs: '110 408 180 120', feet: '96 466 208 88', hand: '240 236 160 220', scene: '0 0 400 560', face: '50 0 300 290'};
  function piece(slot, key){ var w = {face: 'lock'}; w[slot] = key; var s = svg(w, 0, '').replace(/role="img" aria-label="[^"]*"/, 'aria-hidden="true"'); return slot === 'scene' ? s : s.replace('viewBox="0 0 400 560"', 'viewBox="' + CROP[slot] + '"'); }
  window.bsScraps = {svg: svg, piece: piece, have: {top: Object.keys(T), legs: Object.keys(L), feet: Object.keys(E), hand: Object.keys(H), scene: Object.keys(B)}};
  document.dispatchEvent(new CustomEvent('bs-scraps'));
})();
