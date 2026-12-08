# Backend summary for John

December 8, 2026. This is a retrospective for the presentation, not a saved chat transcript. I used ChatGPT/Codex and Grok and don't have a complete conversation export to share. This summary uses the repository, recorded test results and our team messages.

The main things we had to work through:

- The professor's demo already occupied the required backend folder. We kept it separately before creating our repository.
- Working on Windows did not prove the instructions covered every computer. John's Mac test showed where the README needed more detail.
- The original backend commits went straight to main. This documentation update uses a branch and PR for feedback before merging.

I built a general library backend using FastAPI and PostgreSQL in Docker, with the original 10,000-book CSV. Books, members and loans are the basics. Physical copies are separate from titles because two copies can be in different places. Locations, transfers and community stops support the traveling library idea.

The API contract let Ricky and John build their screens separately. They could look at /docs, see what to send, and try a request. Each of us runs a local database. We don't need to share the actual database files.

On Windows, the demo was kept as week6-lecture-demo-backend, leaving week6-assignment-backend for our project. Docker was already installed and running. I don't have a Windows installation failure to report. The recorded checks show 14 tests passing, including from a fresh GitHub clone with a separate database. A test-library deprecation warning appeared, but it did not stop the tests and we did not fix it.

One test checks two members trying to borrow the same copy. Only one should succeed. That is a design rule we tested, not a claim that we first encountered a double-checkout bug.

John later reported that the backend worked on his MacBook Air with Ricky's frontend. He suggested explaining Docker startup and what to do when the old demo already occupies the folder. Ricky reported that his Mac setup went smoothly. So the problem was a gap in the setup instructions, not a broken backend on every Mac.

I have added those clarifications to this branch and updated TESTING.md to credit their reports. Review and merge are still pending. The lesson for me is that testing the code and having another person follow the instructions are two different things. Both help.

The original backend has several commits on main, not an initial PR. This follow-up is a chance to improve that process rather than pretend the original work used it.

Evidence:

- 6ccbd5e: initial repository setup.
- f84b011: database, Docker and book import.
- 26ad4a4: API and tests.
- ba8bc1b: expanded tests and handoff.
- 0fd0627 and TESTING.md: fresh-clone verification.
- Group chat: John's December 3 Mac feedback and Ricky's December 7 report.

This is enough for a simple presentation story. It doesn't need to be a dramatic software failure.