# Kitchen notes

Sanctioned non-authority notebook for cross-recipe kitchen lessons, cost modeling, and pantry-fit notes (see `AGENTS.md`). Nothing routes here as authority.

---

## 2026-12-07 — Lamb Cost Theorizing: Costco Fountain Valley Same-Day vs. Pantry Bring-Up

Evaluated four Costco Same-Day (Fountain Valley, CA) lamb listings against in-warehouse benchmarks, nearby Orange County raw shank pricing, edible-meat yield, and delta-pantry bring-up cost against `data/pantry.json`.

### 1. Costco Fountain Valley Same-Day Snapshot vs. Warehouse Baseline

| Item | Same-Day Quote | Est. Pkg | Warehouse Baseline | Same-Day Spread | Yield / Form |
| --- | --- | --- | --- | --- | --- |
| A La Carte Pomegranate Fig Lamb Shanks, 2-count (`#15153`, Burnett Fine Foods) | $9.67 / lb | ~3.02 lb ($29.20) | $8.78–$8.99 / lb reg. (occasional $6.99 / lb markdown) | +7.6% to +10.0% | Fully cooked sous-vide/braised bone-in shanks in sauce; package weight includes 2 large shank bones and sauce. |
| Kirkland Signature Boneless Lamb Leg Roast, Australian (`#29755`) | $8.24 / lb | ~6.0 lb ($49.44) | $7.49 / lb | +10.0% | Raw boneless; zero bone waste. ~74% roast retention (~$11.14 / cooked edible lb) or ~60% braise retention (~$13.73 / braised edible lb). |
| Kirkland Signature Lamb Loin Chops, Australian (`#18030`) | $9.89 / lb | ~3.0 lb ($29.67) | $8.99 / lb | +10.0% | Raw bone-in mini T-bones (~75–78% raw edible meat before cook shrink -> ~$16–$17 / cooked edible lb). |
| Kirkland Signature Frenched Lamb Rack, Australian (`#18010`) | $19.79 / lb | ~1.79 lb ($35.42) | $15.79–$18.09 / lb (avg $17.91) | ~9.4% to +10.5% | Raw bone-in 8-rib presentation cut (~70–75% raw yield -> ~$35–$38 / cooked edible lb). |

Costco Same-Day applies a consistent ~10% sticker-price markup over warehouse pricing. With a ~6–7% card/gift-card/promo discount and $0 service fee, the **net effective spread is roughly ~3–4%** over walking into the warehouse (before tip): e.g., boneless leg roast drops from $8.24 to ~$7.66–$7.75/lb effective vs. $7.49 warehouse, and loin chops drop from $9.89 to ~$9.20–$9.30/lb effective vs. $8.99 warehouse. Paying ~3–4% to skip a warehouse trip is a rational convenience trade.

### 2. Is $9.67 / lb ($29.20) Reasonable for the Pomegranate Fig Lamb Shanks?

**Yes, as a heat-and-eat single-night buy — with two caveats on bone/sauce weight and warehouse pricing:**

- **Against local raw lamb shanks (once braise shrinkage is counted):**
  - Nearby OC raw bone-in shanks run ~$6.49–$6.99/lb in-store at Super King (Costa Mesa / Anaheim; ~$8.79/lb via Instacart), ~$7.99/lb in-store at Wholesome Choice (Irvine; ~$9.99/lb via Instacart), or $5.49–$5.99/lb at Costco Business Center (Westminster, 13225 Beach Blvd), which requires a ~25 lb case (~$140–$162 upfront).
  - USDA cooking-yield tables put bone-in braised lamb shank/shoulder retention at ~60% (40% cooking loss). Raw shanks at $7.00–$8.00/lb therefore land around **$11.67–$13.33 per braised-weight lb** *before* braising liquids, aromatics, or 2.5–3 hours of stove/oven time.
- **Edible-meat caveat:** Raw lamb shanks carry ~40–50% bone and trim, and the 3.02 lb A La Carte pouch also includes the pomegranate-fig glaze (water, pomegranate concentrate, grape juice, golden syrup, potato thickener). Expect roughly **1.2–1.5 lb of pure edible meat** plus sauce and two large bones — roughly **$19–$24 per lb of pure edible lamb** (~$14.60 per hearty dinner plate before sides).
- **Warehouse vs. Same-Day caveat:** Regular warehouse pricing is ~$8.79/lb (~$26.55/pkg), with periodic markdowns to $6.99/lb (~$21.11/pkg). Same-Day at $9.67/lb is just the standard ~10% delivery markup, not an outsized premium.

### 3. Cooking-Style & Pantry Reality Check

`data/pantry.json` currently reflects the cremini pasta baseline (`cremini_mushrooms`, `dried_morels`, `beef_tallow`, `animal_fat`, `garlic`, `black_pepper`, `kosher_salt`, `walnuts`, `pecorino_romano`, pasta, eggs, `cured_pork`, with `tomatoes` and `dry_white_wine` marked `explicitly_absent`). Key shelf & style facts:

- **`dry_white_wine` is not carried around:** Removed from `assumed_staple` to `explicitly_absent` in `data/pantry.json` (kept optional only in `cremini-yolk-glaze-pasta.md` if a bottle happens to be open).
- **Limes and lemons are largely interchangeable:** Limes are usually on hand (lemons when available); `lemon` in `data/pantry.json` now covers `Fresh citrus (limes or lemons)` as interchangeable finishing acids.
- **Active cooking over passive braising:** This kitchen prefers active stove work (hard searing, rendering, temperature control, quick pan glazes) over "time + prep = flavor eventually" braising.

| Path | Meat Outlay | Extra Ingredients / Friction | Active / Total Time | Fit & Rationale |
| --- | --- | --- | --- | --- |
| **A. Loin chops ("lamb steaks")** | $29.67 / ~3.0 lb (~6–8 chops; ~$9.20–$9.30/lb net w/ discount) | **~$0–$5** — tallow/butter sear, garlic, pepper, **lime/lemon**, plus an optional fruity/sweet-savory pan glaze pickup if desired | ~15 min | **Best active-cook fit.** Mini T-bones reward hard sear, fat-cap rendering, and medium-rare pull; extra chops freeze flat in 2-chop packs. |
| **B. Boneless lamb leg roast (seam-cut steaks)** | $49.44 / ~6.0 lb (~$7.66–$7.75/lb net w/ discount; ~$16/2 lb pack) | **~$0–$5** — same quick skillet sear + **lime/fruity pan glaze** | ~15–20 min per pack | **Best dollar-per-edible-lb steak option.** Separate along natural muscle seams (`top round`, `bottom round`, `sirloin tip/knuckle`, `eye of round`) so steaks slice against each grain. |
| **C. Scratch pomegranate-fig braised shanks** | ~$21–$32 local (3–4 lb) or ~$140–$162 (25 lb case) | **High (~$20–$35+)** — pomegranate molasses/juice, dried figs, wine, stock, aromatics, herbs | 2.5–3.5 hr | **Poor style & shelf fit.** Long passive braise plus leftover specialty jars. |
| **D. Frenched lamb rack** | $35.42 / ~1.79 lb | **~$0–$5** | ~25 min | **Lowest meat yield per dollar (~$35–$38/cooked edible lb).** Fun active crust/roast project, though loin chops hit similar eating at half the price/lb. |

### Takeaway & Cut Mechanics

1. **Skip the `#15153` pouch since pomegranate-fig isn't what you want:** Even though $29.20 ($9.67/lb) is fairly priced for a prepared entree, convenience pricing only pays off when the flavor matches what you actually crave.
2. **Active stove energy belongs on loin chops or seam-cut leg steaks:** Because slow braising reads as "time + prep = flavor eventually" rather than a fun skill flex, high-heat **loin chops** or **seam-cut boneless leg steaks** match both your time and your cooking style.
3. **Boneless leg steaks vs. braised shanks (don't swap them):** Seam-separated boneless leg steaks seared to ~125–130°F are tender and economical, whereas long-braising lean leg muscle turns dry/stringy. True braised shanks rely on heavy sinew/collagen below the knee hydrolyzing into lip-coating **gelatin** over 2.5–3 hours.
4. **Flavor direction — lime + fruity flavors without literal pomegranate:** Both on seared lamb steaks/chops (quick skillet reduction of sear fond + lime + a spoon of honey, fruit jam/preserves, or dried fruit + garlic/pepper) and if you ever put together a minimum-item shank braise ("lime plus some other pieces"), leaning toward **lime + fruit-forward savory tones** fits this kitchen far better than wine-and-herb braising or buying literal pomegranate molasses.

### 4. Meat-Stew Stocking & Produce Discipline (Costco Same-Day)

Because this kitchen enjoys **winging meat stews and lamb stews**, the goal is shelf-stable/freezer flavor anchors rather than buying giant perishable bags:

- **No carrots overall:** `carrots` is marked `explicitly_absent` in `data/pantry.json` — skip carrots in stew builds and Costco runs.
- **Avoid bulk bags of fresh vegetables:** Buying large amounts of fresh vegetables (multi-pound onions, potatoes, carrots, peeled garlic, greens) leads to forgetting them in the fridge/pantry and cooking them well past their peak — still edible, just noticeably worse than they could have been. Buy fresh produce only in single-project or quick-turn sizes (like 24 oz cremini or limes that actually get used daily), and lean on shelf-stable or freezer anchors for spontaneous stews:
  - **Better Than Bouillon (21 oz Beef / Chicken Base)** over cases of boxed stock for zero-waste improvised stew richness.
  - **Dried mushrooms** (`dried_morels`, Costco 12 oz Dried Gourmet Mushroom Mix) for instant stew umami without crisper spoilage.
  - **`low_sodium_soy_sauce` (`assumed_staple`)** for savory depth in beef, lamb, and pork stews.
  - **Dried fruit (pitted dates, dried figs)** + **smoked paprika** for fruitier + lime-finished stew balance that keeps on the shelf.
  - **Freezer-portioned stew cuts:** Costco Boneless Lamb Leg Roast (`#29755`, $8.24/lb sticker), USDA Choice Boneless Beef Chuck Pot Roast (~$8.61/lb — cheaper and better browning slabs than pre-cut beef stew meat at ~$10.20/lb), and Boneless Pork Shoulder Country-Style Ribs (~$4.01/lb).
- **Perishable nudge & the "need a meat to start" trap:** Whenever fresh vegetables get logged into `data/pantry.json` (e.g., from a Costco receipt), treat them as an immediate prompt to cook them while still crisp rather than holding them in reserve for a meat-centered meal. Telling yourself you need meat to start building flavor is a false premise — high-heat roasted broccoli (especially with a bit of `parmigiano_reggiano`/`pecorino_romano` and citrus/garlic) and meatless Cook #1 of dry-started seared cremini both prove that Maillard browning on vegetables + fat + salt + aged cheese already builds full savory satisfaction on its own.
- **Fruit exception (devoured fast):** Bulk fresh fruit like bananas (`#30669`) and Bartlett pears (`#5063`) gets eaten quickly here and does not become crisper waste, so fruit does not need `use-soon` nudging the way fresh vegetables do.

### 5. Purchase Regrets & Costco Same-Day Paste Quirk

- **Costco wings regret (`#25107`, 2026-12-07):** Ordered `Kirkland Signature Chicken Wings with Garlic Pepper Seasoning` (`Item #25107`, `$4.39/lb`, `3.29 lb = $14.44`, Instacart est. `5.11 lb`) thinking they were the raw wings. `#25107` is the **fully cooked deli tray** (sugar/garlic-pepper coated, ~3 lb tray) — soft/steamed skin and much worse value than raw unseasoned chicken wings. Double-check **raw unseasoned** vs. **deli/cooked** before ordering wings on Same-Day.
- **Costco Same-Day copy-paste quirk (`Found (N)`):** Selecting and copying the price summary on Costco Same-Day / Instacart omits product titles, whereas copying the itemized order block (with `Item <id>` lines) captures both names and quantities cleanly. Always paste the itemized order block or pair names with prices.

### Non-claims

- Warehouse and local OC prices reflect published web checks (WarehouseRunner, CostcoDrops, Instacart, Super King, Wholesome Choice, Burnett Fine Foods) as of Dec 2026 rather than same-day live register receipts at Costco Fountain Valley (`#411`).
- Edible-meat yield and cut-behavior claims rely on USDA Table of Cooking Yields, AHDB seam-butchery guides, Serious Eats / Crowd Cow braise science, and published butcher benchmarks rather than a weighed teardown of Costco Item `#15153` or `#29755`.
