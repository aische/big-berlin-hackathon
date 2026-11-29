# Scope

Demonstrate a small generative model learning industrial component QA through Distil Labs. Input: a factory support-ticket wrapper, one technical excerpt, a question, and five shuffled choices. Output: all correct choice letters in sorted order, comma-separated. Published benchmark labels define measured correctness; they are not independently certified engineering truth.

The chosen base is Qwen3-4B-Instruct-2507, shared with the Industrial-Instruction paper and supported by Distil. Train directly on Distil with QLoRA, two epochs, rank 64, batch 4 × accumulation 4, learning rate 2e-4. Thinking is disabled; completion cap 64 tokens. Teacher/judge configuration follows the event instruction, zai.glm-5.3-low-thinking; generation is disabled because the user explicitly requested a public dataset.

Common inputs: sensor operation, component specifications, compressor maintenance, technical tables and warnings. Answers include both single and multiple choices. Scope excludes live machine control, real-time sensor-stream diagnosis, images, free-text rationales, safe maintenance recommendations, and open-world questions without options.

User authorization: “lets go”; budget “Up to 30-40”; same supported base is acceptable; hackathon speed and automation take priority. Existing authorization covers routine scope/config choices and public-data upload. No new gate is inferred from the installed skill. Laptop memory has not been confirmed; deployment is deferred until after the verdict.

The user asks for concrete samples alongside decisions. Show training/development samples, mutation mappings and scoring examples during progress. Do not tune against final test results.
