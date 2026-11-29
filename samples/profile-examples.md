## duplicates

<examples>
<example>
**Source:** A1-K3 (a results section): "A paragraph that starts a new topic within a subsection
opens with an italic label naming the topic and a colon, and the sentence runs on from it:
"_User Agents:_ Over all scans"". A2-K3 (a results section): "The italic label-and-period opening
marks the first paragraph of each top-level group of a framework, with the sentence running on
from it: "_Identify_. The identify function comprises the first six rows in Figure 10."". Both
also report that a paragraph continuing the topic carries no label.

**Lesson:** A merge is the same situation and the same choice in more than one article. The
wording covers both and carries a quotation from each; a detail on which the articles differ is
left for the contradictions step.

**Good:**
<merge ids="A1-K3, A2-K3">
why: both mark the first paragraph of a new topic or group with an italic run-in label and leave continuation paragraphs unlabelled
text: In a results section that walks through several topics or groups, the first paragraph of each opens with an italic run-in label and the sentence runs on from it: "_User Agents:_ Over all scans", "_Identify_. The identify function comprises the first six rows in Figure 10." A paragraph that continues the topic carries no label.
</merge>

**Bad:**
<merge ids="A1-K3">
why: labels mark new topics
text: A paragraph that starts a new topic opens with an italic label and a colon: "_User Agents:_ Over all scans".
</merge>

**Why the good one is better:** The bad one has one article's ID, so it is not a merge, and its
wording keeps the colon, which the other article does not use. The good one names the practice
the two articles share, quotes both, and leaves the colon-versus-period difference to the
contradictions step where it belongs.
</example>
</examples>

## contradictions

<examples>
<example>
**Source:** A1-K14 (an introduction): "The section closes on the roadmap ... No finding is
previewed." A2-K9 (an introduction): "The introduction sets the findings out in labelled list
items, "Our contributions are as follows:", and the conclusion gives them as unlabelled prose
paragraphs." A1 poses two numbered research questions and lists no contributions; A2 tags its
contributions by research question and states a finding under each.

**Lesson:** Look for what separates the articles before writing "both ways". Here the articles
differ in whether the introduction has a contributions list at all, and that is the situation.

**Good:**
<contradiction ids="A2-K9 | A1-K14">
why: the introduction that lists contributions states findings in them; the introduction that only poses research questions previews no finding
text: Where the introduction lists contributions, each item states a finding: "Our contributions are as follows:". Where the introduction only poses research questions and ends on a roadmap, no finding is previewed.
</contradiction>

**Bad:**
<contradiction ids="A2-K9 | A1-K14">
why: the authors differ
text: Some introductions preview findings and some do not.
</contradiction>

**Why the good one is better:** The bad one stops at the difference without asking what goes with
it, so the writer learns nothing they can apply. The good one found that the preview goes with a
contributions list, which the writer can test their own introduction against.
</example>

<example>
**Source:** A1-K3 and A2-K3, the label observations above. One article's labels end in a colon
("_User Agents:_"), the other's in a period ("_Identify_."). Both are results sections, both walk
through groups, both run the sentence on from the label.

**Lesson:** "Both ways" is the right record when the articles match in everything the observations
show and still differ.

**Good:**
<contradiction ids="A1-K3 | A2-K3">
why: tried the kind of study, the kind of grouping and the position of the paragraph; the two results sections match in all of them and differ only in the mark after the label
text: The mark after a run-in label is not fixed at this venue: one article closes it with a colon, "_User Agents:_ Over all scans", the other with a period, "_Identify_. The identify function".
</contradiction>

**Why the good one is better:** It names what was tried, so a reader can see that "both ways" was
earned and not assumed.
</example>
</examples>

## departures

<examples>
<example>
**Source:** A1-K23 (results) and A1-K14 (discussion): "Interestingly," introduces a surprising
pattern in a time series: "Interestingly, two significant drops in non-expired dates happened around
New Year’s Eve." A2's observations say nothing about how a surprising result is marked.

**Lesson:** Silence in one article's observations is settled by reading that article's section
file, and the record says so.

**Good:**
<departure article="A2" from="A1-K23" checked="yes">
why: A2's observations report no flag for a surprising result; its results section, read in full, contains no such flag and states its surprises as plain findings
text: One article marks a surprising time-series result with "Interestingly," before stating it; the other states surprises without a flag.
</departure>

**Bad:**
<departure article="A2" from="A1-K23" checked="no">
why: A2 does not flag surprises
text: Only one article flags surprising results.
</departure>

**Why the good one is better:** The bad one claims what A2 does without having looked, so the
writer cannot tell "A2 does not do it" from "nobody checked". The good one read the file and says
what the text does.
</example>
</examples>

## select

<examples>
<example>
**Source:** Venue observations from the merge and contradiction steps: (a) "Subsection headings are short
plain noun phrases that name the aspect measured, never the finding: "Access", "Conference Statistics"."
(b) "Results carry their interpretation in the same paragraph as the numbers; there is no separate
takeaway paragraph." (c) "Exact computed values carry one decimal: "32.7%"; averages go both ways: "89%"
against "63.5%"." (d) "The mark after a run-in label is not fixed: one article closes it with a colon,
the other with a period." (e) "A caveat about one result sits in the sentence after that result;
limitations of the method as a whole are collected in their own subsection."

**Lesson:** Keep what changes the text a writer would otherwise produce. Leave what a writer could not get
wrong.

**Good:**
<keep ids="A1-K4, A2-K3">
why: the author's rules call for claim-first headings; a claim heading would stand out in a results section at this venue
</keep>
<keep ids="A1-K6, A2-K10">
why: the author's rules require a takeaway paragraph after each result cluster; the venue puts the interpretation inside the paragraph
</keep>
<keep ids="A1-K9, A2-K7">
why: a writer would collect caveats in a limitations section or attach none; readers here expect the caveat beside the result
</keep>

**Bad:**
<keep ids="A1-K10, A2-K12">
why: precision of numbers matters to readers
</keep>

**Why the good one is better:** The bad one keeps the decimals observation, but the venue writes averages
both ways, so a writer can do nothing wrong there and the observation only adds to what they must hold.
The label-mark observation is both ways too and is reference already. The three kept ones each name what
the writer would otherwise do and why the venue's readers would notice.
</example>
</examples>

## rules

<examples>
<example>
**Source:** Venue observation from the merge step: "Subsection headings are short plain noun
phrases that name the aspect measured or the job of the part, never the finding: "Access",
"Deployment", "Conference Statistics"." Rule S23: "Headings and paragraph labels are claims, not
topics." Rule S1: "Every domain term, acronym, artifact, or coined construct is defined in plain
language at first use." Venue observation: "The studied standard is described once where it first
appears, in a clause that says what it is: "It describes a simple text file"." Venue observation
on hedging: "Claims about why operators behave as they do are hedged ... Claims that read a
measured rate, a direction or a large change are stated firmly." Rule S18: "flag every empirical
or causal universal ... add the calibrated hedge where the claim outruns the evidence."

**Lesson:** Covered means the same thing at the same specificity. Narrower stays. Opposite
throughout is switched off.

**Good:**
<covered ids="A1-G9, A2-G7" rule="S1">
why: both say a term is defined in plain words at its first use and then used bare; the rule already tells the author this
</covered>

<rule id="S23" change="off">
why: in every article the headings name the aspect measured or the part's job and never state a finding
text: Headings at this venue are topic labels ("Access", "Conference Statistics"); claim-first headings would stand out.
</rule>

**Bad:**
<covered ids="A1-G3, A2-G5" rule="S18">
why: both are about hedging
</covered>

**Why the good one is better:** The bad one drops the venue's hedging observation as covered by
S18, but S18 only says to hedge where a claim outruns its evidence, while the venue observation
says which claims those are at this venue (unobserved motives) and which are stated firmly
(measured direction). That is narrower, so it stays. S1 and the term observation say the same
thing at the same level, so dropping the observation loses nothing. S23 is contradicted
throughout, so it is switched off rather than given an exception.
</example>
</examples>
