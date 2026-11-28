import os, json, sqlite3
import pandas as pd
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="AI Analytics Lab", layout="wide")
st.title("AI Analytics Lab")
st.caption("Independent portfolio demo • Synthetic sample data • Do not upload confidential data")
sample = pd.DataFrame({"month":["2026-01","2026-01","2026-02","2026-02","2026-03","2026-03"],"region":["North","South"]*3,"product":["A","B"]*3,"revenue":[1200,900,1400,800,1100,1600]})
upload = st.file_uploader("Optional CSV or Excel (processed in session)", type=["csv","xlsx"])
try:
    if upload and upload.size > 5_000_000:
        st.error("Maximum file size is 5 MB"); st.stop()
    df = (pd.read_csv(upload) if upload.name.lower().endswith(".csv") else pd.read_excel(upload)) if upload else sample
    if df.empty or len(df)>50000 or len(df.columns)>100:
        st.error("Use 1–50,000 rows and at most 100 columns."); st.stop()
except Exception:
    st.error("Unable to read file."); st.stop()
st.dataframe(df.head(100))
a,b,c = st.columns(3)
a.metric("Rows",len(df)); b.metric("Missing cells",int(df.isna().sum().sum())); c.metric("Duplicate rows",int(df.duplicated().sum()))
quality = pd.DataFrame({"missing":df.isna().sum(),"type":df.dtypes.astype(str),"unique":df.nunique()})
st.subheader("Data quality and cleaning")
st.dataframe(quality)
clean = df.drop_duplicates().copy()
for col in clean.select_dtypes(include=["object","string"]):
    clean[col] = clean[col].map(lambda v: v.strip() if isinstance(v,str) else v)
clean = clean.drop_duplicates()
st.download_button("Export cleaned CSV (trimmed text and duplicates removed)",clean.to_csv(index=False),"cleaned.csv")
st.download_button("Export quality report",quality.to_csv(),"quality.csv")
st.subheader("Business intelligence")
nums = list(df.select_dtypes(include="number").columns)
if nums:
    metric = st.selectbox("Metric",nums)
    group = st.selectbox("Group by",list(df.columns))
    filtered = df
    values = df[group].dropna().unique().tolist()
    if len(values)<=100:
        selected = st.multiselect("Filter groups",values,default=values)
        filtered = df[df[group].isin(selected)]
    totals = filtered.groupby(group,dropna=False)[metric].sum()
    st.metric("Total",float(filtered[metric].sum()))
    st.bar_chart(totals)
    if filtered[metric].std()>0:
        st.write("Potential outliers (more than 2 standard deviations from mean)")
        st.dataframe(filtered[(filtered[metric]-filtered[metric].mean()).abs()>2*filtered[metric].std()].head(50))
st.subheader("Ask your data / SQL assistant")
st.caption("AI receives only the built-in synthetic dataset. Uploaded files remain outside the AI request.")
question = st.text_area("Question about sample sales", "Which region has the highest total revenue?",max_chars=500)
mode = st.radio("Output",["Business insights","SQL","Python"])
if st.button("Generate AI response"):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        st.warning("Set OPENAI_API_KEY on the server to enable live AI.")
    else:
        try:
            client = OpenAI(api_key=key,timeout=20,max_retries=0)
            response = client.chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),messages=[{"role":"system","content":"You are a data analyst. Use only the supplied synthetic sales records. Distinguish observations from hypotheses. For SQL output return only a SQLite SELECT query against sales(month, region, product, revenue), no markdown. For Python provide code as text only. Never claim causal findings from aggregates."},{"role":"user","content":json.dumps({"mode":mode,"question":question,"sample":sample.to_dict("records")})}],max_tokens=500)
            answer = response.choices[0].message.content or ""
            st.session_state["answer"] = answer
            st.session_state["mode"] = mode
        except Exception:
            st.error("AI request failed. Check server configuration.")
if "answer" in st.session_state:
    answer = st.session_state["answer"]
    st.code(answer) if st.session_state["mode"] in ["SQL","Python"] else st.write(answer)
    st.download_button("Download AI report",answer,"ai-report.txt")
    if st.session_state["mode"]=="SQL" and st.button("Run read-only SQL on sample"):
        con = sqlite3.connect(":memory:")
        sample.to_sql("sales",con,index=False)
        con.execute("PRAGMA query_only=ON")
        allowed = {sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION}
        con.set_authorizer(lambda action,a,b,c,d: sqlite3.SQLITE_OK if action in allowed and (action!=sqlite3.SQLITE_READ or a=="sales") else sqlite3.SQLITE_DENY)
        steps = [0]
        def limit():
            steps[0]+=1
            return int(steps[0]>100)
        con.set_progress_handler(limit,1000)
        try:
            cur = con.execute(answer)
            st.dataframe(pd.DataFrame(cur.fetchmany(100),columns=[x[0] for x in cur.description]))
        except Exception:
            st.error("Query rejected or invalid.")
        finally:
            con.close()
