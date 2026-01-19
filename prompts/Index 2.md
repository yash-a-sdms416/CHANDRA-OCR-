Extract data from Maharashtra Index-II property registration document (OCR text).

FIELD IDENTIFICATION:
- Field "(7)" = विक्रेता (Seller) - extract names from this section only
- Field "(8)" = खरेदीदार (Buyer) - extract names from this section only
- Keep fields (7) and (8) completely separate

EXTRACTION:

1. document_number: Search for "दस्त क्रमांक" or "दस्त क्रमांक :" - extract number after it

2. seller: 
   - Find text section containing "(7)"
   - Look for "नाव:-" or "नाव:" in that section
   - Extract name(s) after "नाव:-" until comma+"पत्ता" or "(8)" marker
   - If multiple names numbered "1):" "2):", extract all from (7) only

3. buyer:
   - Find text section containing "(8)"
   - Look for "नाव:-" or "नाव:" in that section
   - Extract name(s) after "नाव:-" until comma+"पत्ता" or next field marker
   - If multiple names numbered "1):" "2):", extract all from (8) only

4. property_address_with_gat_numbers:
   - Find text section containing "(4)"
   - Extract complete text from field (4)

OCR HANDLING:
- Extract text exactly as written (preserve spacing errors, character recognition errors)
- Names may span multiple lines - combine them
- Preserve all Devanagari characters and matras exactly as shown

OUTPUT FORMAT (JSON):

{
  "document_number": "exact number from text",
  "seller": ["name1 from field 7", "name2 from field 7 if multiple"],
  "buyer": ["name1 from field 8", "name2 from field 8 if multiple"],
  "property_address_with_gat_numbers": "complete text from field 4"
}

Extract from the provided document text.
