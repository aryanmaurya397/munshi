# Munshi

Type what you are launching and what you can spend. Munshi writes a one-page plan: which creators to back, how many posts, what it costs, and how many views to expect, always as a range. Push back in plain words and the plan changes.

A prototype for EnCode (Udgam '27, IIT Guwahati), problem "Spend It Right".

## How it works
1. **Influencer Intel:** LightGBM models trained on real posts guess low, middle and high views.
2. **Trend Scout:** forecasts which topics will grow faster. It only decides which posts go first.
3. **Campaign Auditor:** marks unusual numbers as something to check, never as an accusation.
4. **Planner:** plain Python that picks creators and posts within the budget.
5. **Language model (optional):** reads the request and words the memo. Numbers it makes up are rejected. Without keys, rules and templates do this job.

## Results
"Today" in the app is 1 July 2019. Tested on 110,967 later posts by 15,170 creators.

| Check | Result |
|---|---|
| Typical guess is off by | 1.87 times (recent average 2.44, middle recent post 1.95) |
| Real views inside the 80% range | 78% |
| Same 300 posts guessed by Gemini 3.5 Flash-Lite and 3.5 Flash | Off by 1.95 and 2.06 times, ours 1.78. Their 80% ranges held 43% and 64% of results, ours 78% |
| Plan against most-followed creators, same budget | 3.16 times the views (2.17 to 5.25 across five price settings) |
| Plan against a simple recent-average planner | 1.03 times the views |

**Limits**
- Prices are simulated.
- View counts were recorded once, in late 2019, so older posts include some later views. A strict model without them is off by 2.50 times. Its plans get 2.67 times the views of the most-followed creators, but 0.88 times those of the recent-average planner, which does use the later counts.
- The topic forecast did not beat "no change" in the final test.
- The language model comparison uses 300 posts and two free Gemini models. Larger models did not answer in time.
- Results are for ordinary posts, not paid ones. There is no data on viewers' country or age.

## Run it
```
python -m venv .venv && .venv/bin/pip install -r requirements.txt uvicorn httpx
(cd web && npm install && npm run build)
.venv/bin/python -m uvicorn api.local:app --port 8011
```
Open http://localhost:8011. To use a language model, copy `.env.example` to `.env` and add a key.

The online copy starts from `server.py` with the settings in `vercel.json`.

Tests: `.venv/bin/pip install pytest`, then `.venv/bin/python -m pytest tests`

## Rebuild the data
Needs about 3 GB of disk.
```
.venv/bin/pip install -r requirements-pipeline.txt
python=.venv/bin/python
$python -m pipeline.download
$python -m pipeline.sample posts && $python -m pipeline.sample weekly
$python -m pipeline.features && $python -m pipeline.train
$python -m pipeline.export && $python -m pipeline.evaluate
$python -m pipeline.llm_guess      # optional, needs GEMINI_API_KEY in the environment
```

The export and evaluation steps give identical files on every run.

## Report
`report/Munshi-report.pdf`. Rebuild it with `python -m report.make`, then `node report/pdf.cjs <playwright-core path> <chrome path>`.

## Data
[YouNiverse](https://zenodo.org/records/4650046) (Ribeiro and West, CC BY 4.0). We used a random part with 20,365 of its 136,470 channels. Creators appear only as codes. Raw data and the code list stay out of this repository.
