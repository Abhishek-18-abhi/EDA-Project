# AI integration update: Gemini + local Ollama + offline tools

This addendum supplements the original EDA project report and PowerPoint. The dataset, preprocessing, analysis charts, notebook outputs, and dashboard modules remain unchanged.

## Updated architecture

```text
User question + current dashboard filters
             |
       Assistant mode
             |
     Gemini (optional cloud)
          | on failure
     Ollama (local, no API key)
          | on failure
     Deterministic offline templates
             |
      Single SELECT validation
             |
      DuckDB / Pandas / statistics
             |
   Computed text, table, PNG chart, SQL export
```

For a direct local query, choose Ollama (local) to start at the local step. Offline analytics starts directly at the deterministic step. The original app's read-only SQL allowlist applies to both language models. LLMs may misunderstand questions, so the executed query and result tables are the authoritative computed values. If a provider's optional explanatory request fails after computation, the calculated results are preserved.

## Installation and configuration

1. Install Ollama for Windows from https://ollama.com/download/windows.
2. Start Ollama and run `ollama pull qwen2.5:3b`. The model is about 1.9 GB.
3. To disable cloud features, set `OLLAMA_NO_CLOUD=1` in your operating system and restart Ollama, following https://docs.ollama.com/faq.
4. Run the project's `run.bat`, then select **Ollama (local)**. Check the connection and send a question.
5. To use Gemini as the primary provider, configure a personal free-tier key in `.env` and select **Gemini AI**. Ollama takes over if Gemini's plan fails or you have no key; offline tools take over if the local plan also fails.

Ollama uses a local loopback HTTP endpoint and no API key. No local model weights are included in this archive. Initial installation and model download require internet access, while local inference can run without internet. Local hardware and storage are required and speed may vary. Gemini free-tier availability and limits can change.

## Viva points

- **Why use two LLMs?** Gemini is optional cloud-based AI; Ollama offers local inference without cloud API fees.
- **What happens if an API is unavailable?** The router tries the next provider, and identifies which provider produced the actual answer.
- **Who performs the calculation?** DuckDB/Pandas, not the language model's memory. The LLM proposes a query. The app validates it and creates the graph from computed data.
- **Can the project work without AI models?** Yes, built-in templates handle supported analytical questions and charts without any API key or model.

Sources: [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs), [local mode FAQ](https://docs.ollama.com/faq), [Qwen model library](https://ollama.com/library/qwen2.5), [Gemini pricing](https://aistudio.google.com/docs/pricing).
