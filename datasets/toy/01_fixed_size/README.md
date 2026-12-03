# Toy: fixed-size chunking

A night-shift log from a fictional water treatment plant, transcribed from voice notes into **one line with no paragraph breaks**. A recursive or structure-aware splitter has nothing to hold on to, so it behaves like a fixed-size splitter, which makes this the honest home of the fixed-size baseline.

Small enough to read by eye: 1 document (about 6,000 characters) and 14 questions. Use it to watch what a chunker does before you run the large set.

## What to try

- Chunk at 200, 500 and 1,000 characters with **no overlap**, and check which `boundary` questions lose their evidence across two chunks.
- Add 10–20% overlap and check again.
- Compare chunking by character count with chunking by token count at the same size.

## Question types here

| type | count | what it tests |
|---|---|---|
| single | 6 | a short span: most chunk sizes keep it whole |
| boundary | 6 | a 150–250 character span: likely to be cut without overlap |
| multi | 1 | two spans far apart (the dose went up, then down) |
| unanswerable | 1 | the log doesn't say: the system should say so |

All content is fictional and written for this project.
