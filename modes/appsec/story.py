"""AppSec story: you join Brightwater Utilities' application security team. Nine chapters, from 'what is an HTTP request' to a full
web assessment with a written finding.

Objective kinds
  E(text, events, guide)        exploit the practice portal; done when the portal records one of the events
  FLAG(text, key, guide)        find a secret FLAG{...} in the portal and submit it
  ANS(text, answers, explain)   type an answer you found
  REV(snippet)                  secure code review: line, class, fix
  SAST()                        triage a SAST tool's findings (true / false positive)
  DAST()                        run the scanner and triage its findings
  ENC(n)                        n encoding / decoding puzzles
  RX(validator)                 write an allowlist validation regex
  HDR()                         review a response's security headers
  QZ(text, answer, explain, options)
  REPORT(vuln)                  write a vulnerability finding
"""
PEOPLE = {"elena": "Elena Vasquez, AppSec Lead", "omar": "Omar Haddad, Lead Developer", "kate": "Kate Brennan, Product Owner",
          "sven": "Sven Larsen, Pentester (contract)"}


def E(text, events, guide=()):
    return {"type": "exploit", "text": text, "events": events if isinstance(events, list) else [events], "guide": list(guide)}


def FLAG(text, key, guide=()):
    return {"type": "flag", "text": text, "key": key, "guide": list(guide)}


def ANS(text, answers, explain, guide=()):
    return {"type": "answer", "text": text, "answers": answers if isinstance(answers, list) else [answers], "explain": explain, "guide": list(guide)}


def REV(sid):
    return {"type": "review", "snippet": sid}


def SAST():
    return {"type": "sast"}


def DAST():
    return {"type": "dast"}


def ENC(n=3, level=1):
    return {"type": "encode", "n": n, "level": level}


def RX(vid):
    return {"type": "regex", "validator": vid}


def HDR():
    return {"type": "headers"}


def QZ(text, answer, explain, options=None):
    return {"type": "quiz", "text": text, "answer": answer if isinstance(answer, list) else [answer], "explain": explain, "options": options}


def REPORT(vuln):
    return {"type": "report", "vuln": vuln}


CHAPTERS = [
    (1, "HTTP under the hood", "Requests, responses, headers and cookies - seen through your proxy."),
    (2, "Encoding and input", "How data changes shape between browser, server and database - and how to only let good data in."),
    (3, "Injection", "SQL injection from login bypass to data extraction - and the one fix that works."),
    (4, "Cross-site scripting", "Reflected, stored and filter-bypassing XSS, and why output encoding is the answer."),
    (5, "Access control", "Other people's data, admin pages and files you were never meant to reach."),
    (6, "Sessions and authentication", "Predictable sessions, forged JWTs, brute force and CSRF."),
    (7, "Server-side attacks", "Command injection, SSRF and open redirects."),
    (8, "Secure code review (SAST)", "Find the bug in the source - and spot the false alarms."),
    (9, "Scanning and reporting (DAST)", "Run a scanner, separate real findings from noise, and write it up properly."),
]
MISSIONS = []


def mission(mid, ch, title, who, brief, objectives, debrief, levels=None, learn=()):
    for i, o in enumerate(objectives):
        o["id"] = f"o{i + 1}"
    MISSIONS.append({"id": mid, "chapter": ch, "title": title, "who": who, "brief": brief, "objectives": objectives, "debrief": debrief,
                     "levels": levels or {}, "learn": list(learn)})


B = "Open the 🌐 Browser tab in the Proxy (left menu ▸ Proxy)."
H = "Open Proxy ▸ HTTP history and click the request to see the full request and response."

# ================================================================== CHAPTER 1
mission("1-1", 1, "Meet the proxy", "elena",
        "Welcome to Brightwater AppSec - I'm Elena. Everything we test goes through a proxy so we can SEE the traffic. Browse our "
        "customer portal through ours and tell me what the server gives away about itself.",
        [ANS("Which web server software and version does the portal advertise in its Server response header?", ["Apache/2.4.29 (Ubuntu)", "Apache/2.4.29"],
             "The Server header (and X-Powered-By: PHP/7.2.24) tell an attacker exactly which old versions to look up exploits for.",
             [B, "Load the home page (it opens by default).", H, "In the response, find the line that starts with Server:"]),
         QZ("In the request line  GET /search?q=pumps HTTP/1.1  - what is q?", "b", "Everything after ? is the query string: name=value pairs separated by &.",
            [("a", "A header"), ("b", "A query-string parameter"), ("c", "A cookie")]),
         ANS("robots.txt asks search engines not to index some paths. Which disallowed folder looks like it might hold backups?", ["/backup/", "/backup", "backup"],
             "robots.txt is public. Listing secret paths in it is like a 'do not open' sign on a filing cabinet.",
             ["In the Browser address bar type /robots.txt and press Go.", "Read the Disallow: lines."])],
        "Banners and robots.txt are free reconnaissance. Attackers always read them first - so do we.", learn=["http", "proxy"])
mission("1-2", 1, "Cookies and sessions", "elena",
        "HTTP forgets you between requests. Cookies are how the portal remembers you're logged in. Sign in as the practice user and look at what it sets.",
        [ANS("Sign in as you / Password1! - what is the NAME of the cookie that holds your session?", ["sid"],
             "sid is the session ID. Whoever holds it IS you to the server - that's why it must be secret and unguessable.",
             [B, "Click Sign in and log in as you / Password1!", H, "Find the POST /login request; in its response look at the Set-Cookie: lines."]),
         QZ("What does the HttpOnly flag on a cookie do?", "a", "JavaScript can't read HttpOnly cookies (document.cookie), so an XSS bug can't simply steal the session.",
            [("a", "Stops JavaScript reading the cookie"), ("b", "Only sends it over HTTPS"), ("c", "Deletes it when the browser closes")]),
         HDR()],
        "Session cookie hygiene: HttpOnly, Secure, SameSite - and random. You'll see why each matters.", learn=["sessions", "http"])
mission("1-3", 1, "Repeater: ask the server yourself", "sven",
        "Sven here, I do the pentests. Browsers only send what the page tells them to. With Repeater you write the request yourself. That backup folder from robots.txt - go look.",
        [E("Request /backup/ and see if the server lists the folder's files.", "dir_listing",
           ["Open Proxy ▸ Repeater.", "Change the first line to:  GET /backup/ HTTP/1.1  and press Send.", "Read the response body - is it a list of files?"]),
         FLAG("Download the database backup you find there. It contains a FLAG{...} - submit it.", "backup",
              ["In Repeater request the .bak file you saw in the listing (GET /backup/portal-db.sql.bak HTTP/1.1).", "Look for FLAG{ in the response. Copy the whole flag."])],
        "Directory listing + a forgotten backup = the admin's password and a flag. Misconfiguration is boring and devastating.", levels={"misconfig": "low"}, learn=["proxy", "misconfig"])
mission("1-4", 1, "Loose lips", "elena",
        "Developers leave helpers lying around: debug pages, verbose errors. Find what this portal leaks.",
        [FLAG("robots.txt mentioned /debug. Visit it and submit the SECRET_KEY flag.", "debug", ["Browse or Repeater: GET /debug HTTP/1.1", "Copy the FLAG{...} value of SECRET_KEY."]),
         E("Make the product search crash with a database error that shows the SQL query.", "sql_error",
           ["Search for a single quote:  '  (or put ?q=' on /search).", "A 500 page with 'SQLite error' and the query is the goal."]),
         QZ("Why is a detailed SQL error a problem even if nothing else is broken?", "b",
            "It tells the attacker the database type, the table and column names and exactly how their input lands in the query - a map for SQL injection.",
            [("a", "It slows the server down"), ("b", "It shows attackers the query structure and database type"), ("c", "Search engines index it")])],
        "Generic error pages for users, detailed logs for us. Never the other way round.", levels={"misconfig": "low", "sqli": "low"}, learn=["misconfig"])

# ================================================================== CHAPTER 2
mission("2-1", 2, "Same data, different shapes", "elena",
        "Before you can attack - or defend - input, you need to read it in every disguise: URL encoding, HTML entities, Base64. Use the Decoder.",
        [ENC(4, 1)], "Attackers encode to sneak past filters. Defenders decode to see what really arrived.", learn=["encoding"])
mission("2-2", 2, "Let only good data in", "omar",
        "Omar, lead dev. Elena says our validation is a mess of blocklists. Show me allowlist validation - a pattern that describes exactly what's allowed.",
        [RX("username"), RX("zip"), RX("account")], "Allowlists say what IS allowed. Blocklists try to guess every bad thing - and always miss one.", learn=["validation"])
mission("2-3", 2, "Validation that bites back", "omar",
        "Harder ones. The invoice download takes a file name - a validator there would have stopped path traversal cold. And the network tool takes an IP.",
        [RX("invoice"), RX("ipv4"), RX("color")], "A strict validator on a file name or IP shuts down whole classes of attack.", learn=["validation"])
mission("2-4", 2, "Output encoding", "elena",
        "Validation is the first gate. Output encoding is the one that saves you when validation isn't possible - free text like comments.",
        [REV("php_xss_search"), REV("php_safe_output"), ENC(3, 2),
         QZ("A user's name is placed inside a JavaScript string in a <script> block. Is HTML-encoding it enough?", "b",
            "No - encoding depends on CONTEXT. Inside JavaScript you need JavaScript-string encoding (or better, pass data as JSON / a data- attribute).",
            [("a", "Yes, HTML-encoding works everywhere"), ("b", "No - each context (HTML, attribute, JavaScript, URL) needs its own encoding")])],
        "Encode for the context you're writing into. Frameworks do it for you - until someone uses the 'raw' escape hatch.", learn=["encoding", "xss"])

# ================================================================== CHAPTER 3
mission("3-1", 3, "Who needs a password?", "sven",
        "Classic first test on any login form: does the username go straight into SQL? Get in as admin without knowing the password.",
        [E("Log in as admin without the admin password (SQL injection in the login form).", "sqli_login",
           ["The query is probably  ... WHERE username = '<you>' AND password = '<you>'", "Enter the username  admin'--  and any password.",
            "The ' closes the string, -- comments out the rest (the password check)."])],
        "One quote and two dashes. That's why string-built SQL is the most famous bug in history.", levels={"sqli": "low"}, learn=["sqli"])
mission("3-2", 3, "Pull the data out", "sven",
        "Logging in is nice. Reading the whole users table is worse. The product search is injectable too - use UNION to bolt user data onto the results.",
        [E("Use UNION SELECT in the product search to show usernames and passwords from the users table.", "sqli_union",
           ["The search query returns 2 columns (name, price).", "Search for:  x' UNION SELECT username, password FROM users--",
            "Usernames appear in the Product column and passwords in Price."]),
         FLAG("The users table also has a 'note' column. Read admin's note and submit the flag in it.", "admin_note",
              ["Same trick, different columns:  x' UNION SELECT username, note FROM users--"])],
        "UNION needs the same number of columns as the original query - finding that number is the first step every time.", levels={"sqli": "low"}, learn=["sqli"])
mission("3-3", 3, "The filter", "omar",
        "I 'fixed' the login: we strip -- and ' OR ' now. Prove it's still broken. (Ask the mentor if you get stuck.)",
        [E("Bypass the filter and log in as admin again (level: medium).", "sqli_login",
           ["The filter deletes '--' and ' or ' (with spaces). SQLite also has /* */ comments, and OR doesn't need spaces next to quotes.",
            "Username:  admin'/*     Password:  */OR'1'='1", "The comment hides the middle of the query; OR '1'='1' makes it true."]),
         REV("py_sqli_login")],
        "Filters are games of whack-a-mole. Parameterized queries end the game.", levels={"sqli": "medium"}, learn=["sqli"])
mission("3-4", 3, "APIs bleed too", "sven",
        "The mobile app uses /api/products?id=1. Numbers don't have quotes - which makes injection even easier.",
        [E("Make /api/products return more than one product (or other tables' data) by injecting into id.", "sqli_api",
           ["In Repeater: GET /api/products?id=1 HTTP/1.1", "Try  id=1 OR 1=1  (URL-encode spaces as %20 or +).",
            "Bonus: id=0 UNION SELECT id,username,password FROM users"])],
        "Numeric parameters are injectable without quotes. Type-check them, and still use parameters.", levels={"sqli": "low"}, learn=["sqli"])
mission("3-5", 3, "Reviewing for injection", "omar",
        "Now the defender's side. Three code snippets from our repos - which are vulnerable, and what's the fix?",
        [REV("java_sqli_order"), REV("py_safe_query"), REV("php_cmdi_convert")],
        "Parameterize values, allowlist identifiers, never build shell strings from input.", learn=["sqli", "sast"])

# ================================================================== CHAPTER 4
mission("4-1", 4, "Reflected XSS", "sven",
        "The search page prints your search term back. If it doesn't encode it, your HTML becomes part of the page.",
        [E("Make an alert() pop on the search page (reflected XSS).", ["xss_search"],
           ["Search for:  <script>alert(1)</script>", "The portal shows a red 'XSS fired' bar at the bottom when your script runs."])],
        "Reflected XSS needs the victim to open your link - phishing does the rest.", levels={"xss": "low"}, learn=["xss"])
mission("4-2", 4, "Stored XSS", "sven",
        "Stored XSS is worse: it fires for everyone who views the page. The support board saves messages.",
        [E("Post a support message that runs alert() for anyone who views the board.", ["xss_support"],
           ["Sign in (you / Password1!) and open Support.", "Post:  <script>alert('stored')</script>", "Reload the page - it fires every time."])],
        "Every support agent who opens that board would run your code with their session.", levels={"xss": "low"}, learn=["xss"])
mission("4-3", 4, "Beating a script filter", "omar",
        "We now strip <script> tags. That fixes it, right?",
        [E("Get alert() to fire on the search page again at level medium.", ["xss_search"],
           ["The filter removes <script> and </script> exactly (lowercase).", "Try mixed case:  <ScRiPt>alert(1)</ScRiPt>",
            "Or an event handler - no script tag at all:  <img src=x onerror=alert(1)>"])],
        "HTML has hundreds of ways to run script. Encode output; don't try to filter 'bad' tags.", levels={"xss": "medium"}, learn=["xss"])
mission("4-4", 4, "XSS in review", "elena",
        "Spot XSS in code - including the kind that never touches the server.",
        [REV("node_xss_dom"), REV("php_safe_output"),
         QZ("Which response header limits the damage of XSS by controlling where scripts may load from?", ["content-security-policy", "csp"],
            "A good Content-Security-Policy blocks inline scripts and unknown sources - defense in depth on top of encoding.")],
        "Encode output, use textContent, add a CSP. Three layers.", learn=["xss"])

# ================================================================== CHAPTER 5
mission("5-1", 5, "Other people's accounts", "kate",
        "Kate, product owner. A customer says they saw someone else's balance. Each account page is /account?id=N...",
        [E("Signed in as 'you', open another customer's account page (IDOR).", "idor",
           ["Sign in as you / Password1! - note your account id in the URL.", "Change ?id= to another number, e.g. 2."]),
         FLAG("jdoe's private note contains a flag. Submit it.", "jdoe_note", ["Find jdoe's account id and read the Private note row."])],
        "Insecure Direct Object Reference: the server trusted an id from the user without checking ownership.", levels={"idor": "low"}, learn=["access"])
mission("5-2", 5, "Promote yourself", "sven",
        "When you log in, the portal sets a cookie called role. Guess what the admin page checks.",
        [E("Reach /admin as a normal user by changing what the browser tells the server.", "access_admin",
           ["Sign in as you. In HTTP history, the login response sets  role=user .", "Send GET /admin to Repeater and change the Cookie header to include  role=admin",
            "(Or turn on Intercept, load /admin, and edit the cookie before forwarding.)"])],
        "Anything the client sends can be changed. Authorization decisions live on the server.", levels={"access": "low"}, learn=["access", "proxy"])
mission("5-3", 5, "Forced browsing", "omar",
        "Fixed: /admin now checks your real role on the server. All the admin pages are protected now. Probably.",
        [E("Find an admin feature that's still reachable without being admin (level medium).", "access_forced_browse",
           ["/admin is protected now. What links did the admin page have?", "Look at the admin page's HTML (or guess): try /admin/export in Repeater."])],
        "Protecting the menu isn't protecting the feature. Every endpoint checks authorization.", levels={"access": "medium"}, learn=["access"])
mission("5-4", 5, "Path traversal", "sven",
        "Invoices download via /download?file=invoice-2026-11.txt. Files live in a folder... but which folder can you reach?",
        [E("Read a file outside the downloads folder.", "traversal",
           ["Try  file=../../../../etc/passwd  - each ../ climbs one folder.", "The downloads folder is /var/www/portal/files/."]),
         FLAG("The portal's config.php is one folder above the downloads. Read it and submit the flag.", "config", ["file=../config.php"])],
        "Join user input onto a path and you've handed out your file system.", levels={"traversal": "low"}, learn=["access"])
mission("5-5", 5, "Traversal filter", "omar",
        "We delete ../ from the file name now.",
        [E("Read config.php anyway (level medium).", "traversal",
           ["The filter removes '../' once, left to right.", "What's left if you remove ../ from  ....//  ?", "file=....//config.php"]),
         REV("py_traversal")],
        "Removing bad text once leaves new bad text behind. Canonicalize, then check the result is inside the folder - or use an id, not a path.",
        levels={"traversal": "medium"}, learn=["access"])

# ================================================================== CHAPTER 6
mission("6-1", 6, "Predictable sessions", "sven",
        "Your sid cookie looks random. Is it? Decode it.",
        [E("Work out how session IDs are made and forge one that logs you in as admin.", "session_hijack",
           ["Sign in as you, copy your sid value from HTTP history.", "Paste it in the Decoder and Base64-decode it: username:number.",
            "Base64-encode  admin:1  and use it as your sid (Repeater Cookie header, or Intercept)."])],
        "Session IDs must come from a cryptographic random generator - nothing else is acceptable.", levels={"session": "low"}, learn=["sessions"])
mission("6-2", 6, "JWT: the none algorithm", "sven",
        "The mobile API uses JWTs. The token says which algorithm signed it... and this server believes it.",
        [E("Forge a JWT that the API at /api/me accepts as an admin.", "jwt_forge",
           ["Sign in as you; the 'token' cookie is a JWT. Decode it in Decoder ▸ JWT.",
            "In Decoder ▸ JWT sign: header {\"alg\":\"none\",\"typ\":\"JWT\"}, payload {\"sub\":\"you\",\"role\":\"admin\"}.",
            "Repeater: GET /api/me HTTP/1.1 with header  Authorization: Bearer <your token>"])],
        "alg:none means 'no signature'. Servers must pin the algorithm, never read it from the token.", levels={"jwt": "low"}, learn=["sessions"])
mission("6-3", 6, "JWT: a weak secret", "sven",
        "They blocked alg none. But HS256 is only as strong as its secret. Crack it.",
        [E("Crack the JWT signing secret, sign an admin token and get /api/me to accept it (level medium).", "jwt_forge",
           ["Copy your token cookie. Decoder ▸ JWT ▸ Crack with the 'jwt secrets' wordlist.", "Sign a payload with role admin using the found secret.",
            "Send it to /api/me as Authorization: Bearer ..."]),
         REV("node_jwt_none")],
        "Short or guessable HMAC secrets fall to a wordlist in seconds. Use 256 random bits.", levels={"jwt": "medium"}, learn=["sessions"])
mission("6-4", 6, "Brute force", "sven",
        "mlee uses a terrible password. The login has no lockout. Intruder automates guessing.",
        [E("Find mlee's password with Intruder and log in as mlee.", "brute_force",
           ["Send the POST /login request to Intruder.", "Set username=mlee and put §§ around the password value.",
            "Load the 'passwords (top 40)' list, Start. A 302 (redirect) instead of 200 means success.", "Then sign in as mlee with that password."])],
        "No lockout + weak password = minutes. MFA and rate limiting turn it into years.", levels={"brute": "low"}, learn=["auth"])
mission("6-5", 6, "Lockout... per IP?", "omar",
        "Now we lock you out after 5 failures. It's keyed on the client IP, which we read from X-Forwarded-For because of our load balancer.",
        [E("Brute-force mlee again despite the lockout (level medium).", "brute_force",
           ["You control request headers - including X-Forwarded-For.", "In Intruder, add a header  X-Forwarded-For: §1§  ... but you need TWO changing values.",
            "Simpler: put §§ on the password, and add  X-Forwarded-For: 10.0.0.§x§  - in this lab every § marker gets the same payload, so each guess looks like a new IP."]),
         QZ("Why is trusting X-Forwarded-For dangerous?", "a", "Any client can set it. Only trust it from your own proxy/load balancer, and take the right-most trusted hop.",
            [("a", "The client can set it to anything"), ("b", "It's encrypted"), ("c", "Browsers don't send it")])],
        "Rate limits must key on something the attacker can't change for free.", levels={"brute": "medium"}, learn=["auth"])
mission("6-6", 6, "CSRF", "sven",
        "Changing your email has no CSRF token. If a logged-in customer visits your site, your site can change their email - and then reset their password.",
        [E("Build a page on the exploit server that changes the victim's email when they open it.", "csrf",
           ["Sign in as you in the Browser.", "Proxy ▸ Exploit server: write an auto-submitting form, e.g.\n<form method=POST action=\"http://127.0.0.1:8767/account/email\">"
            "<input name=email value=pwned@evil.example></form><script>document.forms[0].submit()</script>", "Save, then click 'Open as the victim'."])],
        "The browser attaches cookies to cross-site requests unless SameSite or a token stops it.", levels={"csrf": "low", "session": "low"}, learn=["csrf"])
mission("6-7", 6, "Referer checks", "omar",
        "We check the Referer header now - if it's from another site we block it.",
        [E("Get the CSRF to work at level medium.", "csrf",
           ["What does the server do when there is NO Referer at all?", "Add  <meta name=\"referrer\" content=\"no-referrer\">  to your exploit page."]),
         REV("php_csrf")],
        "Referer checks fail open. Tokens (and SameSite cookies) don't.", levels={"csrf": "medium", "session": "low"}, learn=["csrf"])

# ================================================================== CHAPTER 7
mission("7-1", 7, "Command injection", "sven",
        "The 'Network check' pings a host for you. On the server. Through a shell.",
        [E("Run a second command through the ping tool.", "cmdi", ["Try host:  127.0.0.1; id", "The output should show uid=33(www-data)."]),
         FLAG("Use it to read config.php and submit the flag.", "config", ["127.0.0.1; cat config.php"])],
        "Shell metacharacters ; | && turn one command into many. Don't use a shell; validate the IP.", levels={"cmdi": "low"}, learn=["cmdi"])
mission("7-2", 7, "Blocked characters", "omar",
        "We block ; and && now.",
        [E("Inject a command anyway (level medium).", "cmdi", ["Other shell separators: |  ||  and a newline (%0a in a URL).", "Try host:  127.0.0.1 | id"]),
         REV("node_cmdi_ping")],
        "Blocklists of characters always miss one. execFile with an argument list never invokes a shell.", levels={"cmdi": "medium"}, learn=["cmdi"])
mission("7-3", 7, "SSRF", "sven",
        "'Import a bill from a URL' makes the SERVER fetch a URL. Servers can reach things you can't - like the cloud metadata service.",
        [E("Make the server fetch something internal.", ["ssrf_internal", "ssrf"], ["Fetch  http://169.254.169.254/latest/meta-data/"]),
         FLAG("Find the role's credentials in the metadata service and submit the flag (the Token value).", "metadata",
              ["Follow the folders: .../meta-data/iam/security-credentials/ then the role name portal-role"])],
        "Cloud metadata credentials via SSRF is how several famous breaches started.", levels={"ssrf": "low"}, learn=["ssrf"])
mission("7-4", 7, "SSRF filter bypass", "omar",
        "We block '169.254.169.254' and 'localhost' in the URL.",
        [E("Reach the metadata credentials anyway (level medium).", "ssrf",
           ["The same IP can be written other ways. 169.254.169.254 as one decimal number is 2852039166.",
            "http://2852039166/latest/meta-data/iam/security-credentials/portal-role"]),
         REV("py_ssrf")],
        "Blocklists on strings lose to alternate encodings. Allowlist destinations and check the resolved IP.", levels={"ssrf": "medium"}, learn=["ssrf"])
mission("7-5", 7, "Open redirect", "kate",
        "Marketing links use /goto?url=... A phisher could borrow our domain.",
        [E("Use /goto to send someone to an external site.", "open_redirect", ["/goto?url=https://evil.example"]),
         REV("node_redirect"), REV("py_safe_redirect")],
        "Our trusted domain in the link, the attacker's site at the end. Allowlist redirect targets.", levels={"redirect": "low"}, learn=["access"])

# ================================================================== CHAPTER 8
mission("8-1", 8, "Code review I", "omar",
        "Pull requests from this sprint. Line, class, fix - and say so if it's fine.",
        [REV("py_secret"), REV("php_md5"), REV("java_idor")], "Secrets in code, weak hashing, missing ownership checks - three of the most common review finds.", learn=["sast"])
mission("8-2", 8, "Code review II", "omar",
        "More PRs. One of them is fine - don't cry wolf.",
        [REV("py_pickle"), REV("cs_safe_hash"), REV("py_log"), REV("py_admin")], "Knowing when code is SAFE is as valuable as finding bugs.", learn=["sast"])
mission("8-3", 8, "SAST triage", "elena",
        "Our SAST tool ran on the monorepo. Some findings are real, some are noise. Triage them so devs only fix real bugs.",
        [SAST()], "A SAST tool that cries wolf gets ignored. Triage keeps it useful.", learn=["sast"])
mission("8-4", 8, "Code review III", "elena",
        "The nasty ones: deserialization, XXE and a home-made JWT check.",
        [REV("java_deser"), REV("java_xxe"), REV("node_session")], "These end in remote code execution or full account takeover. Worth the extra look.", learn=["sast"])

# ================================================================== CHAPTER 9
mission("9-1", 9, "Run the scanner", "elena",
        "Time for DAST: the scanner attacks the running portal. Then you decide which findings are real.",
        [DAST()], "Scanners are fast and noisy. A human decides what's real.", levels={"sqli": "high", "xss": "high", "traversal": "medium", "cmdi": "low", "redirect": "low",
                                                                                   "ssrf": "high", "idor": "low", "misconfig": "low", "access": "low", "session": "low"}, learn=["dast"])
mission("9-2", 9, "Prove it and write it up", "kate",
        "I need to explain this to management. Prove the command injection is real, then write a proper finding.",
        [E("Confirm the command injection by hand.", "cmdi", ["Network check: 127.0.0.1 | whoami"]), REPORT("cmdi")],
        "A finding nobody understands doesn't get fixed. Clear steps, real impact, concrete fix.", levels={"cmdi": "medium"}, learn=["report"])
mission("9-3", 9, "The assessment", "elena",
        "Final exam. The portal is at medium almost everywhere - Omar's 'fixes' are live. Find at least four different vulnerabilities, then report the worst one.",
        [E("Find at least 4 different vulnerabilities (any of: SQLi, XSS, IDOR, admin access, traversal, command injection, SSRF, CSRF, JWT, open redirect).",
           ["sqli_login", "sqli_union", "sqli_api", "xss_search", "xss_support", "idor", "access_forced_browse", "traversal", "cmdi", "ssrf", "csrf", "jwt_forge", "open_redirect"],
           ["Everything you used in chapters 3-7 at medium still works. Start with the filters you've already beaten.", "The objective counts distinct vulnerability types."]),
         REPORT("any")],
        "That's a real web assessment, start to finish. Welcome to AppSec.",
        levels={v: "medium" for v in ["sqli", "xss", "idor", "access", "traversal", "cmdi", "ssrf", "csrf", "jwt", "redirect", "brute", "session"]} | {"misconfig": "low"},
        learn=["report"])
MISSIONS[-1]["objectives"][0]["need"] = 4
BY_ID = {m["id"]: m for m in MISSIONS}
