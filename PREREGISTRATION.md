# Preregistration: Living on the limit: weight classes and the distribution of body weight in powerlifting

Version 1.0. This plan was written before the locked data were opened. The date that counts is the date of the public release that contains this file, as recorded by Zenodo. Later changes appear as new versions, with the reason stated, and never replace this one.

## Metadata

### Description

Weight classes give athletes a reason to weigh in just under a limit. We measure how strongly this bends the body weights of competitive powerlifters. Two class systems with different limits coexist, so the same body weight is a limit for some lifters and an ordinary weight for others. The hypotheses come from a random 30% of lifters. The other 70% have not been analysed and are used for the test.

### Contributors

Juhani Merilehto; Samuli Oja

### License

CC-BY 4.0

### Subject

Kinesiology; Sports Sciences; Applied Statistics

### Tags

powerlifting; weight classes; weight cutting; bunching; tabular foundation model; open data

## Study information

### Research questions

1.  Do weigh-ins drop just above a class limit only for lifters who compete under that limit?

2.  What share of the lifters expected just above a limit is missing from there?

3.  Can a tabular foundation model (TabICLv2) replace the standard curve in this estimate?

### Hypotheses

- H1 (directional, primary): weigh-ins within 1% above a limit, relative to those within 1% below it, are less than half as common among lifters under that limit as among lifters of the other system at the same body weight.

- H2 (directional, secondary): at least one third of the lifters expected within 3% above the limits are missing, in each of four groups: IPF men, IPF women, traditional men and traditional women.

- H3 (method): averaged over the four groups, TabICLv2 gives a lower missing share than the polynomial.

## Data description

### Datasets used

OpenPowerlifting, export of 19 December 2026 (revision ff7206c5; 4,100,791 entries). We use full meets in raw equipment from 2012 to 2019 with a positive total, a recorded body weight and a recorded weight class.

### Data availability

Publicly available

### Data access

No restrictions. The maintainers place the data in the public domain. The download link always gives the newest export, so the file used is identified by checksum: SHA-256 of the CSV 6e85342577b39ab55f0bf732592428185a59d7d67d00b6f481795c2232d42259.

### Data identifiers

<https://www.openpowerlifting.org>

### Access date

December 2026 (export dated 19 December 2026)

### Data collection procedures

Volunteers collect published meet results from federations worldwide. Body weights are official weigh-ins. Coverage varies by country, federation and year. The sample is competitive lifters, not the public.

### Data collection procedures documentation

<https://gitlab.com/openpowerlifting/opl-data>

### Codebook

<https://openpowerlifting.gitlab.io/opl-csv/bulk-csv-docs.html>. Fields used: Name, Sex, Event, Equipment, BodyweightKg, WeightClassKg, TotalKg, Date, Federation, ParentFederation.

## Variables

### Manipulated variables

Not applicable. This is an observational study.

### Measured variables

- **Body weight** at the official weigh-in.

- **Class system:** IPF and its affiliates, or other federations with the traditional classes.

- **Limits, IPF:** men 66, 74, 83, 93, 105 and 120 kg; women 52, 57, 63, 72 and 84 kg.

- **Limits, traditional:** men 67.5, 75, 82.5, 90, 100, 110 and 125 kg; women 52, 56, 60, 67.5, 75 and 82.5 kg.

- **Jump:** weigh-ins within 1% above a limit per 100 within 1% below it. A weigh-in at the limit counts as below. Limits less than 2% from a limit of the other system are left out, which leaves 14.

- **Missing share:** one minus observed over expected weigh-ins within 3% above the limits, all limits of a group pooled.

### Missing data

Results without a body weight or a class label are left out. So are results labelled with classes outside the two systems.

### Unit of analysis

One weigh-in per lifter and class system, picked by a fixed hash. A fixed hash of the name assigns 30% of lifters to exploration. That sample held 50,946 weigh-ins, so the locked 70% should hold about 119,000.

### Statistical outliers

None are removed. Only body weights within 12% of the lowest and highest limit enter the curves.

### Sampling weights

None exist and none are used.

## Knowledge of data

### Prior publication or dissemination

None published by us. Exploratory technical reports on this and other questions in the same archive are drafted.

### Prior knowledge

Both authors know all results from the exploration sample. There, 12 weigh-ins fell within 1% above a limit per 100 within 1% below it, against 115 among lifters of the other system. The missing share was 45% to 53%.

For the whole archive, only counts are known: about 1.03 million raw results with a body weight and a class limit, results per federation, and how often each class label occurs. Our other studies used overlapping lifters for other questions, with body weight as a covariate. The distribution of body weight around the limits has not been looked at in the locked lifters. The analysis script refuses to open them without the link of this registration.

Two parts of the design changed after exploratory results were seen. A placebo test halfway between limits proved uninformative and was replaced by the comparison between systems. The check with other zones was added on 26 December 2026.

## Analyses

### Statistical models

**H1.** The jump is calculated over the 14 limits together, for lifters under the limit and for lifters of the other system. The test statistic is the ratio of the two. Its interval comes from 1,000 weighted resamples of lifters on the log scale.

**H2.** Classic bunching estimator. Log body weight is counted in bins of about 0.5%. A seventh-degree polynomial is fitted to the bins outside the excluded zones, which run from 2% below to 4% above each limit. The interval comes from 200 Poisson redraws of the counts.

**H3.** TabICLv2 (tabicl 2.2.1, default settings) replaces the polynomial. The difference in missing share is averaged over the four groups. Its interval comes from 50 redraws that both methods share.

All settings are fixed in src/confirm.py in this repository.

### Effect size

H1 asks for a jump less than half as large as without a limit. H2 asks for a missing share of at least one third. Both limits are our judgement of what would be a strong mark of the rules.

### Statistical power

Precision is scaled from the exploration sample to one 7/3 as large. The H1 ratio was 0.10 there (0.09 to 0.12), far below 0.5. For H2, we expect half-widths of 1.3 points for IPF men to 3.3 points for traditional women. If the true shares equal the exploratory ones, both hypotheses are almost certain to be supported with the registered zones.

### Inference criteria

Two-sided 95% intervals.

- **H1** is supported if the interval of the ratio lies wholly below 0.5.

- **H2** is supported if the lower end of the interval is above one third in all four groups. If any of the other zones below gives a share under one third in any group, the paper says that H2 holds only with the registered zones and reports the range.

- **H3** is supported if the interval of the difference lies wholly below 0.

H1 is the only primary test, so no correction for multiple tests is made.

### Assumption violation or model non-convergence

If TabICLv2 cannot be run, H3 is reported as not tested. Any other departure from the code is listed in the paper with its reason.

### Reliability and robustness testing

- **Zones:** the missing share is repeated with the lower zone at 3% instead of 2%, and with the upper zone at 5% instead of 4%. In the exploration sample, the first gave 29% to 44% and the second 47% to 57%. We therefore expect H2 to hold only with reservations.

- **Penalised spline** in place of the polynomial.

- **Surplus just below the limits,** as a second reading of the same behaviour.

- **Known-answer test, done:** the polynomial was unbiased when lifters only cut weight. It read about 9 points too low when others also gained weight up to a limit.

The complete script has been run on the exploration sample and gives the results of the report.

### Exploratory analysis

Results for single limits, by year and by drug-tested status may be shown. They are labelled exploratory. The study describes weigh-ins and cannot say how or why a lifter came to weigh under a limit.
