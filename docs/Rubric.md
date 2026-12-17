# BioMEMS final project review

The course rubric gives the point weights below. These are possible points. They do not predict a grade.

| Criterion | Points | Paper | Presentation |
|---|---:|---|---|
| Biomedical significance and technical gap | 10 | Pages 1–2, Table 1 | Slides 2–4 |
| Device design and working principle | 20 | Pages 2–4 and 7–8 | Slides 5–12 and 15 |
| Quantitative modeling and design optimization | 30 | Pages 4–6 and Supplement A, pages 7–11 | Slides 8–9, 13–23 and 31–33 |
| Microfabrication and integration | 15 | Pages 2–3 and 6 | Slides 10–12, 15, 24 and 31 |
| Innovation, impact, limitations and mitigation | 15 | Pages 2, 5–6 and 9–11 | Slides 3–5, 18–22, 24 and 26 |
| Presentation and discussion | 10 | Figures 1–4 and Tables 1–6 | Slides 1–27 cover the talk. Slides 28–29 list references. Slides 30–33 support discussion. |

The [proposal](BioMEMS_Levodopa_Proposal.pdf) and [presentation](BioMEMS%20-%20Patch%20Models%20and%20Results.pptx) use the same four model names. Table 2 on page 2 introduces them. Table 6 on page 6 compares the baseline and candidate with the five design targets.

The main proposal ends on page 6. Supplement A on pages 7–11 covers model assumptions, analytical checks, numerical accuracy, sensitivity and design comparisons. Supplement B on page 12 lists proposed speaking roles and discloses AI use. References follow on page 13.

## Before submission

Each author still needs to supply a short, accurate contribution statement for Supplement B. All three should review and approve the document and check the reported model assumptions. Update the PDF after editing the Word file.

## Questions to rehearse

**Why propose a planar electrode if it gives weaker current?** A planar electrode would allow separate manufacturing and testing of the gel and electronics. Compare fabrication yield, cost per usable assembly and post-insertion drift against the loss of signal. The present calculations quantify the signal and delay penalties only.

**Does the 2:1 formulation win?** The model identifies required properties. Only same-batch measurements can tie those properties to composition and cure. The planned comparisons include pure MeHA, 4:1, 2:1 and 3:2.

**How much time elapses between a dose and the reading?** The modeled clock starts at the dermal boundary. The device adds its own lag. Blood-to-tissue transfer varies, and the published plasma-to-sensor delay already includes a sensor contribution.

**What could reject the candidate?** The rate assumptions leave about 12 seconds of recovery margin. A 60-second enzyme washout constant or higher insertion load can put the candidate outside the chosen window. An electrode blank standard deviation above 17 pA would also compromise the 0.2 µM test.

**Why does the shorter needle help?** At the same assumed 350 µm wetted length it leaves less unwetted shaft between tissue and backing. It also changes exposed area. Depth and actual contact must therefore be measured before attributing the difference to path length alone.
