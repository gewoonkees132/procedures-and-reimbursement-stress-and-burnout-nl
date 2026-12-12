# Queue

Work waiting for a scheduled run, and items between the runs and the owner. Each section is ranked: money and rights first, then procedures, then the rest. An item reads `- **Q-xxx** · geld|rechten|procedure|rest · <text>`. Item IDs (Q-001 …) are never reused. A finished item is marked `done <date>` with what closed it and moved under *Done:*, never deleted.

## From the owner

The owner writes here: observations, owner facts (registrations, contracts per insurer per year, tariffs, online offer), and client questions with no name, policy number or health details. A run copies owner facts into `data/practice.jsonl` and marks the item done.

(none yet)

## Pending work

Site references name an entry in an audit file: *vergoeding* is `site/vergoeding-en-verwijzing.md`, *home* `site/home.md`, *overspanning* `site/overspanning-vs-burnout.md`, *burn-out* `site/wat-is-een-burn-out.md`. Items on werk, belasting, coaching, ggz-route and bezwaar were triggered by the site audit (trigger 4).

- **Q-030** · geld · aanvullende-verzekering: for every 2027 aanvullende package and label, find whether it pays for psychosomatic physiotherapy, its maximum number of treatments, whether it needs a referral and which register it demands of the therapist; fill the rows of `data/table.jsonl`. The site promises reimbursement "zonder verwijzing" and "meestal 6 tot 50 zittingen". Site: vergoeding Z-02, Z-35, Z-40, Z-41, Z-45, Z-47, Z-117; home Z-02, Z-05, Z-10. Links OV-12, OV-18, Q-005.
- **Q-005** · geld · C-0038 (aanvullende-verzekering) back to its migrated state: replace the NOT_FOUND with what the KNGF beroepsprofiel says in module 1 'Financiering' (S-014, S-018), and search again for a statement on the usual number of reimbursed sessions (the homepage says "meestal 6 tot 50", `site/home.md` Z-10).
- **Q-031** · geld · niet-gecontracteerd: which 2027 basisverzekeringen are restitutie and which combinatie; did the "zuivere restitutiepolis" disappear, and when; is ONVZ Vrije Keuze 2027 restitutie (C-0537) or combinatie (C-0434)? Site: vergoeding Z-51, Z-120. Links OV-20.
- **Q-032** · geld · niet-gecontracteerd: Menzis 2027 names a contract as the condition in its fysiotherapie article (C-0219, C-0222) and gives 75% without a contract (C-0220, C-0223). Read the article and its *Let op* block together, and record how they relate on all four claims (rule and exception, or `conflicts`). The view keeps it under *Onzeker* until then.
- **Q-033** · geld · niet-gecontracteerd: does the toestemming duty of art. 1.7 of the VGZ voorwaarden 2027 apply to physiotherapy from the aanvullende verzekering with a therapist without a contract (C-0439, C-0438)? Links OV-19.
- **Q-034** · geld · tarieven: do insurers publish their 2027 contracted tariffs for psychosomatic physiotherapy (prestatie 1750)? If not, record a NOT_FOUND. Without them the gap for care without a contract cannot be computed. Site: vergoeding Z-52.
- **Q-035** · geld · tarieven: is there a dated tier-1 figure (NZa, Vektis) for the average price of a physiotherapy session? Site: vergoeding Z-133.
- **Q-004** · geld · C-0043 (tarieven) back to its migrated state: the NZa informatiekaart vrije prijzen en contracten paramedische zorg (2021) is behind puc.overheid.nl (403) and has no alt_url. Look for an official mirror once; otherwise the question stays with OV-11.
- **Q-036** · geld · eigen-risico: a dated tier-1 source that a consultation with the POH-ggz counts as huisartsenzorg and so falls outside the eigen risico (today C-0318 is WEAK and C-0540 is NOT_FOUND in the Zvw, Bzv and Rzv). Site: vergoeding Z-22, Z-27, Z-96, Z-109.
- **Q-037** · geld · eigen-risico: does the eigen risico apply in 2027 to lab tests the huisarts orders (Bzv art. 2.17)? Site: vergoeding Z-30.
- **Q-038** · geld · verwijzing: does any 2027 policy tie full (100%) reimbursement of physiotherapy to a referral? Site: vergoeding Z-116.
- **Q-077** · geld · verwijzing: is the "Lijst chronische aandoeningen fysiotherapie en oefentherapie" in the 2027 voorwaarden of Salland and HollandZorg bijlage 1 of the Besluit zorgverzekering? Record the defining passage (begripsbepalingen). It decides when you come without a referral there (C-0135, C-0474); burn-out was not found in bijlage 1 (C-0308). Found by the reader benchmark of 2026-12-12. Links OV-22.
- **Q-039** · geld · quotes: four CONFIRMED claims state context that their quote does not hold: C-0243 and C-0253 the percentages (75%, 70%, 50%) from the column heads, C-0222 "collectief via gemeente", C-0226 the sentence on GarantVerzorgd. Extend each quote with the passage that holds it, or trim the statement, and send the claim to the checker. C-0306 (WEAK) states the sentence after its quote.
- **Q-040** · rechten · basisverzekering: a positive, dated statement (for example from the Zorginstituut) that the basisverzekering does not pay physiotherapy for burn-out. Today this rests on the full-text NOT_FOUND C-0308 (bijlage 1 read in full). Site: vergoeding Z-03, Z-11, Z-20, Z-24, Z-25, Z-31, Z-32, Z-107.
- **Q-041** · rechten · bezwaar: are all insurers bound by the advice of the Geschillencommissie in 2027? C-0418 is conditional (both parties agree beforehand); C-0419 and C-0423 are WEAK. Site: vergoeding Z-103.
- **Q-042** · rechten · bezwaar: can a consumer go to the civil court instead of SKGZ, or after it? C-0420 covers only the annulment of a binding advice. Site: vergoeding Z-104, Z-131.
- **Q-043** · rechten · bezwaar: is there a deadline to object with the insurer itself, separate from the SKGZ year (C-0414)? Site: vergoeding Z-100.
- **Q-044** · rechten · verwijzing: does a tier-1 or tier-3 source call the huisarts the "poortwachter" for stress complaints, and what does that mean for access to physiotherapy and ggz? A visitor may think the huisarts must come first, while no referral is needed for physiotherapy (C-0031). Site: home Z-07; overspanning Z-03, Z-09.
- **Q-001** · geld · C-0336 (belasting) REJECTED: add Wet OB 1968 art. 11 lid 1 g 1° a again with its condition "voor zover deze diensten tot het gebied van deskundigheid van dit beroep behoren en onderdeel vormen van bedoelde opleiding" (S-130 was read in full). It decides whether btw applies to care by a BIG-professional and so bears on coaching (`onderwerpen/coaching.md`).
- **Q-045** · geld · belasting: is coaching subject to 21% btw? Site: vergoeding Z-72, Z-88. The btw-exemption entries (vergoeding Z-19, Z-85, Z-86, Z-87, Z-128, Z-140) wait on Q-001.
- **Q-046** · geld · belasting: can an IB-ondernemer deduct coaching or treatment costs as business costs in 2027, and what paperwork is needed? C-0342 and C-0343 are WEAK, C-0344 is NOT_FOUND. Site: vergoeding Z-19, Z-66, Z-73, Z-89, Z-91, Z-92, Z-123, Z-126, Z-127.
- **Q-047** · geld · werk: when does an employer pay for physiotherapy or coaching during re-integration (spoor 1 and 2), and is a "preventie- of arbobudget" a real instrument? Publishable today: C-0150, C-0278, C-0280, C-0299, C-0300, C-0301; WEAK: C-0306, C-0153. No claim says how often employers pay (`niet-beweren.md` 15). Site: vergoeding Z-12, Z-15, Z-17, Z-33, Z-76, Z-77, Z-78, Z-80, Z-123, Z-125.
- **Q-002** · geld · C-0304 (werk) REJECTED: add the UWV prices of a deskundigenoordeel again as the page gives them: € 100 when the werknemer asks, € 400 when the werkgever asks, free in the cases named (S-133; undated page, so WEAK at most).
- **Q-003** · rechten · C-0288 (werk) REJECTED: add BW 7:658a lid 1 again with the period of the duty (while the werknemer has a right to wages under art. 7:629 and the WAO/WIA provisions) and the exception at its end (S-127).
- **Q-048** · rechten · werk: record from a dated source that the Wet verbetering poortwachter put the 104 weeks and the re-integration duties into BW 7:629 and 7:658a, or keep citing only the BW (C-0286, C-0289). Site: vergoeding Z-16, Z-74, Z-124.
- **Q-049** · rechten · werk: is the UWV deskundigenoordeel binding? C-0303 is WEAK; publishable are C-0285 ("ter harte nemen") and C-0290 (needed for a court claim). Site: vergoeding Z-82.
- **Q-050** · rechten · werk: week 6 appears with different conditions in C-0281 (UWV: Probleemanalyse uiterlijk in week 6) and C-0293 (Regeling procesgang: within six weeks when long absence is expected). Record the condition on both claims.
- **Q-051** · rechten · werk: does the huisarts have a formal role in sick leave next to the bedrijfsarts? Site: home Z-08; overspanning Z-08.
- **Q-052** · rechten · werk: can a werknemer consult the bedrijfsarts before calling in sick (Arbowet art. 14, open spreekuur)? Site: burn-out Z-04.
- **Q-053** · rechten · coaching: is "coach" a protected title, and does any tuchtrecht apply to coaches? Site: vergoeding Z-63, Z-64, Z-66, Z-67, Z-70.
- **Q-054** · rechten · ggz-route: when was treatment of aanpassingsstoornissen taken out of the basis-ggz (C-0328 is WEAK; the site says 2012), and does burn-out fall under it (OV-21)? Site: vergoeding Z-03, Z-20, Z-21, Z-108.
- **Q-055** · rechten · ggz-route: the ggz route in 2027: which diagnoses give access to ggz from the basisverzekering, whether the 2027 policies require a referral, and whether GBGGZ and SGGZ are still current terms. Site: vergoeding Z-28, Z-29, Z-55, Z-93, Z-94, Z-97, Z-98, Z-99.
- **Q-006** · procedure · C-0047 (therapeut-eisen) back to its migrated state: the Kwaliteitshuis page sits behind a JavaScript check (not bypassed). Try an official alt_url once; otherwise OV-13 goes to the owner.
- **Q-007** · procedure · C-0116 (online) back to its migrated state: add a narrower NOT_FOUND, that ONVZ 2027 says nothing about video sessions (the telephone session is C-0411). Links OV-07.
- **Q-056** · procedure · verwijzing: what the NHG-standaard Overspanning en burn-out (M110) says about referral (to a psychosomatic physiotherapist, psychologist or bedrijfsarts) and the role of the POH-ggz. Site: burn-out Z-05; overspanning Z-04, Z-10.
- **Q-057** · procedure · directe-toegang: how long the DTF screening lasts. The site says 10 to 15 minutes; the NZa says only "kort contact" (C-0169). Site: vergoeding Z-59.
- **Q-058** · procedure · verwijzing: does the huisarts refer to psychosomatic physiotherapy on request? Low: no referral is needed to come (C-0031). Site: vergoeding Z-54.
- **Q-059** · procedure · coaching: is an AGB code on a coach's invoice voluntary? Low. Site: vergoeding Z-71.
- **Q-060** · procedure · sources: these fetches failed on 2026-12-12 and have no official mirror (`alt_url`). When one appears, try it once; do not look for other routes. S-016 KNGF declareren SIO (JavaScript check; C-0033), S-020 NZa TB/REG-27605-01 (puc.overheid.nl 403; C-0037, SUPERSEDED), S-024 NZa informatiekaart 2021 (403; C-0043, Q-004), S-025 NZa wegwijzer digitale zorg 2026 (403; C-0045), S-027 Kwaliteitshuis IRF (JavaScript check; C-0047, Q-006), S-036 Zilveren Kruis Meepraten (now another page; C-0051), S-072 DSW 2025 (404; C-0103, C-0105, C-0107), S-075 ONVZ 2026 (redirect to a general page; C-0110, C-0402), S-076 ONVZ maximale vergoedingen 2026 (404; C-0111), S-110 Epe gemeentepolis (404; C-0159, Q-009).
- **Q-078** · procedure · table: a cell that is only partly known cannot show its gap. Salland's online cell gives the telephone session (C-0458) but not that video was not found (C-0139, OV-07). Consider a `gap` field in `data/table.jsonl`, rendered after the filled text as `onbekend (…)` and validated like `unknown`. Found by the reader benchmark of 2026-12-12; a process change for the monthly review.
- **Q-008** · rest · C-0117 (aanvullende-verzekering) back to its migrated state: add a narrower NOT_FOUND for labels with the same aanvullende verzekeringen as ONVZ; for the basisverzekering C-0432 and C-0433 answer it. Links OV-12.
- **Q-009** · rest · C-0159 (gemeentepolis) back to its migrated state: the Epe page (S-110, tier 4) now says "404: pagina niet gevonden". Grows only on a trigger (OV-16).
- **Q-061** · rest · C-0333 (therapeut-eisen) and C-0337 (belasting) record the same passage, Wet BIG art. 3 lid 1. Set one SUPERSEDED by the other, or note the twin on both.
- **Q-062** · rest · filing: C-0065 has part basis but topic aanvullende-verzekering; C-0085 is a Diëtetiek rule filed under verwijzing (its statement says so, but it is easy to misuse as a physiotherapy rule); C-0186 and C-0187 are filed under niet-gecontracteerd and fit tarieven as well; C-0056 has payer Zilveren Kruis for a ZieZo list; C-0464 and C-0479 have part "none" while the note on C-0464 says the polis refers to the list from basis and aanvullend.
- **Q-063** · rest · C-0413: the note says the SKGZ-reglement covers basis and aanvullende verzekering; the statement does not. Add it to the statement with its passage, or drop it from the note.
- **Q-064** · rest · aanvullende-verzekering: which providers are on DSW's exclusion list in 2027 is unknown.

Done:

- **Q-010** · C-0045 (online) back to its migrated state (puc.overheid.nl 403). done 2026-12-12: for 2027 the same rule is C-0176 (NZa BR/REG-27105).
- **Q-011** · C-0098 (eigen-risico) back to its migrated state (the page never names AV Den Haag). done 2026-12-12: Menzis 2027 aanvullend "Geen eigen risico" is C-0216, with the general rule C-0021.
- **Q-012** · C-0103 (eigen-risico, 2025) back to its migrated state (DSW 2025 page 404). done 2026-12-12: no action; for 2027 see C-0322.
- **Q-013** · C-0105 (niet-gecontracteerd, 2025) back to its migrated state (DSW 2025 page 404). done 2026-12-12: no action; for 2027 see C-0325 and C-0534.
- **Q-014** · C-0107 (aanvullende-verzekering, 2025) back to its migrated state (DSW 2025 page 404). done 2026-12-12: no action; for 2027 see C-0371.
- **Q-015** · C-0110 (aanvullende-verzekering, 2026) back to its migrated state (S-075 has nothing on it). done 2026-12-12: for 2027 see C-0406 and C-0407.
- **Q-016** · C-0111 (niet-gecontracteerd, 2026) back to its migrated state (ONVZ 2026 page 404). done 2026-12-12: for 2027 see C-0409.
- **Q-017** · C-0402 (therapeut-eisen) REJECTED (S-075 has no such passage). done 2026-12-12: the ONVZ 2027 register requirement is C-0407.
- **Q-018** · C-0051 (verwijzing) back to its migrated state (S-036 now serves another page). done 2026-12-12: OV-04 is answered by C-0228.
- **Q-019** · C-0106 back to its migrated state (page 7, not 6). done 2026-12-12: SUPERSEDED by C-0536 (checker PASS).
- **Q-020** · C-0122 back to its migrated state (page 3, not 4). done 2026-12-12: SUPERSEDED by C-0544 (checker PASS).
- **Q-021** · C-0239 REJECTED (page 10, not 9). done 2026-12-12: replaced by C-0541 (checker PASS).
- **Q-022** · C-0242 REJECTED (page 12, not 13). done 2026-12-12: replaced by C-0542 (checker PASS).
- **Q-023** · C-0262 REJECTED (page 19, not 20). done 2026-12-12: replaced by C-0543 (checker PASS).
- **Q-024** · C-0317 REJECTED (gloss beyond the text). done 2026-12-12: replaced by the narrower NOT_FOUND C-0540 (checker PASS).
- **Q-025** · C-0321 REJECTED (page 44, not 43). done 2026-12-12: replaced by C-0534 (checker PASS).
- **Q-026** · C-0366 REJECTED (page 6, not 5). done 2026-12-12: replaced by C-0535 (checker PASS).
- **Q-027** · C-0387 REJECTED (page 6, not 5). done 2026-12-12: replaced by C-0538 (checker PASS).
- **Q-028** · C-0388 REJECTED (pages 6 and 4, not 5 and 3). done 2026-12-12: replaced by C-0539 (checker PASS).
- **Q-029** · C-0425 REJECTED (page 45, not 46). done 2026-12-12: replaced by C-0537 (checker PASS).
- **Q-075** · site: vergoeding Z-37 and Z-84 are UNSUPPORTED but need no research. done 2026-12-12: Z-37 is rewritten from publishable claims (maximum, contract, register); Z-84 compares premiums, which are out of scope, so its proposal is to delete it.

## Proposals for the owner

- **Q-065** · geld · site: apply the proposed sentences in `site/*.md` to the site. Start with the CONTRADICTED and OUTDATED entries of `site/vergoeding-en-verwijzing.md` (22 and 15): they state money and rights wrongly for 2027, and the page title still says 2026. Then the UNSUPPORTED entries, whose proposals use only publishable claims or say "Schrappen". The knowledge base never edits the site; you decide.
- **Q-066** · rechten · site: the site contradicts itself on referral. The homepage says "aanvullende verzekering zonder verwijzing (DTF)"; the FAQ (P-011) says a referral is needed for reimbursement from the aanvullende verzekering. What the knowledge base knows: no referral is needed to come (C-0031); VGZ, ONVZ and Menzis name no referral in their 2027 physiotherapy article (C-0438, C-0412, C-0212); Zilveren Kruis asks for one only for more than one treatment on a day (C-0227). Choose one text.
- **Q-067** · geld · practice: confirm the BIG registration and number 09925473804 (P-002) and the entry in the IRF or KFIR deelregister Psychosomatisch Fysiotherapeut (P-003). The register entry is a condition for reimbursement at several insurers (C-0230, C-0441, C-0407, C-0498). The site writes "BIG-geregistreerd psychosomatisch fysiotherapeut", which mixes the BIG register (it lists a fysiotherapeut, C-0333) with the quality register. Site: vergoeding Z-10; home Z-01, Z-03; overspanning Z-01, Z-02; burn-out Z-01, Z-02; the footers. Links OV-17.
- **Q-068** · geld · practice: confirm the contracts with insurers for 2027, per insurer (P-005). Site: vergoeding Z-62. Links OV-17.
- **Q-069** · geld · practice: confirm the 2027 tariffs (P-006): intake and session, in the practice and online; the trajectory at a fixed tariff (vergoeding Z-18, Z-83); an intake of 45 to 60 minutes (Z-132); the written confirmation of costs beforehand (Z-61, Z-105, Z-134, Z-135); the 30-minute kennismaking "zonder verplichting" and whether it costs anything (home Z-06); the "vrijblijvend intakegesprek" and whether it is charged (overspanning Z-07). An intake is an NZa prestatie (C-0171) and its costs must be told beforehand (C-0174). Links OV-17.
- **Q-070** · geld · tarieven: if Q-004 finds no official copy of the NZa informatiekaart 2021, ask the Informatiepunt of the NZa whether the practice must put its tariffs on its website or whether informing the patient is enough (OV-11).
- **Q-071** · procedure · practice: confirm the online offer and its tariff (P-007). The homepage byline says "online in heel Nederland".
- **Q-072** · procedure · practice: confirm the AGB codes, zorgverlener 04245996 and praktijk 04900074 (P-013; vergoeding Z-71 and the footers). The footers also give KvK 98321757 and the address: no practice fact exists for them yet; add one if the footer should be covered.
- **Q-073** · rest · practice: confirm the name and title of the therapist (P-001) and "meer dan 11.520 behandelingen" (vergoeding Z-06; no fact exists for the count).
- **Q-074** · rest · practice: which professional profile does the practice follow? The site names a "KNGF-beroepsprofiel Psychosomatisch Fysiotherapeut (2024)"; the knowledge base knows only the NFP profile of June 2023 (C-0035). Site: home Z-04; overspanning Z-05.
- **Q-076** · rest · seed report: the report counts G1-10 and G5-21 but never states them, so C-0010 (WEAK, on S-004 per the source list) and C-0138 (NOT_FOUND) are placeholders with unknown content, and no checker could check them. If you have the original text of these two items, put it under *From the owner*; otherwise they stay placeholders and are never published.
