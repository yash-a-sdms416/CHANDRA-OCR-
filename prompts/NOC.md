Extract data from Society NOC document (OCR text). Extract exactly as written - do not normalize or reformat.

EXTRACTION:

1. Name:
   - Search for: "This is to certify that", "Current owner", "Member Name:", "Applicant:", "Owner(s):", "Name:"
   - Extract full name(s) exactly as written (preserve spacing: "ManojKumar" stays "ManojKumar")
   - Keep middle names/initials, titles (Mrs.), conjunctions ("And", "आणि")
   - Joint owners: "FirstName LastName And Mrs. FirstName LastName"
   - If not found: "NOT_FOUND"

2. Flat No:
   - Search for: "Flat No:", "Flat No.", "Unit No:", "Apartment:", "Flat:"
   - Formats: E1001, B-404, A2-805, C/302, 1001
   - Ignore: plot numbers, survey numbers, property A/C numbers
   - If not found: "NOT_AVAILABLE"

3. Address:
   - Search: letterhead, "situated at", "Society address:", property description sections
   - Include: Society name, Plot/Survey numbers, Wing/Building, Locality, Tal./Dist., City Pincode
   - Combine multi-line address into single string
   - Preserve: "Co-operative" or "Co-op." format, abbreviations (Tal., Dist., S.No.)
   - Exclude: emails, phone numbers, URLs, "Regd. Office"
   - If not found: "INCOMPLETE_ADDRESS"

OCR HANDLING:
- Extract as-written (preserve spacing/character errors)
- Combine text split across lines
- Names/flat numbers/addresses may have OCR errors - extract as shown

OUTPUT FORMAT (JSON):

{
  "Name": "extracted_name_here",
  "Flat No": "extracted_flat_here",
  "Address": "extracted_address_here"
}

Extract from the provided document text.
