
import streamlit as st
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime


# -----------------------------------
# PAGE CONFIGURATION
# -----------------------------------

st.set_page_config(
    page_title="AI News Intelligence",
    page_icon="🤖",
    layout="wide"
)


# -----------------------------------
# DARK THEME
# -----------------------------------

st.markdown("""
<style>

/* Main dashboard background */
.stApp {
    background-color: #0E1117;
    color: #F8FAFC;
}

/* Standard text */
.stApp p,
.stApp label {
    color: #E2E8F0;
}

/* Headings */
.stApp h1,
.stApp h2,
.stApp h3 {
    color: #FFFFFF;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: #1B2333;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #303B50;
}

/* Metric values */
[data-testid="stMetricValue"] {
    color: #60A5FA;
}

/* Metric labels */
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: #CBD5E1 !important;
}

/* Dropdown */
div[data-baseweb="select"] > div {
    background-color: #1B2333 !important;
    border: 1px solid #475569 !important;
    color: #FFFFFF !important;
}

div[data-baseweb="select"] span {
    color: #FFFFFF !important;
}

/* Dropdown menu options */
div[role="listbox"] {
    background-color: #1B2333 !important;
}

div[role="option"] {
    background-color: #1B2333 !important;
    color: #FFFFFF !important;
}

div[role="option"]:hover {
    background-color: #334155 !important;
}

/* Search input */
div[data-testid="stTextInput"] input {
    background-color: #1B2333 !important;
    color: #FFFFFF !important;
    border: 1px solid #475569 !important;
}

div[data-testid="stTextInput"] input::placeholder {
    color: #94A3B8 !important;
}

/* Widget labels */
div[data-testid="stWidgetLabel"] p {
    color: #E2E8F0 !important;
}

/* Buttons */
.stButton button,
.stDownloadButton button {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border: 1px solid #3B82F6 !important;
    border-radius: 8px;
    font-weight: 600;
}

.stButton button *,
.stDownloadButton button * {
    color: #FFFFFF !important;
}

/* Button hover */
.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #1D4ED8 !important;
    border-color: #60A5FA !important;
}

/* Article cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: #334155;
}

/* Links */
.stApp a {
    color: #60A5FA;
}

/* Captions */
[data-testid="stCaptionContainer"] p {
    color: #94A3B8 !important;
}

/* Dividers */
hr {
    border-color: #334155;
}

</style>
""", unsafe_allow_html=True)


# -----------------------------------
# FILE LOCATIONS
# -----------------------------------

folder = Path(__file__).parent

data_file = folder / "news.json"
report_file = folder / "daily_report.txt"
main_file = folder / "main.py"


# -----------------------------------
# HEADER
# -----------------------------------

st.title("🤖 AI News Intelligence")

st.caption("Automated AI News Collection & Analysis")

st.write(
    "Powered by Python, OpenAI, TechCrunch, "
    "YouTube, and Hacker News"
)

st.divider()


# -----------------------------------
# AI AGENT CONTROL CENTER
# -----------------------------------

st.subheader("AI Agent Control Center")

st.write(
    "Collect the latest AI news and generate "
    "a new intelligence report."
)

if st.button("🔄 Run AI News Agent", type="primary"):

    if not main_file.exists():

        st.error("main.py was not found.")

    else:

        with st.spinner(
            "Collecting news and generating your report..."
        ):

            try:

                result = subprocess.run(
                    [
                        sys.executable,
                        "-X",
                        "utf8",
                        str(main_file)
                    ],
                    cwd=folder,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=180
                )

                if result.returncode == 0:

                    st.success(
                        "AI News Agent completed successfully!"
                    )

                    st.rerun()

                else:

                    st.error(
                        "The AI agent encountered an error."
                    )

                    st.code(result.stderr)

            except subprocess.TimeoutExpired:

                st.error(
                    "The agent took longer than 3 minutes."
                )

            except Exception as error:

                st.error(
                    f"Error running agent: {error}"
                )


# -----------------------------------
# LOAD THE SAVED NEWS AND REPORT
# -----------------------------------

if not data_file.exists():
    st.warning("No news data found. Run the agent first.")
    st.stop()

try:
    with data_file.open(encoding="utf-8") as file:
        saved_run = json.load(file)

    # Older runs stored an article list and a separate text report.
    if isinstance(saved_run, list):
        news = saved_run
        report = None
        last_updated = None
        try:
            report = report_file.read_text(encoding="utf-8")
            last_updated = datetime.fromtimestamp(report_file.stat().st_mtime)
        except FileNotFoundError:
            pass
    else:
        news = saved_run["news"]
        report = saved_run["report"]
        last_updated = datetime.fromisoformat(saved_run["updated_at"]).astimezone()
        for warning in saved_run.get("warnings", []):
            st.warning(warning)

except (OSError, ValueError, KeyError, TypeError) as error:
    st.error(f"Could not load the saved run: {error}")
    st.stop()


# -----------------------------------
# COUNT NEWS SOURCES
# -----------------------------------

source_counts = {}

for article in news:

    source = article.get("source", "Unknown")

    if source not in source_counts:
        source_counts[source] = 0

    source_counts[source] += 1


# -----------------------------------
# DASHBOARD OVERVIEW
# -----------------------------------

st.subheader("Dashboard Overview")

metric_columns = st.columns(
    len(source_counts) + 1
)

metric_columns[0].metric(
    "Total News Items",
    len(news)
)

index = 1

for source in source_counts:

    metric_columns[index].metric(
        source,
        source_counts[source]
    )

    index += 1

st.divider()


# -----------------------------------
# NEWS SOURCE BREAKDOWN
# -----------------------------------

st.subheader("News Source Breakdown")

total = len(news)

if total > 0:

    for source in source_counts:

        count = source_counts[source]

        percentage = count / total

        st.write(
            f"{source}: {count} items "
            f"({percentage * 100:.0f}%)"
        )

        st.progress(percentage)

else:

    st.info("No news items collected yet.")

st.divider()


# -----------------------------------
# AI DAILY INTELLIGENCE REPORT
# -----------------------------------

st.subheader("🧠 AI Daily Intelligence Report")

if report is not None:
    if last_updated is not None:
        st.caption("Last Updated: " + last_updated.strftime("%B %d, %Y at %I:%M %p"))

    st.markdown(report)

    st.download_button(
        label="📥 Download Daily Report",
        data=report,
        file_name="AI_Daily_News_Report.txt",
        mime="text/plain"
    )

else:

    st.info(
        "No AI report available. "
        "Run the agent to generate one."
    )

st.divider()


# -----------------------------------
# EXPLORE LATEST AI NEWS
# -----------------------------------

st.subheader("📰 Explore Latest AI News")

source_options = ["All"]

for source in source_counts:
    source_options.append(source)

source_filter = st.selectbox(
    "Filter by source",
    source_options
)

search = st.text_input(
    "Search articles",
    placeholder="Search AI news headlines..."
)


# -----------------------------------
# FILTER ARTICLES
# -----------------------------------

filtered_news = []

for article in news:

    source = article.get("source", "")

    title = article.get("title", "")

    if source_filter != "All":

        if source != source_filter:
            continue

    if search.lower() not in title.lower():
        continue

    filtered_news.append(article)


st.caption(
    f"Showing {len(filtered_news)} "
    f"of {len(news)} news items"
)


# -----------------------------------
# DISPLAY NEWS ARTICLES
# -----------------------------------

for article in filtered_news:

    title = article.get(
        "title",
        "Untitled"
    )

    source = article.get(
        "source",
        "Unknown"
    )

    description = article.get(
        "description",
        article.get("summary", "")
    )

    url = article.get(
        "url",
        article.get("link", "")
    )

    published = article.get(
        "published",
        ""
    )

    with st.container(border=True):

        st.markdown(f"### {title}")

        st.caption(f"Source: {source}")

        if published:
            st.caption(f"Published: {published}")

        if description:
            st.write(str(description)[:400])

        if url:
            st.link_button(
                "Read Original Source",
                url
            )


# -----------------------------------
# FOOTER
# -----------------------------------

st.divider()

st.caption(
    "AI News Intelligence | Automated Research Agent"
)

st.caption(
    "Built with Python, Streamlit, OpenAI, "
    "YouTube API, TechCrunch RSS, and Hacker News API"
)
