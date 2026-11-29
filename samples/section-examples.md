## places

<examples>
<example>
**Source text:** "_User Agents:_ Over all scans ...", (a paragraph continuing user agents, no
label), (a paragraph on error types, no label), "_Location:_ During our latest scan ...";
later "_Existence of Fields:_ ...", "_Conformity of Contact Fields:_ ...", and a subsection on
deployment over time with no labels at all.

**Lesson:** A place names the choice and says where it comes up. What the authors chose is the
next step's work.

**Good:**
### Paragraph labels
Whether a paragraph opens with an italic run-in label and a colon. Comes up at every paragraph
of the access and content subsections, and at every paragraph of the deployment subsection,
where none has one.

**Bad:**
### Paragraph labels
Each paragraph after the first opens with an italic label naming its topic: "_User Agents:_",
"_Location:_".

**Why the good one is better:** The bad one states a pattern from the first two labelled
paragraphs, before the unlabelled ones between them were read, and the pattern is false for
most paragraphs in the section. The good one only says that the choice exists and where every
instance of it is, which is what the next step needs.
</example>

<example>
**Source text:** "is shown in Table 1. We state that, in general, retrieval without a link to
our scan server was more successful ..." (a table of eight counts); "Figure 3 shows an overview
of the deployment rates. The x-axis shows the time, and the y-axis the percentage ..."; "Table 2
shows a comparison ..."; "Figure 4 shows the frequency of the existence of all fields ..."; and
three more figures.

**Lesson:** The same choice recurs at every float; the place lists all of them.

**Good:**
### Introducing a table or figure
What the prose says before the float appears and what it adds after. Comes up at both tables and
at all five figures.

**Bad:**
### Introducing a table
Before a table of counts, the prose states the pattern the table shows and the size of the
difference in words, "around 1 percentage point more files retrieved".

**Why the good one is better:** The bad one is built from one table, already states what the
authors chose, and leaves out the figures, where the same choice is made. The good one names the
choice and every spot it comes up at, tables and figures together.
</example>

<example>
**Source text:** "It should be noted that some of the scans did not complete successfully,
resulting in gaps in the figure"; "we only saw this 18 times per scan on average and thus
determined this case to be insignificant"; "as our latest scan took place in January 2023,
website operators might not have updated their security.txt files"; "this value is highly
influenced by extreme cases".

**Lesson:** A place includes the spots where the choice was not made, not only where it was.

**Good:**
### Caveats on a result
Where a qualification of a result is placed, and which results get none. Comes up beside the
deployment figure, the count of files with only an Expires field, the expiry-date result and the
average time since expiry; the other negative findings have none.

**Bad:**
### Data gaps acknowledged inline
A limitation that affects one figure is stated beside that figure, with what the authors changed
in response.

**Why the good one is better:** The bad one stopped at the first caveat and wrote it up as the
only kind there is. The good one lists the four places a caveat sits and notes the results that
got none, so the next step can ask what separates them.
</example>
</examples>

## spots

<examples>
<example>
**Source text:** Opening paragraph of a results subsection: "we analyzed how the user agent
impacts the response rates. Our analysis also includes a comparison between the allowed
locations." Then "_User Agents:_ Over all scans ...", (a paragraph continuing user agents, no
label), (a paragraph on error types, no label), "_Location:_ During our latest scan ...". In
the content subsection: "_Existence of Fields:_ ...", (one continuation), "_Conformity of
Contact Fields:_ ...", (two continuations), "_Conformity of Expires Fields:_ ...", (three
continuations), "_Most common contact domains:_ ...", "_dnssecuritytxt:_ ...". The deployment
subsection follows one topic over time and has no labels, including its last paragraph, on
dnssecuritytxt.

**Lesson:** List every spot, labelled and unlabelled, then say what separates them.

**Good:**
### Paragraph labels
Labelled: "_User Agents:_", "_Location:_", "_Existence of Fields:_", "_Conformity of Contact
Fields:_", "_Conformity of Expires Fields:_", "_Most common contact domains:_",
"_dnssecuritytxt:_". Unlabelled: the paragraphs that continue each of those topics ("Most
emails, 63.5% on average", "Overall, most dates were not expired"), the error-types paragraph,
and every paragraph of the deployment subsection, including the one that turns to dnssecuritytxt
("We also analyzed the deployment of dnssecuritytxt."). Situation: a label marks a paragraph that
starts a new topic; a paragraph that continues a topic has none; a subsection on one topic
throughout has none. Two paragraphs that start a topic carry no label, on error types and on
dnssecuritytxt in the deployment subsection.

**Bad:**
### Paragraph labels
Each paragraph after the first opens with an italic label naming its topic: "_User Agents:_",
"_Location:_". The deployment subsection has no labels.

**Why the good one is better:** The bad one repeats the first step's guess without reading the
paragraphs between the labelled ones, and reports the unlabelled subsection without asking what
separates it. The good one lists every spot on both sides, states the one situation that covers
them, and keeps the two exceptions in view instead of hiding them.
</example>

<example>
**Source text:** "is shown in Table 1. We state that, in general, retrieval without a link to our
scan server was more successful, with around 1 percentage point more files retrieved, the only
exception being the cURL user agent at the root directory ..." (a table of eight counts follows).
"Figure 3 shows an overview of the deployment rates. The x-axis shows the time, and the y-axis
the percentage of websites ... Table 2 shows a comparison of the deployment rates per group at
our first and our last scan. ... In the top 100, security.txt was deployed, on average, in 32.7%
of websites". "Figure 4 shows the frequency of the existence of all fields ... The x-axis shows
the time, while the y-axis shows the percentage ... A _Contact_ field existed in an average of
89% of all files." (The same shape at two more figures; one figure gets what it shows but no
axes sentence.)

**Lesson:** Check the choice at every float before saying what the authors do; where one float
differs, say how.

**Good:**
### Introducing a table or figure
Both tables and four of the five figures: the prose first says what the float holds and how to
read it ("The x-axis shows the time, and the y-axis the percentage of websites", "the changes in
deployment rates between these scans are listed"), then states the pattern with the values that
carry it ("around 1 percentage point more files retrieved", "an average of 89% of all files")
and names the exception where there is one. The counts and rows stay in the table. The one
figure comparing two scans gets what it shows but no sentence on how to read it. Situation: how
to read it, then what it shows, with the few values that carry the point.

**Bad:**
### Introducing a table
Before a table of counts, the prose states the pattern the table shows and the size of the
difference in words, "around 1 percentage point more files retrieved", and leaves the counts to
the table. When the sentence that closes a passage draws its conclusion from the table, the
values return to the prose: "only increased by 6.3%, the top 100k group increased by 31.3%".

**Why the good one is better:** The bad one looked at one table and one closing sentence; "the
size of the difference in words" does not say which values enter the prose, and the second
sentence turns one instance into a condition the other floats do not support. The good one was
checked at all seven floats, treats tables and figures together because the authors do, and
records the one float that differs.
</example>

<example>
**Source text:** Beside a figure of deployment over time: "It should be noted that some of the
scans did not complete successfully, resulting in gaps in the figure". Beside a count of files
with only an _Expires_ field: "we only saw this 18 times per scan on average and thus determined
this case to be insignificant". Beside a result on expiry dates: "as our latest scan took place
in January 2023, website operators might not have updated their security.txt files". Beside an
average: "this value is highly influenced by extreme cases". Negative findings with no caveat:
"About half of the files transferred failed the syntax check", the low overall adoption, the
policy-without-contact violation.

**Lesson:** The spots where the choice was not made are what give the situation.

**Good:**
### Caveats on a result
With a caveat: the figure with gaps, the Expires-only count, the expiry-date result, the average
driven by extremes. Without: "About half of the files transferred failed the syntax check", the
low overall adoption, the policy-without-contact violation. Situation: a caveat follows a result
in the next sentence where the measurement itself could produce the finding (gaps, timing) or
where outliers drive a statistic; a plain negative finding stands without one.

**Bad:**
### Data gaps acknowledged inline
This happens in one spot only. The gaps are flagged at the first time-series figure, together
with the fix: "some of the scans did not complete successfully, resulting in gaps in the figure"
and "We adapted our implementation of the downloader component".

**Why the good one is better:** The bad one found the first caveat, called it a singleton, and
attached a detail of that one case, the fix, as if it were part of the practice. Reading the rest
of the section for other places a caveat could sit finds three more, and reading the negative
findings that got none gives the situation.
</example>
</examples>

## observations

<examples>
<example>
**Source text:** Opening paragraph of a results subsection: "we analyzed how the user agent
impacts the response rates. Our analysis also includes a comparison between the allowed
locations." Then "_User Agents:_ Over all scans ...", (a paragraph continuing user agents, no
label), (a paragraph on error types, no label), "_Location:_ During our latest scan ...". In
the content subsection: "_Existence of Fields:_ ...", (one continuation), "_Conformity of
Contact Fields:_ ...", (two continuations), "_Conformity of Expires Fields:_ ...", (three
continuations), "_Most common contact domains:_ ...", "_dnssecuritytxt:_ ...". The deployment
subsection follows one topic over time and has no labels, including its last paragraph, on
dnssecuritytxt.

**Lesson:** A label marks where a new topic starts; a paragraph that continues a topic never
carries one.

**Good:** A paragraph that starts a new topic within a subsection opens with an italic label
naming the topic and a colon, and the sentence runs on from it: "_User Agents:_ Over all
scans", "_Conformity of Expires Fields:_ Figure 5 shows". A paragraph that continues the topic
carries no label, and a subsection on one topic throughout has none. Two paragraphs that start
a topic carry no label, on error types and on dnssecuritytxt in the deployment subsection; they
are the exceptions.

**Bad:** Where a subsection answers several questions in turn, each paragraph opens with an
italic label naming its question and a colon, and the sentence runs on from it: "_User
Agents:_" (L183), "_Location:_" (L202). 5.2 has no labels (L204-228).

**Why the good one is better:** The bad one says "each paragraph" without looking at the
paragraphs between the two labelled ones, which continue a topic and carry no label, so the
lesson it states is wrong. "5.2 has no labels" locates by section number and gives no reason,
so a writer could only conclude that a second subsection never gets labels whatever it holds.
The good one says what separates a labelled paragraph from an unlabelled one, which is the
test the writer can apply to their own paragraphs, and it reports the exceptions rather than
hiding them.
</example>

<example>
**Source text:** "The number of received, filtered security.txt files by user agent and
location combination, based on all 42 scans, is shown in Table 1. We state that, in general,
retrieval without a link to our scan server was more successful, with around 1 percentage
point more files retrieved, the only exception being the cURL user agent at the root
directory ..." (a table of eight counts follows). "Figure 3 shows an overview of the deployment
rates. The x-axis shows the time, and the y-axis the percentage of websites ... Table 2 shows a
comparison of the deployment rates per group at our first and our last scan. ... In the top
100, security.txt was deployed, on average, in 32.7% of websites". "Figure 4 shows the
frequency of the existence of all fields ... The x-axis shows the time, while the y-axis shows
the percentage ... A _Contact_ field existed in an average of 89% of all files." (The same
shape at two more figures; one figure gets what it shows but no axes sentence.)

**Lesson:** The prose tells the reader how to read a table or figure before saying what it
shows, then gives the few values that carry the point. The rows stay in the table.

**Good:** At every table and figure, the prose first says what the float holds and how to read
it ("The x-axis shows the time, and the y-axis the percentage of websites", "the changes in
deployment rates between these scans are listed"), then states the pattern with the values that
carry it ("around 1 percentage point more files retrieved", "an average of 89% of all files")
and names the exception where there is one. The counts and rows stay in the table.

**Bad:** Before a table of counts, the prose states the pattern the table shows and the size
of the difference in words, "around 1 percentage point more files retrieved", and leaves the
counts to the table. When the sentence that closes a passage draws its conclusion from the
table, the values return to the prose: "only increased by 6.3%, the top 100k group increased
by 31.3%".

**Also bad:** Where a figure sorts things into groups, the paragraph before it walks through
the groups in the figure's order and ends on the figure's headline value: "Finally, about 4.5%
of requests ended with a valid response".

**Why the good one is better:** "The size of the difference in words" does not say which
values enter the prose: not every row, but not none either, and a writer cannot tell which.
The second sentence of the bad one is a single instance given a condition, "the sentence that
closes a passage", that the evidence does not support, since values from the table appear in
the prose elsewhere too. The figure version describes the shape of one figure's paragraph
rather than the choice a writer meets at every figure. The good one was checked at all seven
floats, treats tables and figures together because the authors do, and states the one lesson:
how to read it, then what it shows, with the few values that carry the point.
</example>

<example>
**Source text:** Beside a figure of deployment over time: "It should be noted that some of the
scans did not complete successfully, resulting in gaps in the figure". Beside a count of files
with only an _Expires_ field: "we only saw this 18 times per scan on average and thus
determined this case to be insignificant". Beside a result on expiry dates: "as our latest
scan took place in January 2023, website operators might not have updated their security.txt
files". Beside an average: "this value is highly influenced by extreme cases". The Limitations
subsection covers (blocked user agents), (HTTPS-only scanning and misconfigured servers) and
(files the pipeline discarded), and repeats none of the four.

**Lesson:** A caveat about one result sits beside that result. Limitations of the method as a
whole are collected in the Limitations subsection.

**Good:** Wherever a result needs a caveat, the authors state it in the sentence after the
result, "resulting in gaps in the figure", "highly influenced by extreme cases", and do not
defer it. The Limitations subsection holds only limitations of the whole method, and repeats
none of the caveats already given beside a result.

**Bad:** A limitation that affects one figure is stated beside that figure, in the results,
with what the authors changed in response: "some of the scans did not complete successfully,
resulting in gaps in the figure" and "We adapted our implementation of the downloader
component".

**Why the good one is better:** The bad one was built from one instance, so its situation, "a
limitation that affects one figure", is far narrower than the practice. Its second quotation
illustrates "what the authors changed", a detail of that one case, not the placement the
sentence is about, so a reader cannot see which words are evidence for which claim. Reading
the rest of the section for other places a caveat could sit finds three more beside their
results, and reading the Limitations subsection shows what goes there instead; that gives the
writer the dividing line.
</example>
</examples>
