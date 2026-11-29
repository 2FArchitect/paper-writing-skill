## duplicates

<examples>
<example>
**Source:** Section observations S3-1, S5-1, S6-1 and S7-1 each report that the section opens
with a sentence saying what the section covers and in what order: "we detail the security.txt
standard in the following sections", "A detailed explanation for each step of the pipeline is
given in the following sections", "We first investigate how to best access the security.txt
files", "In the following sections, we discuss and interpret our results before detailing the
limitations". The related-work section and the conclusion do not open this way.

**Lesson:** Observations that report the same situation and choice in several sections become
one article observation, worded to cover all of them, with quotations from more than one
section. The sections that lack the move are not evidence against it here; they are the next
steps' business.

**Good:**
<merge ids="S3-1, S5-1, S6-1, S7-1">
why: the same opening move in every section that has internal topics to announce
text: A section with internal topics opens with a sentence naming what it covers and in what
order: "we detail the security.txt standard in the following sections", "We first investigate
how to best access the security.txt files".
</merge>

**Bad:**
<merge ids="S3-1, S5-1, S6-1, S7-1">
why: four sections do it
text: Every section opens with a sentence saying what it covers and in what order.
</merge>

**Why the good one is better:** The bad one's wording says "every section" when two sections
lack the move, so it is false for a third of the article and gives the writer no way to know
when to leave the sentence out. The good one states the condition the four share, so the
departure records that follow have something to depart from.
</example>
</examples>

## contradictions

<examples>
<example>
**Source:** S3-2 reports that topics in the background are numbered subsections ("### 2.1 RFC
2142 Emails") and that the eight fields of the standard are italic labelled paragraphs
("_Contact:_", "_Expires:_"). S5-2 reports numbered subsections for the procedure ("### 4.5
Definitions") with labelled paragraphs for defined terms ("_valid response:_"). S6-2 and S7-2
report italic labelled paragraphs for topics ("_Existence of Fields:_", "_Deployment:_") and no
subsections except for limitations and future work.

**Lesson:** A contradiction between sections is resolved by the work the sections do, and the
wording names that work as the situation.

**Good:**
<contradiction ids="S3-2, S5-2 | S6-2, S7-2">
why: the sections that set the scene and state the procedure mark topics one way, the sections
that report and interpret results mark them the other; labels inside the first group mark
items of an enumeration, not topics
text: In the sections that set the scene and describe the procedure, each topic is a numbered
subsection, "### 2.1 RFC 2142 Emails", "### 4.5 Definitions", and an italic label marks an
item in an enumeration within one, "_Contact:_", "_valid response:_". In the sections that
report and interpret results, each topic is an italic labelled paragraph, "_Existence of
Fields:_", "_Deployment:_", and subsections are kept for limitations and future work.
</contradiction>

**Bad:**
<contradiction ids="S3-2, S5-2 | S6-2, S7-2">
why: the authors are inconsistent
text: The authors mark topics both with numbered subsections and with italic labels.
</contradiction>

**Why the good one is better:** The bad one stopped at "both ways" without trying the
separations the question lists, and the first one it would have tried, the work the section
does, separates the groups completely. The good one gives the writer a rule they can apply to a
section they have not written yet, and accounts for the labels inside the first group instead
of leaving them as noise.
</example>
</examples>

## departures

<examples>
<example>
**Source:** The merge of S3-1, S5-1, S6-1 and S7-1 (sections open by naming what they cover).
The related-work section opens on its claim instead, "To the best of our knowledge, only two
studies have evaluated the adoption of security.txt", and has no subsections or labelled topics.
The conclusion opens on the problem, "finding the correct contact information of an organization
for disclosing information about vulnerabilities is a difficult task".

**Lesson:** Each departing section gets its own record, and the record says why that section
departs: what it does that the others do not.

**Good:**
<departure section="3 Related Work" from="S3-1, S5-1, S6-1, S7-1">
why: the section has no internal topics to announce; it runs through prior studies one by one
text: With no internal topics to announce, the section opens on its claim: "To the best of our
knowledge, only two studies have evaluated the adoption of security.txt".
</departure>
<departure section="7 Conclusions" from="S3-1, S5-1, S6-1, S7-1">
why: a conclusion summarizes; it has nothing ahead of it to announce
text: The conclusion opens on the problem the article set out to address, "finding the correct
contact information of an organization for disclosing information about vulnerabilities is a
difficult task", not on what it will cover.
</departure>

**Bad:**
<departure section="3 Related Work" from="S3-1, S5-1, S6-1, S7-1">
why: it does not do it
text: The related-work section does not open with a sentence saying what it covers.
</departure>

**Why the good one is better:** The bad one records the absence and nothing else, so the writer
cannot tell whether their own related-work section should open that way. The good one names what
the section does instead and why that removes the need for the move, which is what the writer
can test their own section against.
</example>
</examples>

## article

<examples>
<example>
**Source:** The introduction opens on the researchers' problem, "the ability of security
researchers to quickly and easily notify an organization of any security issues they may have
discovered is crucial", and ends with "The remainder of this article is structured as
follows". The conclusion opens on the same problem, "finding the correct contact information
of an organization for disclosing information about vulnerabilities is a difficult task", then
summarizes the findings and closes on the outlook. The methodology and results refer to the
research questions by number rather than restating them: "to answer the first research
question", "The following presents our results for both research questions we defined".

**Lesson:** Some observations exist only between sections; no section observation could carry
them.

**Good:**
<article>
The conclusion reopens on the problem the introduction opened on, "finding the correct contact
information of an organization for disclosing information about vulnerabilities is a difficult
task", before summarizing what was found.

The research questions are posed once, in the introduction, and later sections refer to them by
number without restating them: "to answer the first research question", "The following presents
our results for both research questions we defined".
</article>

**Bad:**
<article>
The conclusion summarizes the results. The research questions are mentioned in several
sections.
</article>

**Why the good one is better:** The bad one states what the sections contain, which the writer
can see for themselves, and misses the choices: that the conclusion mirrors the introduction's
opening, and that later sections point at the questions instead of repeating them. The good one
names each choice and shows it.
</example>
</examples>

## select

<examples>
<example>
**Source:** Section observations and records on one article: S6-7 "Every subsection heading is a single
bare noun naming the aspect measured: "Access", "Deployment", "Content"." S6-8 "Exact computed values carry
one decimal ... averages go both ways: "89%" against "63.5%"." S6-20 "A caveat sits in the sentence right
after the result it qualifies: "However, this value is highly influenced by extreme cases"." M6 (a merge):
"a paragraph that starts a new aspect opens with an italic run-in label naming it, then a colon." C3 (a
contradiction): the mark after a label is a colon in one section and a period in another.

**Lesson:** Keep what changes the text a writer would otherwise produce, and hand it over as the lesson,
not the evidence.

**Good:**
<keep ids="S6-7">
why: a writer would be inclined to a heading that states the finding; a claim heading would stand out here
text: Head each subsection with the topic it covers, not with the finding.
</keep>
<keep ids="S6-20">
why: a writer would collect caveats in a limitations section or attach none; readers here expect it beside the result
text: Put a caveat about a result in the sentence after that result, not in a limitations section.
</keep>
<keep ids="M6">
why: a writer would use subheadings or nothing; the label-and-colon paragraph is this venue's way of marking a topic
text: Open each paragraph that starts a new topic with an italic label and a colon, and leave continuing paragraphs unlabelled.
</keep>

**Bad:**
<keep ids="S6-20">
why: readers expect the caveat beside the result
text: Where the measurement itself or outliers could produce a number, the caveat sits in the sentence right after it, often opened by "However,": "However, this value is highly influenced by extreme cases". Findings that only report a breach or a low rate stand without a caveat.
</keep>
<keep ids="S6-8">
why: precision matters to readers
text: Give averages one decimal.
</keep>

**Why the good one is better:** The first bad one hands the writer the observation itself, with its
quotation and its topic, when what they need is the one thing to do. The second keeps a point on which
the article goes both ways, so the lesson is false and the writer can do nothing wrong there anyway. Each
good lesson is one sentence, says what to do, and could be followed in an article on any subject.
</example>
</examples>
