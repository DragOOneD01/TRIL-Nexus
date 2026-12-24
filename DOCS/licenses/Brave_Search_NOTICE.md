# Brave Search Optional Provider Notice

Historical NEXUS-047 introduced an optional Brave Search provider:

- `nexus047_brave_search.py` implements the provider call;
- `nexus047_chat.py` and `nexus047r1_chat.py` … `nexus047r5_chat.py` are its
  chat revisions;
- later modules (`nexus048*`–`nexus055*`, `nexus065_skill_acquisition.py`,
  `nexus071*` callers) reuse the optional provider.

## Key and runtime policy

- **No Brave API key is stored in this repository.**
- `nexus047_brave_search.py` reads the token only from the environment variable
  `BRAVE_API_KEY`; if it is unset, the provider returns no results and fails
  closed.
- The optional provider contacts the Brave Web Search API only when explicitly
  called and an environment key is configured. The current NEXUS-116R2R1 audit
  and compact translator experiments have `teacher_calls = 0` and do not call
  Brave.
- Users who enable the provider are responsible for obtaining their own Brave
  Search API subscription and complying with Brave's API terms and usage
  limits. No Brave affiliation, sponsorship or service guarantee is implied.
- Project-authored provider code is licensed under AGPL-3.0-only like the rest
  of TRIL-Nexus; third-party names/endpoints/terms remain those of Brave.
