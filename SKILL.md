---
name: vergoeding-kennisbank
description: Answer questions about how care for stress and burn-out complaints is paid for in the Netherlands (verwijzing, basisverzekering, aanvullende verzekering, eigen risico, niet-gecontracteerde zorg, tarieven, online zorg, werkgever, belasting, bezwaar), and write pages for burnout-help.nl, from this knowledge base only. Use for any question about vergoeding or verwijzing.
---

# How to use the vergoeding knowledge base

This repository holds checked facts about how care for stress and burn-out complaints is paid for in the Netherlands, and the procedures around it. Each fact is a claim with an ID (C-0001 …), a period, a payer and policy, a source, and a verbatim quote from that source. Use it for answering questions and for writing pages of burnout-help.nl.

## How to answer

1. **Name the period.** Say which year or version the answer holds for ("in 2027", "sinds 1 januari 2026"). "Dit jaar" means the current calendar year.
2. **Cite claim IDs** for every fact, e.g. (C-0049).
3. **State only publishable claims as fact.** Publishable: CONFIRMED, read in the full text (or from the owner), valid for the year asked, and not past its recheck date. `export/publiceerbaar-<year>.json` lists exactly these claims, and the views state them outside their *Onzeker of tegenstrijdig* sections. Everything else is not a fact: if there is no publishable answer, say "onbekend" and name the open question (OV-xx, in `views/open-vragen.md`) or the NOT_FOUND claim that records the gap.
4. **Never fill a gap from memory**, from general knowledge or from the practice's own site. The site is what this knowledge base checks, never a source for it. Nor join claims into a conclusion none of them states ("dus …"): if the answer needs that step, say "onbekend" for that part.
5. **Send individual cases to their polis and verzekeraar.** Give the general rule with its period and IDs, and tell the person to check their own polisvoorwaarden or ask their verzekeraar. Do not advise on one person's case.

Write for visitors in Dutch, B1, jij-vorm. Keep a claim's conditions when you rephrase it: no broader, no surer, no newer than the claim. Before publishing a sentence about money, rights or procedures, check `views/niet-beweren.md`.

## Where to look

| Question | View |
|---|---|
| Mag ik zonder verwijzing naar de fysiotherapeut? Wat is de screening? | `views/onderwerpen/directe-toegang.md` |
| Heb ik een verwijzing nodig (aanvullend, basis, per verzekeraar)? | `views/onderwerpen/verwijzing.md`, then `views/verzekeraars-<year>.md` |
| Betaalt de basisverzekering? Chronische lijst (bijlage 1), eerste 20 behandelingen | `views/onderwerpen/basisverzekering.md` |
| Wat vergoedt mijn aanvullende verzekering, hoeveel behandelingen, telt psychosomatische fysiotherapie mee? | `views/verzekeraars-<year>.md`, `views/onderwerpen/aanvullende-verzekering.md` |
| Eigen risico: hoe hoog, wanneer betaal ik het? | `views/onderwerpen/eigen-risico.md` |
| Praktijk zonder contract: wat krijg ik terug? | `views/onderwerpen/niet-gecontracteerd.md`, column *vergoeding niet-gecontracteerd* of the insurer table |
| Eisen aan de therapeut: BIG, registers, AGB | `views/onderwerpen/therapeut-eisen.md` |
| Tarieven, prestaties, wat de praktijk vooraf moet zeggen | `views/onderwerpen/tarieven.md` |
| Online behandeling, beeldbellen | `views/onderwerpen/online.md` |
| Werkgever, bedrijfsarts, re-integratie | `views/onderwerpen/werk.md` |
| Arbeidsongeschiktheidsverzekering (AOV) | `views/onderwerpen/aov.md` |
| Gemeentepolis | `views/onderwerpen/gemeentepolis.md` |
| Belasting: zorgkostenaftrek, btw, zakelijke aftrek | `views/onderwerpen/belasting.md` |
| GGZ-route bij burn-out | `views/onderwerpen/ggz-route.md` |
| Coaching versus BIG-zorg | `views/onderwerpen/coaching.md` |
| Klacht, bezwaar, geschil (SKGZ) | `views/onderwerpen/bezwaar.md` |
| Overstappen van verzekeraar | `views/onderwerpen/overstappen.md` |
| Wanneer verandert wat (Prinsjesdag, polisvoorwaarden, overstapdeadline, NZa, wetsversies, belastingjaar) | `views/kalender.md` |
| Wat de site niet mag beweren | `views/niet-beweren.md` |
| Wat nog onbekend is, en wie het kan beslechten | `views/open-vragen.md` |
| Wat er op een pagina van de site klopt, en de voorgestelde vervangende zinnen | `site/*.md` |
| Gegevens van de praktijk zelf (registraties, contracten, tarieven) | `data/practice.jsonl`: only OWNER_CONFIRMED facts count |

A topic view may be short or missing when the knowledge base has no facts on it yet: then the answer is "onbekend", with the open question if there is one.

## Reading a view

Topic views are organised per period. Each period has *Feiten* (publishable facts, each bullet ending in claim IDs), *Wat dit betekent voor de bezoeker* (the facts in plain language) and *Onzeker of tegenstrijdig* (claims that are WEAK, conflicting, unchecked or expired, and open questions: never state these as fact). `views/verzekeraars-<year>.md` holds the insurer table; when it is long, its rows continue in `views/verzekeraars-<year>-2.md` and so on, numbered in column *Nr*. A cell that says `onbekend` is unknown, whatever you may remember.

## Looking things up

```bash
python3 tools/kb.py find <woorden>     # search statements and quotes
python3 tools/kb.py show C-0049        # one claim, source or practice fact in full
```

Data: `data/claims/<payer>.jsonl` (claims), `data/sources.jsonl` (sources), `data/practice.jsonl` (owner facts), `data/table.jsonl` (the insurer table). Never edit them to make an answer fit: changes go through `LOOP.md`.

## Topics

directe-toegang, verwijzing, basisverzekering, aanvullende-verzekering, eigen-risico, niet-gecontracteerd, therapeut-eisen, tarieven, online, werk, aov, gemeentepolis, belasting, ggz-route, coaching, bezwaar, overstappen, kalender.

## Privacy

Client data stays out of the repository. A client's question becomes a generic question, with no name, policy number or health details, under *From the owner* in `QUEUE.md`.
