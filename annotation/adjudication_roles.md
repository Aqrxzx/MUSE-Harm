# Adjudication prompt files

The adjacent `.txt` files are the archived prompt templates for evaluation and multi-agent adjudication. They are templates only: no API client, credential, model endpoint, or private dataset is bundled. Users must supply authorized inputs and configure any model access in their own environment. Prompt templates do not constitute a license to redistribute source images or third-party posts.

See `adjudicate.py` for a provider-neutral single-round implementation.
It calls the lenient advocate and the strict advocate, then supplies both
arguments to a judge. Alternating their order in the judge message
counterbalances presentation. The caller supplies `invoke(role, system,
user, image=...)`, which returns JSON response text. A text-only call passes
no image, and an image-only call passes no caption. Use the archived
`evaluation_*.txt` prompts for direct benchmark scoring. The portable wrapper
does not include hosted API settings, retries, or image encoding.
