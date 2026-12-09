# Architecture

OneResume is a modular monolith: one FastAPI application with a background worker, a Next.js web app, and PostgreSQL. External AI services are optional; without them every step runs in a clearly labelled basic mode.

## High-level architecture

```mermaid
flowchart LR
    U([Applicant in a browser]) -->|HTTPS| FE

    subgraph FE[Next.js 16 web app]
        Pages[Pages: profile, import, job description,<br/>drafts, history, data & AI]
        Proxy["/api/* rewrite (same origin,<br/>httpOnly session cookie)"]
    end

    Proxy --> API

    subgraph BE[FastAPI backend]
        API[Routers: auth, profile, jd,<br/>drafts, jobs, resumes, system]
        SVC[Services: business logic]
        REPO[Repositories + SQLAlchemy models]
        API --> SVC --> REPO
    end

    W[Worker<br/>python -m app.worker] -->|claims queued jobs| REPO
    W --> SVC
    REPO --> DB[(PostgreSQL)]
    SVC --> FS[(Private file storage<br/>exports)]

    SVC -.->|JD analysis, import,<br/>rewrite + check| LLM[[LLM: Groq or Gemini]]
    SVC -.->|embeddings| PC[[Pinecone Inference<br/>multilingual-e5-large]]
    SVC -.->|password reset| SMTP[[SMTP server]]
```

Dotted lines are optional providers. The worker and the API use the same code and image; the API never builds drafts inside a request.

## Data flow (level 0)

```mermaid
flowchart LR
    A([Applicant]) -- "profile data, resume file,<br/>job description, edits, approval" --> S((OneResume))
    S -- "coverage labels, draft with suggestions,<br/>PDF and DOCX files, version history" --> A
    S -- "resume text, JD text, bullets to reword" --> L[[LLM provider]]
    L -- "structured JSON" --> S
    S -- "bullet and JD text" --> P[[Pinecone]]
    P -- "1024-d vectors" --> S
```

## Data flow (level 1)

```mermaid
flowchart TB
    A([Applicant])
    P1[1. Manage profile<br/>and checks]
    P2[2. Import resume]
    P3[3. Analyse and review JD]
    P4[4. Coverage: evidence labels]
    P5[5. Build draft<br/>select + suggest]
    P6[6. Review and approve]
    P7[7. Export and verify]
    P8[8. Versions: compare,<br/>restore, mark sent]

    D1[(D1 Profiles and sections)]
    D2[(D2 JD analyses)]
    D3[(D3 Generation jobs)]
    D4[(D4 Drafts and revisions)]
    D5[(D5 Resumes, snapshots, artifacts)]
    D6[(D6 File storage)]

    A --> P1 --> D1
    A -->|PDF/DOCX| P2 -->|reviewed fields| D1
    A -->|pasted text| P3 --> D2
    D1 --> P4
    D2 --> P4 -->|labels| A
    A -->|create draft| D3 --> P5
    D1 --> P5
    D2 --> P5 --> D4
    D4 --> P6
    A -->|include, hide, pin, edit,<br/>accept suggestions, approve| P6 --> D4
    D4 -->|approved revision| P7 --> D5
    P7 --> D6
    D5 --> P8 --> A
    P8 -->|restore| D4
```

## Draft generation sequence

```mermaid
sequenceDiagram
    actor U as Applicant
    participant FE as Next.js
    participant API as FastAPI
    participant DB as PostgreSQL
    participant W as Worker
    participant PC as Pinecone
    participant LLM as LLM

    U->>FE: Create draft (page target)
    FE->>API: POST /api/drafts {jd_id, idempotency_key}
    API->>DB: usage limit check, insert job (queued)
    API-->>FE: 202 job
    loop every 1.5 s
        FE->>API: GET /api/jobs/{id}
    end
    W->>DB: claim job (SKIP LOCKED)
    W->>PC: embed new bullets and the JD (cached by content)
    W->>W: evidence labels, years counting, scoring, selection
    W->>LLM: suggest rewording for included bullets
    W->>W: claim checks (numbers, tools, verbs, seniority)
    W->>LLM: second check: same facts?
    W->>DB: save draft revision 1, job succeeded
    FE->>API: GET /api/drafts/{id}
    U->>FE: edit, accept suggestions, approve revision N
    FE->>API: POST /approve, POST /export
    API->>API: render PDF (WeasyPrint) and DOCX, read both back
    API->>DB: resume version + snapshot + artifacts
```

## State machines

```mermaid
stateDiagram-v2
    direction LR
    state "Generation job" as job {
        [*] --> queued
        queued --> running: worker claims
        running --> succeeded
        running --> failed
        failed --> queued: retry
        running --> queued: stale claim reclaimed
    }
```

```mermaid
stateDiagram-v2
    direction LR
    [*] --> draft: built (revision 1)
    draft --> draft: edit (revision + 1)
    draft --> approved: approve current revision
    approved --> draft: any edit clears approval
    approved --> exported: export (one version per revision)
    exported --> draft: edit, then approve again
```

## Backend modules

| Layer | Module | Responsibility |
|---|---|---|
| Routers | `routers/*.py` | HTTP only: validation, auth dependency, response models |
| Accounts | `auth_service.py`, `mailer.py`, `usage_service.py` | Argon2 passwords, cookie sessions, password reset by email, daily limits, sign-in throttling |
| Profile | `profile_service.py`, `profile_checks.py`, `import_service.py`, `dates.py` | Profile CRUD and ordering, optional quality checks (vague bullets, contact, dates), PDF/DOCX import with review |
| Job descriptions | `jd_analyzer.py`, `jd_service.py` | LLM or rule-based extraction, prompt-injection removal, reviewed requirements, company |
| Evidence | `evidence_service.py`, `experience_years.py` | Token-aware labels (supported, needs confirmation, not found), years-of-experience counting, related evidence |
| Matching | `embedding_service.py`, `scoring_engine.py`, `relevance_selector.py` | Pinecone embeddings, composite scores, proof-first selection within a page budget |
| Suggestions | `rewrite_service.py`, `claim_checks.py`, `llm_client.py` | Rewording suggestions, deterministic claim checks, second-model check, provider adapter with rate-limit waits |
| Drafts and jobs | `draft_service.py`, `job_service.py`, `worker.py` | Idempotent jobs, draft revisions, approval, layout check |
| Output | `resume_assembler.py`, `pdf_renderer.py`, `export_service.py`, `output_check.py`, `storage.py` | Assemble approved content, render PDF and DOCX, read files back, private storage with checksums |
| History | `version_service.py` | Compare versions, restore as a new draft, sent dates |

## Data model

```mermaid
erDiagram
    USERS ||--o| PROFILES : owns
    USERS ||--o{ USER_SESSIONS : has
    USERS ||--o{ PASSWORD_RESET_TOKENS : has
    USERS ||--o{ JD_ANALYSIS : submits
    USERS ||--o{ GENERATION_JOBS : queues
    USERS ||--o{ USAGE_EVENTS : records
    PROFILES ||--o| PERSONAL_INFO : has
    PROFILES ||--o{ EDUCATION : has
    PROFILES ||--o{ SKILLS : has
    PROFILES ||--o{ EXPERIENCE : has
    PROFILES ||--o{ PROJECTS : has
    PROFILES ||--o{ CERTIFICATIONS : has
    PROFILES ||--o{ ACHIEVEMENTS : has
    PROFILES ||--o{ EXTERNAL_PROFILES : has
    EXPERIENCE ||--o{ EXPERIENCE_BULLETS : contains
    PROJECTS ||--o{ PROJECT_BULLETS : contains
    PROFILES ||--o{ DRAFTS : has
    JD_ANALYSIS ||--o{ DRAFTS : "built from"
    DRAFTS ||--o{ RESUMES : "exported as"
    PROFILES ||--o{ RESUMES : has
    RESUMES ||--o{ RESUME_SECTIONS : contains
    RESUMES ||--o{ EXPORT_ARTIFACTS : "files (pdf, docx)"

    DRAFTS {
        string job_title
        string company
        int revision
        int approved_revision
        json content "entries, bullets, included, pinned, suggestions"
        json coverage "labels, evidence, years, related"
    }
    RESUMES {
        string job_title
        string company
        int version "unique per profile, role, company"
        json content_snapshot
        datetime sent_at
    }
    EXPORT_ARTIFACTS {
        string format
        string storage_key
        string checksum "sha256"
        int page_count
    }
```

`AUTH_ATTEMPTS` (hashed email, kind, time) backs sign-in throttling and is not linked to users, so it works for unknown emails too.

## Security and privacy

- Session: random token in an httpOnly, SameSite cookie; only its SHA-256 hash is stored.
- CSRF: state-changing requests from origins outside `ALLOWED_ORIGINS` are rejected.
- Ownership: every query filters by the signed-in user; tests cover cross-account reads, edits, and downloads.
- Untrusted text: resume and JD text is passed to the LLM as data, and lines addressed to AI tools are removed and flagged.
- Limits: daily JD analyses, imports, and drafts per user; failed sign-ins throttled per email; reset emails capped per hour.
- Files: generated files live outside any public directory and are served only after an ownership check and checksum match.
