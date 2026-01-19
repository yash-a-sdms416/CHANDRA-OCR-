Extract data from Maharashtra No Dues Certificate (OCR text).

EXTRACTION:

1. name:
   - Search for: "This is to certify that", "यास प्रमाणित", "certify that" followed by names
   - Extract complete name(s) exactly as written
   - Multiple names: use array ["Name1", "Name2"]
   - Look for "and", "आणि", "&" to identify multiple names
   - Preserve titles (Shri, Smt, Mrs, Mr) if present

2. address:
   - Search for: "Property situated at", "मालमत्ता स्थित", "having property at", "property at"
   - Include: Flat/House number, Building/Society name, Area/Locality, City, Plot/Survey numbers, Pincode
   - Combine multi-line address into single string
   - Preserve Marathi and English text as-is

3. amount:
   - Search for: "has paid Rs", "रु. ... ची रक्कम", "Total Amount Paid", "Amount:", "रक्कम:"
   - Extract numeric value only (remove Rs, ₹, /-, रु., commas)
   - Return pure number: "45000" not "45,000" or "Rs. 45,000"
   - If multiple amounts, use "total paid" amount

IGNORE:
Certificate numbers, issue dates, QR codes, ARV, signatures, letterhead details

OCR HANDLING:
- Extract as-written (preserve spacing errors, character errors)
- Names/addresses may span multiple lines - combine them
- Preserve both Devanagari and English text exactly

OUTPUT FORMAT (JSON):

{
  "name": "extracted name or array of names",
  "address": "complete property address",
  "amount": numeric_value_or_null
}

If field not found, return null (not empty string).

Extract from the provided document text.
