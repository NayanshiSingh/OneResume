# Test plan and test cases

## Strategy

Testing is layered so each risk is checked at the cheapest level that can catch it, and nothing in the routine suite calls a paid or rate-limited API.

```mermaid
flowchart TB
    U["Unit tests (pytest, vitest)<br/>pure functions: token matching, claim checks,<br/>dates, years counting, scoring, diff"] --> I
    I["API / integration tests (pytest + FastAPI TestClient)<br/>real routers, services, SQLite DB, real PDF/DOCX rendering;<br/>LLM and Pinecone replaced by deterministic fakes"] --> M
    M["Migration test<br/>Alembic upgrade builds exactly the model schema; downgrade works"] --> E
    E["Evaluation harness (run_eval)<br/>35 persona × job tasks scored against a reviewed answer key;<br/>offline in CI, live on demand"] --> S
    S["System smoke test (scripts/smoke_test.py)<br/>full journey against the Docker stack through the web proxy"]
```

| Risk (from the product plan) | Where it is tested |
|---|---|
| Access to another account's data or files | `test_ownership.py`, `test_versions.py::test_versions_are_private`, `test_jobs.py::test_jobs_are_private` |
| Fabricated tools, numbers, or stronger responsibility in suggestions | `test_rewrites.py` (claim checks, second check), evaluation `factuality_violations` |
| Wrong evidence labels (Java vs JavaScript, C vs C#, hedged wording) | `test_evidence_service.py`, evaluation `label_agreement` |
| Supported requirements dropped from the draft | `test_drafts.py::test_only_proof_of_a_requirement_survives_a_full_page`, evaluation `must_include_found` |
| Exported files not matching the approved revision | `test_versions.py` (read-back, damaged files), `test_exports.py`, evaluation `exports_with_both_formats` |
| Provider outages, retries, duplicate submissions | `test_jobs.py`, `test_llm_client.py`, `test_rewrites.py::test_rewrite_failure_keeps_wording_and_warns` |
| Abuse and cost | `test_limits.py` |

## Tools

| Tool | Use |
|---|---|
| pytest, pytest-cov | Backend unit and API tests, coverage |
| FastAPI TestClient + in-memory SQLite | API tests with real routing, validation, and persistence |
| WeasyPrint, pypdf, python-docx | Real PDF/DOCX rendering and read-back inside tests |
| Deterministic fakes (`tests/conftest.py`) | Bag-of-words embeddings and patched LLM calls, so tests never reach Pinecone or an LLM |
| ruff | Python lint |
| vitest | Frontend unit tests |
| ESLint, TypeScript compiler | Frontend lint and type checks |
| Alembic `compare_metadata` | Migration vs model drift |
| Docker Compose + `scripts/smoke_test.py` | System test of the packaged stack |
| GitHub Actions | Runs all of the above on every pull request |

## How to run

```bash
cd backend && ruff check app tests evaluation migrations && pytest --cov=app
python -m evaluation.run_eval --offline        # or without --offline for a live run
cd frontend && npm run lint && npx tsc --noEmit && npm test && npm run build
docker compose up --build -d --wait && python3 scripts/smoke_test.py
```

## Test cases

Each case maps to an automated test. Status is from the latest CI run on `main`.

| ID | Description | Input | Expected output | Test | Status |
|---|---|---|---|---|---|
| TC01 | Register creates a session and a profile | New email and password | 201, httpOnly cookie, empty profile | `test_auth.py::test_register_signs_in_and_creates_profile` | Pass |
| TC02 | Passwords are hashed | Register | Stored hash is Argon2, not the password | `test_auth.py::test_password_is_stored_hashed` | Pass |
| TC03 | Sign-in errors do not reveal accounts | Wrong password; unknown email | Same 401 message for both | `test_auth.py::test_wrong_password_and_unknown_email_look_the_same` | Pass |
| TC04 | Password reset works once and signs out everywhere | Reset link used twice | First 204 and old sessions ended; second 400 | `test_auth.py::test_reset_token_works_once`, `test_reset_changes_password_and_signs_out_everywhere` | Pass |
| TC05 | Reset email goes through SMTP | `SMTP_HOST` set | STARTTLS, login, message with link | `test_mailer.py::test_smtp_send_uses_starttls_and_login` | Pass |
| TC06 | Mail failure does not reveal the account | SMTP refuses recipient | 202, error logged without the token | `test_mailer.py::test_reset_request_hides_a_mail_server_failure` | Pass |
| TC07 | Cross-site writes are refused | POST with foreign `Origin` | 403 | `test_auth.py::test_write_from_foreign_origin_rejected` | Pass |
| TC08 | Users cannot read or download others' resumes | User B requests user A's resume | 404 for read, download, delete | `test_ownership.py::test_cannot_read_download_or_delete_another_users_resume` | Pass |
| TC09 | Daily limits are per user | More JD analyses than the daily limit | 429 with `Retry-After`; other users unaffected | `test_limits.py::test_jd_analysis_limit`, `test_limits_are_per_user` | Pass |
| TC10 | Failed sign-ins are throttled | Repeated wrong passwords past the limit | Correct password also blocked until the window ends | `test_limits.py::test_too_many_failures_block_even_the_right_password` | Pass |
| TC11 | Resume import previews before saving | Upload DOCX | Preview returned, nothing saved until apply | `test_import.py::test_upload_previews_without_saving_then_apply_saves` | Pass |
| TC12 | Import keeps bullet wording exactly | Resume bullets | Same text in the preview | `test_import.py::test_bullet_wording_is_copied_exactly` | Pass |
| TC13 | Unreadable or huge uploads are rejected | A file that isn't readable PDF/DOCX; a file over 5 MB | Rejected with a clear message | `test_import.py::test_unreadable_files_rejected`, `test_too_large_rejected` | Pass |
| TC14 | Date checks flag impossible dates, never gaps | End before start; 5-year gap | Warning for the first; nothing for the gap | `test_profile_checks.py::test_experience_ending_before_it_starts_is_a_warning`, `test_gaps_between_jobs_are_never_mentioned` | Pass |
| TC15 | Vague bullets get questions, not rewrites | "Worked on various backend stuff" | Info check with three questions | `test_profile_checks.py::test_vague_and_short_bullets_get_questions` | Pass |
| TC16 | Instructions aimed at AI are removed | JD with "ignore all previous instructions" | Text removed before the LLM; warning shown | `test_jd_analyzer.py::test_injected_instructions_are_ignored_and_reported` | Pass |
| TC17 | Java never matches JavaScript | JD needs Java; profile has JavaScript | Not found | `test_evidence_service.py::test_javascript_never_supports_java` | Pass |
| TC18 | Skills list alone is not proof | Skill listed, no entry uses it | Needs confirmation | `test_evidence_service.py::test_skills_list_alone_needs_confirmation` | Pass |
| TC19 | Hedged wording lowers the label | "Helped the team with Kubernetes" | Needs confirmation | `test_evidence_service.py::test_hedged_evidence_needs_confirmation` | Pass |
| TC20 | Years counted from relevant jobs only | Ops job 7 y + software job 1.5 y; "2-5 years software engineering" | Only the software job counted; not found | `test_experience_years.py::test_only_entries_about_the_requirement_are_counted` | Pass |
| TC21 | Overlapping jobs counted once | Two overlapping jobs | Union of months | `test_experience_years.py::test_overlapping_jobs_are_counted_once` | Pass |
| TC22 | Related evidence needs a shared word | "Kubernetes" and "CI/CD" with an AWS ECS bullet and a "CI pipelines" bullet (embeddings on) | Kubernetes lists nothing; CI/CD lists the CI pipelines bullet | `test_drafts.py::test_related_evidence_needs_a_shared_word_even_with_embeddings_on` | Pass |
| TC23 | Draft jobs are idempotent | Same idempotency key twice | Same job returned, one draft | `test_jobs.py::test_same_idempotency_key_returns_the_same_job` | Pass |
| TC24 | Crashed worker's job is picked up again | Job running past the stale limit | Reclaimed and completed | `test_jobs.py::test_job_abandoned_by_a_crashed_worker_is_picked_up_again` | Pass |
| TC25 | Drafts keep the user's wording | Build a draft | Bullet text equals profile text | `test_drafts.py::TestBuilding::test_uses_original_wording` | Pass |
| TC26 | Proof for each supported requirement survives a full page | Many bullets, one page | Proof bullets included | `test_drafts.py::test_only_proof_of_a_requirement_survives_a_full_page` | Pass |
| TC27 | Suggestions adding tools or stronger verbs are blocked | "Helped deploy" → "Led deployment" | Blocked with the rule named | `test_rewrites.py::test_claim_checks` | Pass |
| TC28 | Blocked suggestions cannot be accepted | Accept a blocked suggestion | 400 | `test_rewrites.py::test_blocked_suggestion_cannot_be_accepted` | Pass |
| TC29 | Edits clear approval | Approve, then edit | Status back to draft; export refused | `test_drafts.py::test_edit_marks_user_supplied_and_clears_approval`, `test_export_requires_approval_of_current_revision` | Pass |
| TC30 | Exports are checked before they are offered | PDF renderer loses a bullet | That format not offered; warning recorded | `test_versions.py::test_file_that_loses_content_is_not_offered` | Pass |
| TC31 | Downloads are the right file type | Download PDF and DOCX | `%PDF` and DOCX zip with the right content type | `test_exports.py::test_pdf_download_is_a_real_pdf`, `test_docx_download_has_docx_type_and_content` | Pass |
| TC32 | Versions numbered per role and company | Acme, Beta, Acme exports | v1, v1, v2 | `test_versions.py::TestCompanies::test_versions_are_numbered_per_role_and_company` | Pass |
| TC33 | Restore creates a new draft | Restore version 1 | New draft with v1 content; history untouched | `test_versions.py::test_restore_creates_a_new_draft_with_the_old_content` | Pass |
| TC34 | Migrations match the models | `alembic upgrade head` on an empty DB | No schema drift; downgrade succeeds | `test_migrations.py::test_migrations_match_models` | Pass |
| TC35 | Suggestion diff highlights only new words | "Built REST APIs" → "Built and tested REST APIs" | "and", "tested" marked | `frontend/src/lib/diff.test.ts` | Pass |
| TC36 | API errors reach the UI as readable messages | 409 / 422 responses | Detail text shown | `frontend/src/lib/api.test.ts` | Pass |
| TC37 | Packaged stack works end to end | `docker compose up`, smoke test | Draft by worker, PDF and DOCX downloaded | CI job `docker` (`scripts/smoke_test.py`) | Pass |

## Coverage

Backend line coverage is reported by `pytest --cov=app` in CI (97% at the time of writing). The uncovered lines are mostly the worker's polling loop (exercised by the Docker smoke test instead) and provider client setup that only runs with real keys.
