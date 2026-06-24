BANK_THEME_CSS = """
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0 0.5rem 0;
        border-bottom: 2px solid #1a5276;
        margin-bottom: 1rem;
    }
    .main-header h1 {
        color: #1a5276;
        font-size: 2rem;
        margin-bottom: 0.25rem;
    }
    .main-header p {
        color: #566573;
        font-size: 0.95rem;
    }
    .stChatMessage {
        border-radius: 12px;
        padding: 0.5rem;
    }
    div[data-testid="stSidebar"] {
        background-color: #f4f6f7;
    }
    .status-badge {
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .status-ok { background: #d5f5e3; color: #1e8449; }
    .status-pending { background: #fdebd0; color: #b7950b; }
    .processing-indicator {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        color: #566573;
        font-size: 0.95rem;
    }
    .processing-dots span {
        animation: blink 1.4s infinite both;
        font-size: 1.5rem;
        line-height: 1;
    }
    .processing-dots span:nth-child(2) { animation-delay: 0.2s; }
    .processing-dots span:nth-child(3) { animation-delay: 0.4s; }
    @keyframes blink {
        0%, 80%, 100% { opacity: 0.2; }
        40% { opacity: 1; }
    }
    .grounded-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafb 100%);
        border: 1px solid #d4e6f1;
        border-left: 4px solid #1a5276;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin: 0.75rem 0 0.25rem 0;
        box-shadow: 0 2px 8px rgba(26, 82, 118, 0.08);
    }
    .grounded-card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.5rem;
    }
    .grounded-card-title {
        color: #1a5276;
        font-weight: 700;
        font-size: 1rem;
        margin: 0;
    }
    .grounded-badge {
        font-size: 0.7rem;
        font-weight: 600;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .badge-verified { background: #d5f5e3; color: #1e8449; }
    .badge-success { background: #d5f5e3; color: #1e8449; }
    .badge-warning { background: #fdebd0; color: #b7950b; }
    .badge-info { background: #d6eaf8; color: #1a5276; }
    .badge-muted { background: #eaecee; color: #566573; }
    .grounded-destaque {
        font-size: 1.5rem;
        font-weight: 700;
        color: #154360;
        margin: 0.25rem 0 0.75rem 0;
    }
    .grounded-row {
        display: flex;
        justify-content: space-between;
        padding: 0.35rem 0;
        border-bottom: 1px solid #ebf5fb;
        font-size: 0.9rem;
    }
    .grounded-row:last-child { border-bottom: none; }
    .grounded-label { color: #566573; }
    .grounded-value { color: #1c2833; font-weight: 600; }
    .grounded-ref {
        margin-top: 0.5rem;
        font-size: 0.75rem;
        color: #85929e;
    }
</style>
"""
