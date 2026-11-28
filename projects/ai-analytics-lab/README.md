# AI Analytics Lab

Independent prototype combining data profiling, cleaning, BI visualization and LLM-assisted analysis / SQL / Python generation. Uses synthetic sales data for AI requests; uploaded CSV/XLSX data is processed separately. SQL execution is restricted to an in-memory sample database; Python output is never executed. Missing values are reported, not automatically imputed.

## Run locally

```sh
pip install -r requirements.txt
streamlit run app.py
```

Set OPENAI_API_KEY in the server environment for live AI; optionally set OPENAI_MODEL. Never commit credentials. Configure authentication, request quotas and deployment-level rate limits before exposing publicly. No live API or deployment test has been performed. Review generated insights and SQL before relying on them.
