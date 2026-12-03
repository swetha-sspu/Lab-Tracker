import os, json, glob, html
from datetime import datetime
from google import genai
from PIL import Image

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

DATA_FILE = "practicals.json"
PHOTO_DIR = "incoming_photos"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"processed_files": [], "entries": []}

def extract_from_photo(image_path):
    img = Image.open(image_path)
    prompt = """
    Extract lab practical, skill session, or submission schedule details from this image.
    Return ONLY a valid JSON list of objects with these exact keys:
    "subject", "exp_no", "topic", "date_conducted", "submission_order", "notes".
    If a field is unclear or missing, write "TBD". Do not include markdown formatting.
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[img, prompt]
    )
    raw = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(raw)

def generate_html(entries):
    rows = ""
    for item in reversed(entries):
        rows += f"""
        <tr>
            <td><strong>{html.escape(str(item.get('subject', 'TBD')))}</strong></td>
            <td>{html.escape(str(item.get('exp_no', '-')))}</td>
            <td>{html.escape(str(item.get('topic', 'TBD')))}</td>
            <td>{html.escape(str(item.get('date_conducted', 'TBD')))}</td>
            <td>{html.escape(str(item.get('submission_order', 'Standard')))}</td>
            <td>{html.escape(str(item.get('notes', '-')))}</td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SSPU Semiconductor Batch — Live Lab & Skill Tracker</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 960px; margin: 2rem auto; padding: 0 1rem; color: #1e293b; background: #f8fafc; }}
  header {{ border-bottom: 2px solid #0f172a; padding-bottom: 1rem; margin-bottom: 1.5rem; }}
  .badge {{ display: inline-block; background: #0f172a; color: #fff; padding: 0.25rem 0.6rem; border-radius: 4px; font-size: 0.8rem; }}
  input {{ width: 100%; max-width: 360px; padding: 0.6rem 0.8rem; margin-bottom: 1rem; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.95rem; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
  th, td {{ padding: 0.75rem; text-align: left; border-bottom: 1px solid #e2e8f0; font-size: 0.92rem; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  footer {{ margin-top: 2rem; font-size: 0.85rem; color: #64748b; }}
</style>
</head>
<body>
<header>
  <span class="badge">SSPU B.Tech Semiconductor Engineering — Golden Batch</span>
  <h1>Automated Lab, Practical & Skill Sequence Portal</h1>
  <p>Last auto-synced: <strong>{datetime.now().strftime('%d %b %Y, %I:%M %p IST')}</strong></p>
</header>
<input type="text" id="searchBox" onkeyup="filterTable()" placeholder="Filter by subject, experiment, or date...">
<table id="labTable">
  <thead>
    <tr><th>Subject</th><th>Exp #</th><th>Topic / Experiment</th><th>Date</th><th>Order / Format</th><th>Notes</th></tr>
  </thead>
  <tbody>{rows if rows else '<tr><td colspan="6">No entries synced yet.</td></tr>'}</tbody>
</table>
<footer>
  System Architecture & AI-OCR Pipeline engineered by <strong>Swetha S (Lady Representative)</strong> | Ops Anchors: Batch Lab Coordinators
</footer>
<script>
function filterTable() {{
  const query = document.getElementById("searchBox").value.toLowerCase();
  const rows = document.querySelectorAll("#labTable tbody tr");
  rows.forEach(row => {{
    row.style.display = row.innerText.toLowerCase().includes(query) ? "" : "none";
  }});
}}
</script>
</body>
</html>"""

def main():
    db = load_data()
    updated = False
    for img_path in sorted(glob.glob(f"{PHOTO_DIR}/*.*")):
        fname = os.path.basename(img_path)
        if fname not in db["processed_files"] and fname.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            extracted = extract_from_photo(img_path)
            db["entries"].extend(extracted)
            db["processed_files"].append(fname)
            updated = True

    if updated or not os.path.exists("index.html"):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(db, f, indent=2)
        with open("index.html", "w", encoding="utf-8") as f:
            f.write(generate_html(db["entries"]))

if __name__ == "__main__":
    main()
