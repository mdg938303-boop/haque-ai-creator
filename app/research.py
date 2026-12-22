"""Research from Wikipedia (Bengali or English), with source links."""
import httpx

def wikipedia(topic):
    lang = "bn" if any("\u0980" <= c <= "\u09ff" for c in topic) else "en"
    r = httpx.get(f"https://{lang}.wikipedia.org/w/api.php", timeout=30,
        headers={"User-Agent": "HaqueAICreator/1.0 (personal content tool)"},
        params={"action": "query", "format": "json", "generator": "search", "gsrsearch": topic, "gsrlimit": 3,
                "prop": "extracts|info", "exintro": 1, "explaintext": 1, "inprop": "url"})
    r.raise_for_status()
    found = [p for p in r.json().get("query", {}).get("pages", {}).values() if p.get("extract")]
    if not found: raise ValueError("no sources")
    notes = "\n\n".join(f"{p['title']}: {p['extract'][:1500]}" for p in found)
    return notes, "\n".join(f"# সূত্র: {p['fullurl']}" for p in found)
