# Draft notes for John

For version 6 of the shared deck. These are suggested words for the existing slides, not a separate presentation. Micaiah speaks on slides 4 and 5, about two minutes total.

Slide 4: backend and API contract

Keep FastAPI, PostgreSQL, Docker, 10,000 books and the recorded 14 passing tests. Replace the claim that the docs "can't go out of date" or are "always accurate" with: "FastAPI generates the request and response documentation from the running code. We still test the behavior."

Speaking draft:

"My part was the backend. It keeps books, members and loans in PostgreSQL, and FastAPI lets the frontend ask for them. Physical copies are separate from titles, since two copies could be borrowed by different people or kept in different places.

The useful part for our team was the API contract. Ricky and John could open /docs, see what a request needed, and try it. They didn't need my database files. We each ran our own backend with Docker. The same API also supports locations and transfers for the traveling library idea."

Slide 5: Windows setup

Suggested bullets:

- Preserved the class demo before creating our backend in the required folder.
- Docker already worked on Windows; 14 recorded tests passed, including from a fresh clone.
- John's Mac test showed where Docker startup and existing-folder instructions needed more detail.
- Documentation changes are in a PR for teammate review.

Speaking draft:

"I didn't have a big Windows installation problem. One setup detail was that the class demo already used the folder we needed, so we kept that separately.

The more useful lesson came from John's Mac test. The app worked, but the instructions needed more detail about Docker startup and the old demo folder. I put those changes on a branch for review. My original backend work went straight to main, so this is also a chance to get the review step right."

After review and merge, change the last part to: "I put those changes through a PR and got teammate feedback before merging." Only say this after it happens.

Slide 11: lesson for John's closing

"Working on one computer isn't the whole test. John's Mac setup exposed gaps in the backend instructions. Micaiah clarified Docker startup and preserving the demo folder, with the changes sent for PR review."

Other details:

- Credit the backend assistance as ChatGPT/Codex and Grok rather than a Claude conversation.
- Don't add this PR to slide 8's merged count until it merges.
- John owns the shared deck. These notes don't replace his PowerPoint or claim that he has accepted the wording.
- Keep the team's earlier December 10 before-class upload target, even though the Canvas dashboard lists December 11 for Module 8.