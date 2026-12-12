# Queue

Work waiting for a scheduled run, and items between the runs and the owner. Each section is ranked: money and rights first, then procedures, then the rest. Item IDs (Q-001 …) are never reused. A finished item is marked `done <date>` with what closed it, never deleted.

## From the owner

The owner writes here: observations, owner facts (registrations, contracts per insurer per year, tariffs, online offer), and client questions with no name, policy number or health details. A run copies owner facts into `data/practice.jsonl` and marks the item done.

(none yet)

## Pending work

- **Q-001** · geld · C-0336 (belasting) REJECTED: add Wet OB 1968 art. 11 lid 1 g 1° a again with its condition "voor zover deze diensten tot het gebied van deskundigheid van dit beroep behoren en onderdeel vormen van bedoelde opleiding" (S-130 was read in full). It decides whether btw applies to care by a BIG-professional and so bears on coaching (`onderwerpen/coaching.md`).
- **Q-002** · geld · C-0304 (werk) REJECTED: add the UWV prices of a deskundigenoordeel again as the page gives them: € 100 when the werknemer asks, € 400 when the werkgever asks, free in the cases named (S-133; undated page, so WEAK at most).
- **Q-003** · rechten · C-0288 (werk) REJECTED: add BW 7:658a lid 1 again with the period of the duty (while the werknemer has a right to wages under art. 7:629 and the WAO/WIA provisions) and the exception at its end (S-127).
- **Q-004** · geld · C-0043 (tarieven) back to its migrated state: the NZa informatiekaart vrije prijzen en contracten paramedische zorg (2021) is behind puc.overheid.nl (403) and has no alt_url. Look for an official mirror once; otherwise the question stays with OV-11.
- **Q-005** · geld · C-0038 (aanvullende-verzekering) back to its migrated state: replace the NOT_FOUND with what the KNGF beroepsprofiel says in module 1 'Financiering' (S-014, S-018), and search again for a statement on the usual number of reimbursed sessions (the homepage says "meestal 6 tot 50", `site/home.md` Z-10).
- **Q-006** · procedure · C-0047 (therapeut-eisen) back to its migrated state: the Kwaliteitshuis page sits behind a JavaScript check (not bypassed). Try an official alt_url once; otherwise OV-13 goes to the owner.
- **Q-007** · procedure · C-0116 (online) back to its migrated state: add a narrower NOT_FOUND, that ONVZ 2027 says nothing about video sessions (the telephone session is C-0411). Links OV-07.
- **Q-008** · rest · C-0117 (aanvullende-verzekering) back to its migrated state: add a narrower NOT_FOUND for labels with the same aanvullende verzekeringen as ONVZ; for the basisverzekering C-0432 and C-0433 answer it. Links OV-12.
- **Q-009** · rest · C-0159 (gemeentepolis) back to its migrated state: the Epe page (S-110, tier 4) now says "404: pagina niet gevonden". Grows only on a trigger (OV-16).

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

## Proposals for the owner

(filled by the build)
