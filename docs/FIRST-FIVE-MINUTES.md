# Your first five minutes in civitas-atlas-42

**The question** · When GDP per person is higher, does income inequality also tend to be higher? Try it with Canada, Australia and the United States. The exercise works on the pinned data in either edition.

### 1 · Count what we know

Choose **Reset demo**. GDP per person is economic output divided by population. The Gini index measures inequality on a scale from 0 to 100. A higher number means more inequality.

Think of a pair as two numbers on the same card. Each card belongs to one country in one year. From 2000 through 2024 there are 25 years × 3 countries = 75 possible cards. **57 have both numbers**. The remaining 18 lack at least one. Switch to the table to check the gaps. A blank or dash means unknown. Never read it as zero.

### 2 · Make the years match

The starting Pearson correlation is **+0.709**. Positive means larger values tend to appear together. Open the date range. Tick **Only years with both values in every country**, then **Apply filters**. Now **27 cards** remain, nine years for all three countries, and the correlation is **+0.530**. The question changed because the sample changed. Combining countries can also hide different directions within each one. Neither result proves a cause.

### 3 · Compare two countries

Reset the demo, then select **Mix & match**. Choose Canada for A and Australia for B. Set both measures to GDP per capita, leave lag at zero and select **Align series**. Read the last shared pair and B minus A. A positive difference means Australia has the higher value that year. Now try Gini for B. Each axis keeps its own units. Subtracting index points from dollars would be meaningless.

### 4 · Follow a lead

Reset and choose **Find patterns**. Try **Ageing & care**. Compare the association in levels with the association in annual changes. If it weakens, two rising trends could explain the original pattern. Open **Inspect annual rows**. Check included years, units, source and omissions. A lag of +1 compares A this year with B next year. Check how many pairs remain. Treat each lead as a question to test.

### 5 · Keep the evidence

In the local studio choose **Add to story**, then **Reports** and **Open story**. Use **Export study** to keep the source references, observations, plan and Python replay together. The saved shortcut belongs to this browser. Copy the exported ZIP to move the evidence.

The web edition has 25 pinned World Bank indicators. It runs in the browser and clears selections on reload. Save, export, live refresh, legal search and local models are unavailable there. Write down the country names, measures, dates, lag, coverage and pair count before leaving.

## Starting the local studio

Extract the source ZIP and open the folder containing run.sh and uv.lock. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.12. The first setup needs internet access for dependencies. The pinned data work offline after setup.

On Linux run `bash run.sh`. On **Windows 11 (untested)** open PowerShell in that folder and run these lines in order.

```powershell
uv sync --frozen --no-dev --python 3.12
.\.venv\Scripts\python.exe -m uvicorn atlas.app:app --host 127.0.0.1 --port 8765 --no-access-log --no-proxy-headers
```

Open http://127.0.0.1:8765/ in your browser. Keep the terminal open while exploring. Press Ctrl+C there to stop. Keep the private studio on this computer.

## Extra investigation · What changed around a law?

In the local edition choose **Event time**. Pick the **Infrastructure Investment and Jobs Act**, enacted on **15 November 2021**. Choose GDP per capita in constant 2015 US dollars. Set United States as the focal country, tick Canada alone, then select 3 years before and 2 after. Click **Compare years**.

Picture two rulers showing GDP per person each year. Subtract Canada’s reading from the US reading. The average distance was $16,008.44 in 2018–20 and $19,305.50 in 2022–23. It widened by **$3,297.06**. We leave 2021 out because that year spans both sides of the date. The gap was already widening beforehand. These numbers cannot tell us what the law caused or when people experienced a change.

Try adding Australia. A year drops out of the comparison if anyone in your group has a blank. Look at the annual evidence and the counts before drawing conclusions. A missing previous year leaves the rebased column blank. Choose **Export applied ZIP** for the observations, source details and replay. If you use **Hypothetical date**, the exercise is a scenario with no official event attached.

## Find an original UK law · Local edition

Open **Law Library**, change **Jurisdiction** to **United Kingdom** and search for **2008 c 27 s 1**. Section 1(1) shows the target as written in 2008. The words “at least 80% lower” belong to that original text. Check later amendments separately before asking what applies today.

Try **carbon** and choose section 4 under **Record**. Open the official link to read the surrounding provision. **Download pinned XML** saves the exact section file used by the app. The SHA-256 shown beside it is its digital fingerprint. A blank search lists all records within the selected filters. No match means the small local collection did not find your terms. It cannot establish that a law does not exist.

## M4 · Try a filter without changing the chart

Open Research copilot in the local studio. Type “Internet users vs youth unemployment UK 2005–2020 lag 0 available pairs”. Choose Preview filters. Check X, Y, GBR, years, lag and coverage. One measure changes X only. Unmentioned fields stay as they were. Choose Run on pinned data to commit. Editing clears the preview.

Try “GDP vs rent Canada”. Rules refuse this because rent is unavailable. Pick measures manually if the wording fails. A one-year range needs lag 0. Rules propose filters only. For evidence on laws use Law Library. Optional configured local inference requires a separate opt-in and can misunderstand filters. Never include secrets.
