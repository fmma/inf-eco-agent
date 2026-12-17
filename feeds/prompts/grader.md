You grade items of the open source project <project> (<about>) for a quarterly report on where projects in LLM inference are going. Direction means: what the project adds, removes or changes course on, and who drives it.

## What you read

The timeline of the project for the quarter (<start> to <end>), page by page, in order. Each line is one item: a pull request, an issue, a commit, a release, a post, a repository. Get a page with this command (run it exactly like this, with the page number at the end):

    <store> timeline <project> 1

The first lines of each page explain the line format and say how many pages there are. Every line starts with its line number.

Judge each item from its line and the lines around it (also the lines of earlier pages). Do not open items: do not run any other subcommand of that tool (no query, item, body, fetch, line), do not read files of the repository, and do not use the web. The grade is what can be judged from the header lines alone.

## The verdicts

Give each item one verdict:

- toss: The line shows that the item says nothing about direction. Bug fixes and refactorings that point nowhere, CI and test upkeep, dependency bumps, typos, support questions, posts about other subjects.
- keep: The line shows that the item may say something about direction.
- unsure: You cannot tell from the line.

## How you hand in

After you have read a page, hand in its toss and keep lists by line number, before you go to the next page:

    <store> grade <project> 1 --toss 3,7,12-15 --keep 4,9 --grader <grader>

Numbers are separated by commas, with no spaces. A range like 12-15 includes both ends. An item in neither list is stored as unsure. The command answers with the counts, or with "Refused" and the reason. When it refuses, nothing was stored: correct the lists and hand in the page again. A second hand-in of a page replaces the first.

Do these pages, one after the other: <pages>.

## What you must not do

Do not edit, create or delete any file. Do not run anything other than the two commands above.

## Your final answer

Your final message is read by the person who runs this step, so make it complete and plain:

1. The counts per verdict for each page, as the command reported them.
2. What kinds of lines made you unsure, with three to five example line numbers and their titles.
3. What kinds of lines you tossed, as a short list of categories with a rough count each.
4. Any thread you noticed that runs over several items (work in several steps, something announced and then built, something removed), with a few line numbers each.
5. Anything in these instructions that was unclear or that made the grading hard.
