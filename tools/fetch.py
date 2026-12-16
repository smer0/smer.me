import json, os, re, subprocess, sys, glob
TOPICS = {
 "retention": "player retention game design",
 "loops": "core gameplay loop game design",
 "ui": "game UI design",
 "monetization": "roblox monetization game design",
 "fun": "what makes a game fun game design",
}
only = sys.argv[1:] or list(TOPICS)
LIMIT = int(os.environ.get('LIMIT','20'))
def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)
def vtt_to_text(p):
    out, last = [], ""
    for l in open(p, encoding="utf-8", errors="ignore"):
        l = l.strip()
        if not l or "-->" in l or l.startswith(("WEBVTT","Kind:","Language:")): continue
        l = re.sub(r"<[^>]+>", "", l)
        if l != last: out.append(l); last = l
    return " ".join(out)
log = []
for t in only:
    os.makedirs(f"transcripts/{t}", exist_ok=True)
    r = run(["yt-dlp","--flat-playlist","--dump-json",f"ytsearch30:{TOPICS[t]}"])
    vids = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    log.append(f"{t}: search got {len(vids)} {r.stderr[-200:] if not vids else ''}")
    got = 0
    for v in vids:
        if got >= LIMIT or (got == 0 and vids.index(v) >= 4): break
        vid = v["id"]
        d = f"/tmp/s/{vid}"; os.makedirs(d, exist_ok=True)
        rr = run(["yt-dlp","--skip-download","--write-auto-subs","--write-subs","--sub-langs","en.*","--sub-format","vtt","-o",f"{d}/v","--", f"https://www.youtube.com/watch?v={vid}"])
        if not glob.glob(f"{d}/*.vtt") and len(log) < 40: log.append(f"ERR {vid}: {rr.stderr[-300:]!r}")
        subs = glob.glob(f"{d}/*.vtt")
        if not subs: continue
        txt = vtt_to_text(subs[0])
        if len(txt) < 500: continue
        meta = {k: v.get(k) for k in ("id","title","channel","view_count","duration")}
        open(f"transcripts/{t}/{vid}.txt","w").write(json.dumps(meta)+"\n"+txt)
        got += 1
    log.append(f"{t}: transcripts {got}")
open("transcripts/LOG.txt","w").write("\n".join(log))
print("\n".join(log))
