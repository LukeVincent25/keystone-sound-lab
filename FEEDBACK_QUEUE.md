# Keystone Sound Lab — Feedback Queue

This pull request is a permanent **feedback inbox**. Please keep it open; it is not meant to be merged.

Comments posted on this PR carry Luke's song ratings, vibe tags and recorded change prompts
from the Keystone Sound Lab site (https://lukevincent25.github.io/keystone-sound-lab/).

Each comment starts with a Markdown summary and ends with a machine-readable JSON block
(`keystone-feedback` payload: scope `song` or `batch`, per-track rating, tags, prompt, timestamps).

**Comments on this PR trigger Grok Bot's live Keystone Sound Lab update pipeline:**
Grok Bot reads the feedback, updates the noted songs, and generates new songs in the styles
Luke rated highest, then publishes the updated catalog to GitHub Pages.

No tokens or secrets belong in this file or in the site source.
