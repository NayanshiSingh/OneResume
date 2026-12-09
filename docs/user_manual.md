# User manual

OneResume keeps your career history in one place and turns it into a tailored resume for each job. It only uses what is in your profile: it can choose, order, and suggest clearer wording, but it never adds skills, numbers, or responsibilities you did not write.

```mermaid
flowchart LR
    A[1. Create account] --> B[2. Build profile<br/>import or type]
    B --> C[3. Paste job description<br/>check requirements]
    C --> D[4. See coverage<br/>create draft]
    D --> E[5. Review draft<br/>hide, pin, edit, accept suggestions]
    E --> F[6. Approve and export<br/>PDF + DOCX]
    F --> G[7. History<br/>compare, restore, mark sent]
```

## 1. Create an account

Open the app and choose **Get access**. Enter your email and a password of at least 8 characters. If you forget it, use **Forgot password** on the sign-in screen; a single-use link is emailed to you and expires after 30 minutes.

![Landing page](images/01-landing.jpg)

## 2. Build your profile

You can start from an existing resume or type everything in.

- **Import resume** (left menu): upload a PDF or DOCX (up to 5 MB). OneResume shows what it read, field by field, and nothing is saved until you press **Apply**. Fix anything marked `CHECK` before applying.
- **Profile**: add, edit, reorder, or remove personal details, education, skills, experience, projects, certifications, achievements, and links. Write dates as `YYYY-MM` (or `Present`).

![Resume import preview](images/02-import.jpg)

The box at the top of the profile page lists **optional checks**: bullets that are vague or very short (with questions to help you rewrite them in your own words), missing contact details, dates that end before they start, an expected graduation month, and skills that no experience or project mentions. None of these block you from creating a draft. Gaps between jobs are never commented on.

![Profile with checks](images/03-profile.jpg)

Tip: store more than fits on one page. OneResume picks the most relevant parts for each job.

## 3. Add a job description

Go to **Job description**, paste the full posting, and press **Analyze**. Check what was found:

- **Role title** and **Company**. Add the company if the posting did not name it; versions are numbered per role and company.
- **Required** and **Nice to have** requirements. Remove anything wrong, add anything missed. Write alternatives as `Python or Java`.

If the posting contains text aimed at AI tools ("ignore previous instructions…"), it is removed and you are told. If it has very little detail, you are asked to paste more.

Press **Confirm requirements**.

![Job description review](images/04-job-description.jpg)

## 4. Check coverage, then create a draft

Each requirement gets a label about the evidence in your profile, not your real ability:

| Label | What it means | What you can do |
|---|---|---|
| Supported | An experience, project, education, certification, or achievement mentions it | Nothing |
| Needs confirmation | Only your skills list mentions it, you only "helped with" it, or a years requirement is met by jobs you should check | Add an example to your profile if it is true |
| Not found | Nothing in your profile mentions it; what was considered is listed | Decide whether to apply anyway; the resume will not claim it |

For "3+ years of …" requirements you see which jobs were counted and the total. Choose a **1 or 2 page** target and press **Create draft**. The draft is built in the background; this usually takes a few seconds.

![Coverage](images/05-coverage.jpg)

## 5. Review the draft

The left side is your resume; the right panel explains it.

- Every bullet starts in **your own wording**. Bullets show **SUPPORTS: …** for the requirements they prove.
- **Suggested wording** appears under a bullet with new words highlighted. Suggestions that add facts are blocked and say why. Press **Accept** for one, or **Accept all safe**.
- Use the eye icon to hide or include, the pin to keep an entry, and the pencil to edit wording for this resume only (your profile is unchanged). **Revert** brings back your profile wording.
- Employer, title, and dates show a lock: suggestions can never change them.
- Left-out entries say why they are not in the draft.
- **Length** shows the page count. If it is too long, the panel suggests the bullets that help least, starting with ones that support no requirement.
- **Only in your skills list** groups skills that nothing else shows, with a link to add an example.

![Draft review](images/06-draft.jpg)

## 6. Approve and export

Press **Approve**. Approval applies to this exact revision: any later edit asks you to approve again. Then press **Export PDF + DOCX**. Both files are read back and checked against what you approved; a format that does not match is not offered.

![Export](images/07-export.jpg)

![Exported PDF](images/08-pdf.jpg)

## 7. History

**My resumes** groups versions by role and company. For each version you can download the files, see **changes since** the previous version, **restore** it as a new draft (history is never overwritten), record the date you **sent** it, or delete it.

![History](images/09-history.jpg)

## Data and privacy

The **Data & AI** page lists exactly what each AI provider receives and when. Without AI keys the app still works in a clearly labelled basic mode. **Delete account** (bottom of the profile page) removes your profile, job descriptions, drafts, and every generated file.

![Data and AI](images/10-data.jpg)

## Troubleshooting

| Problem | What to do |
|---|---|
| "Basic mode" banner | The server has no AI keys; everything works, with exact-word matching and no suggestions |
| Draft stays "queued" | The background worker is not running; with Docker, `docker compose up` starts it |
| "Too many requests" | You reached a daily limit; the message says when you can try again |
| Only DOCX offered | The PDF failed its check; the warning on the export says why |
| No reset email | The server has no `SMTP_HOST`; the link is written to the backend log |
