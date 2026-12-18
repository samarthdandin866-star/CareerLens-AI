# CareerLens AI — Mock test and viva preparation

**Project:** CareerLens AI — intelligent resume analysis and career preparation  
**Type:** Full-stack, local web application with explainable NLP and SQLite  
**Target users:** College students, internship applicants and placement trainees

## 1. A natural one-minute introduction

"Good morning. My project is CareerLens AI, a web application for students who are preparing for placements or internships. The problem I noticed is that students often do not know whether their resume matches the job they are applying for, or which skills they need to improve. This application takes a resume and a selected job profile, extracts technical skills, calculates an approximate matching score, and highlights missing skills. It also generates a learning plan, gives interview practice questions and saves previous results. The frontend is built using HTML, CSS and JavaScript, the backend uses Python, and SQLite stores the user and analysis records. The matching engine uses skill extraction and TF-IDF cosine similarity, so its output can be explained. It works locally without a paid API."

## 2. Problem statement

Students preparing for jobs have difficulty understanding job requirements, identifying skill gaps, and checking whether their resumes contain relevant evidence. Reviewing every job description manually is time-consuming. They also lack a convenient way to track preparation and practise role-specific questions.

## 3. Proposed solution and objectives

CareerLens provides a single workspace to:
- Extract resume content from a PDF, DOCX, TXT or pasted text.
- Compare resume text with built-in or custom job descriptions.
- Calculate an understandable fit estimate and separate resume checklist.
- Identify missing skills and suggest a focused roadmap.
- Practise technical and behavioral interview questions.
- Store previous results and download a PDF report.

## 4. Technologies and reasons

| Technology | Purpose | Why selected |
|---|---|---|
| HTML | Page structure | Standard web markup |
| CSS | Layout and responsive design | No external UI dependencies |
| JavaScript | DOM, events, fetch API | Dynamic frontend without build step |
| Python | Server and text processing | Readable and portable |
| SQLite | Account, session and history persistence | Lightweight embedded database |
| pypdf | Text extraction from PDF | Pure-Python library bundled with source |
| TF-IDF + cosine similarity | Text relevance | Simple, interpretable NLP technique |
| PBKDF2-HMAC-SHA256 | Password hashing | Salted, deliberately slow key derivation |
| unittest | Automated test cases | Python standard testing framework |

## 5. Architecture

```text
User → Browser UI → HTTP request (JSON) → Python backend
                                      ↙        ↓        ↘
                                SQLite     NLP engine    PDF export
                                      ↘        ↓        ↙
                                  JSON analysis result → Dashboard
```

The browser calls server routes using fetch. Python authenticates the user and extracts or analyzes text. SQLite stores the result under the user ID. The response is returned as JSON and displayed by JavaScript.

## 6. Algorithm (important for viva)

1. Get the resume and chosen job description.
2. Use regular expressions with case-insensitive aliases to recognize skill terms.
3. Create three groups: detected skills, matched skills and missing skills.
4. Calculate skill coverage as matched skills divided by target skills, multiplied by 100.
5. Tokenize the resume and job description; remove stopwords.
6. Compute TF-IDF for both texts. Frequent and distinctive words receive weights.
7. Calculate cosine similarity, a measure of the angle between the weighted document vectors.
8. Compute the job-fit estimate as 80% skill coverage and 20% text similarity.
9. Apply the independent 100-point resume checklist.
10. Create learning tasks for missing skills and save the result in SQLite.

**Formulas:**

- Skill coverage (%) = number of matched required skills / number of recognized required skills × 100
- TF-IDF = term frequency weight × inverse document frequency
- Cosine similarity = (A · B) / (||A|| × ||B||)
- Job fit = round(0.8 × rounded skill coverage + 0.2 × rounded similarity)

Example: the supplied fictional sample resume matches five out of eight frontend skills. Coverage displays as 62% (Python rounding of 62.5), similarity is 13%, and job fit displays as 52/100. Three missing skills are React, REST APIs, and HTML Accessibility. The checklist displays 100/100 (all checklist conditions passed). A strong checklist does not imply a strong match to every role.

## 7. Live demo (4–5 minutes)

1. **Open** the VS Code terminal and run `python server.py`. Show the page at localhost.
2. **Authentication:** click Try the demo workspace, or register a local account before the examination. Demo mode avoids password failures.
3. **Upload:** click Try a sample resume (or upload demo/sample_resume.pdf). Explain extraction.
4. **Select role:** choose Frontend Developer. Briefly show its listed skill requirements.
5. **Analyze:** click Analyze resume. Explain the real calculated results: 52 job fit, 100 resume checklist, five matched skills, three missing.
6. **Learning:** show the suggested roadmap. Mention that skills are grouped into weeks.
7. **Report:** click Download PDF report and open the saved PDF.
8. **Interview:** click Practise interview and answer "How would you make a webpage responsive?" with "I use the viewport meta tag, media queries, CSS Flexbox and Grid to make layouts adapt to different screen sizes." Show the feedback.
9. **History:** open History. Show the analysis and attempt were saved. Sign out and sign in again if asked to demonstrate persistence.
10. **End:** state that the project calculates an educational estimate rather than making hiring decisions.

If there is an internet outage, use the same local demo. If an upload fails with a scanned PDF, use the sample or paste text.

## 8. Common viva questions and answers

**1. What is the aim of your project?**  
To help students identify how closely their resume matches a target job and prepare a learning plan and interview practice.

**2. What real-world problem does it solve?**  
Students often struggle to interpret job descriptions and prioritize skill development. It automates part of this comparison and organizes preparation.

**3. What is NLP?**  
Natural Language Processing is the process of analyzing and working with human language using computers. This project uses tokenization, skill recognition, and TF-IDF.

**4. Is this a generative AI project?**  
No. It is an explainable NLP and rule-based system. It does not call a large language model or use a trained recruitment model.

**5. What is TF-IDF?**  
Term Frequency–Inverse Document Frequency assigns weights to words based on their frequency and distinctiveness across documents.

**6. What is cosine similarity?**  
It measures the similarity between two numerical vectors using their angle. In this project, vectors represent the weighted text of the resume and job description.

**7. Why do you use TF-IDF and skill matching together?**  
Skill matching directly checks known requirements, while TF-IDF compares overall text relevance. Combining both gives a more explainable estimate.

**8. How is the score calculated?**  
The job-fit score uses 80% skill coverage and 20% text similarity. Resume checklist score is calculated separately from six weighted checks.

**9. What is the difference between these two scores?**  
Job fit estimates relevance to a particular role. The checklist checks whether basic resume information and evidence are present. Neither is an employer's actual ATS result.

**10. How do you extract a PDF resume?**  
pypdf reads text from individual PDF pages. DOCX files are ZIP containers, so word/document.xml is parsed. TXT is decoded as UTF-8.

**11. What if a resume is scanned as an image?**  
This system does not include OCR, so it asks the user to paste the text or upload a text-based document instead.

**12. Why did you choose SQLite?**  
SQLite is lightweight, requires no separate database server, and saves data in a single local file. It is suitable for a standalone college project.

**13. What tables are used?**  
Users, sessions, analyses and attempts. User IDs connect analyses and attempts to the appropriate account.

**14. How are passwords protected?**  
They are salted and hashed with PBKDF2-HMAC-SHA256. Plain-text passwords are never stored. Sessions use random tokens whose hashes are stored in SQLite.

**15. How does frontend communicate with backend?**  
JavaScript uses the fetch API to send HTTP requests with JSON. The backend processes requests and returns JSON results.

**16. What is input validation?**  
Checking that inputs meet expected rules before processing. Examples are email format, password length, file size, file type, and minimum resume text length.

**17. How does the learning roadmap work?**  
The algorithm finds the missing skill list and maps each skill to a practical learning task, grouping up to two skills per week.

**18. How are interview answers evaluated?**  
The system checks whether suggested concepts appear in the answer and includes a small answer-length component. It provides practice hints, not a factual grade.

**19. How did you test the project?**  
Python unit tests verify the scoring and extraction logic. HTTP integration tests verify login, session access, uploads, history, isolation, report generation and validation. Fourteen automated tests passed. A frontend logic smoke test also passed; the real-browser smoke test needs to be run on the target machine.

**20. What are limitations of the project?**  
A keyword-based model may miss synonyms or context, cannot verify genuine expertise, lacks OCR and does not predict hiring. It is a local educational prototype.

**21. What features can be added in the future?**  
OCR, semantic matching using embeddings, verified job postings, improved interview evaluation, account recovery, production-grade deployment and accessibility improvements.

**22. Why is your project different from a basic resume builder?**  
A resume builder focuses on formatting. CareerLens compares an existing resume with specific job requirements and gives actionable preparation guidance.

## 9. What to show if asked to explain code

- Open `engine.py`: focus on `extract_skills()`, `tfidf_similarity()`, `analyze()`, `resume_check()`, and `grade_answer()`.
- Open `server.py`: show `Database`, `password_hash()`, `make_server()`, and the `/api/analyze` route.
- Open `static/app.js`: show `api()`, `analyzeView()`, `results()`, and the form submit event handler.
- Open `tests/test_careerlens.py`: run the tests and explain one positive and one negative case.

## 10. Final checklist before 9 AM

- [ ] Extract the ZIP completely.
- [ ] Verify Python version and run server.py.
- [ ] Open the local website and complete the demo once.
- [ ] Upload the sample PDF and confirm analysis.
- [ ] Download a report and open the PDF.
- [ ] Answer one interview question and verify history.
- [ ] Run unit tests and read the results.
- [ ] Practise the one-minute introduction twice.
- [ ] Carry the extracted project and ZIP as backup.
- [ ] Keep a browser tab and the VS Code terminal ready.

**Tip:** Be honest that this is an academic NLP prototype. Explain the scoring logic instead of claiming it uses generative AI or real company hiring decisions.
