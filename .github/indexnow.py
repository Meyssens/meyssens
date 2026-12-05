"""IndexNow-Ping nach einem Pages-Deploy: meldet die Seiten, deren HTML sich seit dem letzten Deploy geändert hat.

Vergleich: aktueller Commit gegen den Commit des vorherigen erfolgreichen Pages-Builds (GitHub-API).
Gemeldet werden nur URLs, die in sitemap.xml stehen. Ohne Vorgänger (erster Lauf) werden alle Sitemap-URLs gemeldet.
Lokal von Hand: python3 .github/indexnow.py --alle   (meldet alle Sitemap-URLs)
"""
import json, os, re, subprocess, sys, urllib.request

HOST = "meyssens.ch"
KEY = "1d8dd0cd44a7c0ac762ff4039982645d"
REPO = os.environ.get("GITHUB_REPOSITORY", "Meyssens/meyssens")


def sitemap_urls():
    return re.findall(r"<loc>(https://meyssens\.ch/[^<]*)</loc>", open("sitemap.xml", encoding="utf-8").read())


def vorheriger_build(commit):
    req = urllib.request.Request("https://api.github.com/repos/%s/pages/builds?per_page=10" % REPO,
                                 headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                                          "Accept": "application/vnd.github+json"})
    builds = json.load(urllib.request.urlopen(req, timeout=30))
    for b in builds:
        if b.get("status") == "built" and b.get("commit") and b["commit"] != commit:
            return b["commit"]
    return None


def url_von(pfad):
    if pfad == "index.html":
        return "https://%s/" % HOST
    if pfad.endswith("/index.html"):
        return "https://%s/%s/" % (HOST, pfad[:-len("/index.html")])
    return None


def main():
    alle = sitemap_urls()
    if "--alle" in sys.argv:
        urls = alle
    else:
        commit = os.environ["COMMIT"]
        vorher = None
        try:
            vorher = vorheriger_build(commit)
        except Exception as e:
            print("Vorheriger Build nicht lesbar (%s), melde alle Sitemap-URLs" % e)
        if vorher:
            namen = subprocess.run(["git", "diff", "--name-only", vorher, commit], capture_output=True, text=True,
                                   check=True).stdout.split()
            geaendert = {url_von(n) for n in namen} - {None}
            urls = [u for u in alle if u in geaendert]
            print("Vergleich %s..%s: %d geänderte Seiten" % (vorher[:7], commit[:7], len(urls)))
        else:
            urls = alle
    if not urls:
        print("Keine geänderten Seiten, kein Ping")
        return
    daten = json.dumps({"host": HOST, "key": KEY, "keyLocation": "https://%s/%s.txt" % (HOST, KEY),
                        "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=daten,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("IndexNow: HTTP %s für %d URLs" % (r.status, len(urls)))
        for u in urls:
            print(" ", u)


if __name__ == "__main__":
    main()
