# Phase 4.14–4.15 development candidate

Set TAVILY_API_KEY securely in the backend process environment and JARVIS_INTERNET_ENABLED=1 to opt in. Use a free account with paid overages disabled. The existing Block cloud requests control must be unchecked. This sends the current query to Tavily; conversation history is not sent to Tavily. Do not include secrets in search queries.

Explicit web, score, weather and news keywords trigger a bounded read-only search after the approval gate. The fixed HTTPS endpoint uses no redirects. Source excerpts are displayed without model synthesis. A daily process-local limit of 25 requests resets on restart and is not a billing guarantee.

Sports and weather are search-backed previews, not structured live feeds. Retrieval timestamps are not event timestamps. Proper-name preservation is a prompt instruction, not verified entity resolution. Bengali recognition, multilingual TTS, dedicated feeds, stronger consent UX, mocked transport tests and end-to-end verification remain release gates. Do not merge until verified. Backend remains loopback development only.
