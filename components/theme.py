
import streamlit as st


def apply_premium_theme():

    st.markdown(
        """
        <style>

        /* ==================================
           PREMIUM ENTERPRISE COLOR SYSTEM
        ================================== */

        :root {
            --primary-bg: #0B1220;
            --secondary-bg: #111B2E;
            --card-bg: #17243A;
            --gold: #D6AE55;
            --gold-light: #F0CF82;
            --text-primary: #F5F7FA;
            --text-secondary: #A7B4C8;
            --border-color: #293951;
        }

        /* ==================================
           MAIN APPLICATION BACKGROUND
        ================================== */

        [data-testid="stAppViewContainer"] {
            background: var(--primary-bg);
            color: var(--text-primary);
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        .main .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1500px;
        }

        /* ==================================
           SIDEBAR
        ================================== */

        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #111B2E 0%,
                #0B1220 100%
            );

            border-right: 1px solid var(--border-color);
        }

        [data-testid="stSidebar"] * {
            color: var(--text-primary);
        }

        /* ==================================
           HEADINGS AND TEXT
        ================================== */

        h1, h2, h3 {
            color: var(--text-primary) !important;
            font-weight: 650 !important;
        }

        p, label {
            color: var(--text-secondary);
        }

        /* ==================================
           METRIC CARDS
        ================================== */

        [data-testid="stMetric"] {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 14px;
            padding: 18px;
        }

        [data-testid="stMetricLabel"] {
            color: var(--text-secondary);
        }

        [data-testid="stMetricValue"] {
            color: var(--gold-light);
            font-weight: 700;
        }

        /* ==================================
           BUTTONS
        ================================== */

        .stButton > button {
            background: var(--gold);
            color: #111827;
            border: none;
            border-radius: 9px;
            font-weight: 650;
            padding: 0.55rem 1rem;
            transition: 0.2s ease;
        }

        .stButton > button:hover {
            background: var(--gold-light);
            color: #111827;
            border: none;
        }

        /* ==================================
           INPUT FIELDS
        ================================== */

        [data-baseweb="input"],
        [data-baseweb="select"],
        [data-baseweb="textarea"] {
            background: var(--card-bg);
            border-radius: 8px;
        }

        /* ==================================
           DATA TABLES
        ================================== */

        [data-testid="stDataFrame"],
        [data-testid="stTable"] {
            border: 1px solid var(--border-color);
            border-radius: 10px;
        }

        /* ==================================
           CONTAINERS AND CARDS
        ================================== */

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--card-bg);
            border-color: var(--border-color);
            border-radius: 14px;
        }

        /* ==================================
           DIVIDERS
        ================================== */

        hr {
            border-color: var(--border-color);
        }

        </style>
        """,
        unsafe_allow_html=True
    )
