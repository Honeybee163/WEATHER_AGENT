### LLM fault injection (offline, reproducible)

Fake LLM client, one scenario per row, both agents. `valid alerts` = every alert has texts for the general public, sensitive groups and outdoor workers; `valid report` = the news-style report has all four sections. The main model is tried first, then the backup models, then the template.

| scenario                                          | alert texts by   | report by   |   LLM calls |   failed calls | valid alerts   | valid report   |
|:--------------------------------------------------|:-----------------|:------------|------------:|---------------:|:---------------|:---------------|
| LLM healthy                                       | llm              | llm         |           2 |              0 | True           | True           |
| Main model overloaded (503), backup model answers | llm              | llm         |           4 |              2 | True           | True           |
| Rate limit (429) on every model                   | template         | template    |           6 |              6 | True           | True           |
| Timeout on every model                            | template         | template    |           6 |              6 | True           | True           |
| Answer is not JSON / has no sections              | template         | template    |           6 |              6 | True           | True           |
| LLM invents a number (validation)                 | llm + template   | template    |           4 |              3 | True           | True           |
| API key missing (no call is possible)             | template         | template    |           2 |              2 | True           | True           |
