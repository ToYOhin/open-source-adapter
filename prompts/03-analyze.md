# Documentation and maintenance

For a narrow question, search the relevant README or versioned changelog section directly. Use the helper for structured extraction across sections:

```powershell
python -B $cli analyze $url --json --output $analysisPath --quiet
```

Inspect exit status and stderr before reading selected fields. The parser uses headings and keywords; missing extracted text does not prove the source lacks it. Verify decisive claims in the source.

Commit recency describes activity, not security or suitability. A stable library can change infrequently; an active repository can still be unsuitable. Check releases, issue responses, compatibility, and deprecations only as needed for the question.

`--offline` uses existing cache without network requests; expired evidence can be returned and must be identified as historical.

Return the relevant finding and its source. Do not append an adoption audit to a documentation-only request.
