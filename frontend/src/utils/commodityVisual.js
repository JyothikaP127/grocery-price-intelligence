// Maps a real commodity name (as returned by the backend) to a small
// decorative emoji. Purely visual and purely additive — never replaces,
// hides, or shortens the actual name text, and never invents a commodity
// that doesn't exist; this only decorates whatever name the API already
// returned. Matching is by normalized substring so real catalog variants
// like "Bengal Gram(Gram)(Whole)" or "Green Chilli" still match, not just
// exact names — but anything genuinely unrecognized gets one neutral,
// consistent fallback rather than a forced, possibly-wrong guess.
//
// [keyword, emoji] — matched by substring against the lowercased,
// parenthetical-stripped name. When multiple keywords match, the longest
// (most specific) one wins, so "sweet potato" beats "potato".
const EMOJI_KEYWORDS = [
  ["sweet potato", "🍠"],
  ["potato", "🥔"],
  ["onion", "🧅"],
  ["tomato", "🍅"],
  ["maize", "🌽"],
  ["corn", "🌽"],
  ["capsicum", "🫑"],
  ["chilly", "🌶️"],
  ["chilli", "🌶️"],
  ["chili", "🌶️"],
  ["banana", "🍌"],
  ["coconut", "🥥"],
  ["paddy", "🌾"],
  ["rice", "🍚"],
  ["wheat", "🌾"],
  ["jowar", "🌾"],
  ["ragi", "🌾"],
  ["bajra", "🌾"],
  ["sajje", "🌾"],
  ["cashewnut", "🥜"],
  ["groundnut", "🥜"],
  ["ground nut", "🥜"],
  ["peanut", "🥜"],
  ["garlic", "🧄"],
  ["ginger", "🫚"],
  ["carrot", "🥕"],
  ["cabbage", "🥬"],
  ["cauliflower", "🥦"],
  ["broccoli", "🥦"],
  ["brinjal", "🍆"],
  ["eggplant", "🍆"],
  ["mango", "🥭"],
  ["grape", "🍇"],
  ["mousambi", "🍊"],
  ["orange", "🍊"],
  ["lime", "🍋"],
  ["lemon", "🍋"],
  ["watermelon", "🍉"],
  ["water melon", "🍉"],
  ["apple", "🍎"],
  ["coriander", "🌿"],
  ["corriander", "🌿"], // matches this real catalog's actual spelling too
  ["pineapple", "🍍"],
  ["cucumbar", "🥒"],
  ["cucumber", "🥒"],
  ["avare", "🫘"],
  ["cowpea", "🫘"],
  ["gram", "🫘"],
  ["dal", "🫘"],
  ["beans", "🫘"],
  ["bean", "🫘"], // catches "soyabean" etc. — must stay after "beans" (shorter keyword, tie-break otherwise irrelevant here)
  ["pea", "🫛"],
  ["sunflower", "🌻"],
  ["musk melon", "🍈"],
  ["marigold", "🌼"],
  ["flower", "🌸"],
];

// Shown for any commodity that doesn't match a keyword above — a neutral,
// generically "agricultural" glyph, not a guess at the specific commodity.
const FALLBACK_EMOJI = "🌱";

function normalize(name) {
  // Strips punctuation (parens, slashes, commas, ...) to spaces but keeps
  // the words themselves — real catalog entries often put the useful
  // identifying word INSIDE parens (e.g. "Karbuja(Musk Melon)",
  // "Chikoos(Sapota)"), so discarding parenthetical content outright (an
  // earlier version of this function did that) would throw away exactly
  // the word needed to match a keyword, not just redundant qualifiers.
  return String(name ?? "")
    .toLowerCase()
    .replace(/[^a-z\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

export function getCommodityEmoji(name) {
  const normalized = normalize(name);
  if (!normalized) return FALLBACK_EMOJI;

  let best = null;
  for (const [keyword, emoji] of EMOJI_KEYWORDS) {
    if (normalized.includes(keyword) && (!best || keyword.length > best.keyword.length)) {
      best = { keyword, emoji };
    }
  }
  return best ? best.emoji : FALLBACK_EMOJI;
}
