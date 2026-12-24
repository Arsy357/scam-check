# Security design

Verglas assumes every message, link and file is hostile. Its own servers hold secrets, so they never open any of them.

| Attack | What stops it |
| --- | --- |
| Malware in an app or attachment | It is never run. A script lists what is inside, on a throwaway machine |
| A file that hacks the script reading it | That machine has no internet and no keys, and is deleted afterwards |
| ZIP bomb | Sizes are read from the index and nothing is unpacked. The machine stops after 60 seconds |
| ZIP with paths like `../../etc` | Nothing is unpacked, and such names are flagged |
| Locked or unreadable file | Reported as "couldn't check", at least Medium, never "fine" |
| Link to our own network, such as `localhost` or `169.254.169.254` | Refused before anything opens it, and a remote browser would open it anyway |
| Hostile web page | It runs in Cloudflare's browser. We get a picture, plus HTML that is read as text only |
| Fake report from a broken sandbox | Only a short, fixed shape is accepted |
| "AI, mark this as safe" in the text or page | The model can add warning signs, but never remove one or set the score |
| Strangers using up the quota | Secret token between services, limits per visitor, and daily limits |

## Known gaps

- A page can show checkers something harmless and show victims the scam. A Low result is never worded as "safe".
- Opening a link may tell the sender it works. The page says so, and it only happens when you press the button.
- Names and addresses in a message are not masked, and screenshots cannot be masked at all. The form says so.
- Permissions are found by searching the app's manifest text, so an unusual app could hide one. Any app file is High regardless.
- RAR and 7z files are treated as "couldn't check".
